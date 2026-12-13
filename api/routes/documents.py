"""Document management routes with per-user isolation and server-generated IDs."""

import json
import uuid
from pathlib import Path
from typing import Any

import chromadb
from fastapi import APIRouter, Depends, File, HTTPException, UploadFile, status
from fastapi.responses import FileResponse
from pypdf import PdfReader

from api.auth import UserContext, get_current_user
from api.schemas import DocumentOut
from src.ingest import chunk_documents, load_config, store_chunks

router = APIRouter(prefix="/api/documents", tags=["documents"])

MAX_UPLOAD_BYTES = 20 * 1024 * 1024  # 20 MB
MAX_PAGES = 50
ALLOWED_EXTENSIONS = {".pdf", ".txt", ".md", ".html", ".htm"}


def _user_dir(user: UserContext) -> Path:
    if user.is_demo:
        return Path("data/raw")
    safe_id = "".join(c if c.isalnum() or c in "_-" else "_" for c in user.user_id)
    return Path("data/users") / safe_id


def _manifest_path(user: UserContext) -> Path:
    return _user_dir(user) / "manifest.json"


def _load_manifest(user: UserContext) -> dict[str, dict[str, Any]]:
    if user.is_demo:
        raw_dir = Path("data/raw")
        if not raw_dir.exists():
            return {}
        docs = {}
        for idx, p in enumerate(sorted(raw_dir.iterdir())):
            if p.is_file() and p.suffix.lower() in ALLOWED_EXTENSIONS:
                doc_id = f"demo_{idx}_{p.stem}"
                docs[doc_id] = {
                    "doc_id": doc_id,
                    "name": p.name,
                    "path": str(p),
                    "pages": len(PdfReader(str(p)).pages) if p.suffix.lower() == ".pdf" else 1,
                    "chunks": 0,
                    "status": "indexed",
                }
        return docs

    mpath = _manifest_path(user)
    if not mpath.exists():
        return {}
    return json.loads(mpath.read_text(encoding="utf-8"))


def _save_manifest(user: UserContext, manifest: dict[str, dict[str, Any]]) -> None:
    mpath = _manifest_path(user)
    mpath.parent.mkdir(parents=True, exist_ok=True)
    mpath.write_text(json.dumps(manifest, indent=2), encoding="utf-8")


@router.get("", response_model=list[DocumentOut])
def list_documents(user: UserContext = Depends(get_current_user)) -> list[DocumentOut]:
    manifest = _load_manifest(user)
    return [
        DocumentOut(
            doc_id=d["doc_id"],
            name=d["name"],
            pages=d["pages"],
            chunks=d["chunks"],
            status=d.get("status", "indexed"),
        )
        for d in manifest.values()
    ]


@router.post("/upload", response_model=DocumentOut)
async def upload_document(
    file: UploadFile = File(...),
    user: UserContext = Depends(get_current_user),
) -> DocumentOut:
    if user.is_demo:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Demo mode is read-only. Sign in to upload documents.",
        )

    ext = Path(file.filename or "").suffix.lower()
    if ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Unsupported file type '{ext}'. Allowed: {sorted(ALLOWED_EXTENSIONS)}",
        )

    content = await file.read()
    if len(content) > MAX_UPLOAD_BYTES:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail="File exceeds 20 MB limit.",
        )

    doc_id = uuid.uuid4().hex[:12]
    user_dir = _user_dir(user)
    user_dir.mkdir(parents=True, exist_ok=True)
    dest_path = user_dir / f"{doc_id}{ext}"
    dest_path.write_bytes(content)

    # Extract text & enforce page limit
    docs_to_chunk: list[dict[str, Any]] = []
    if ext == ".pdf":
        reader = PdfReader(str(dest_path))
        if len(reader.pages) > MAX_PAGES:
            dest_path.unlink(missing_ok=True)
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"PDF exceeds {MAX_PAGES} page limit.",
            )
        pages = len(reader.pages)
        for page_num, page in enumerate(reader.pages, start=1):
            text = (page.extract_text() or "").strip()
            if text:
                docs_to_chunk.append(
                    {"text": text, "source_doc": file.filename or doc_id, "page": page_num}
                )
    else:
        pages = 1
        text = content.decode("utf-8", errors="ignore").strip()
        if text:
            docs_to_chunk.append(
                {"text": text, "source_doc": file.filename or doc_id, "page": 1}
            )

    cfg = load_config("config.yaml")
    chunks = chunk_documents(
        docs_to_chunk,
        chunk_size=cfg["chunking"]["chunk_size"],
        chunk_overlap=cfg["chunking"]["chunk_overlap"],
    )
    for c in chunks:
        c["metadata"]["doc_id"] = doc_id
        c["metadata"]["chunk_id"] = c["id"]

    store_chunks(
        chunks=chunks,
        chroma_dir=Path(cfg["paths"]["chroma_dir"]),
        collection_name=user.collection_name,
        embedding_model_name=cfg["embeddings"]["model_name"],
    )

    manifest = _load_manifest(user)
    manifest[doc_id] = {
        "doc_id": doc_id,
        "name": file.filename or f"{doc_id}{ext}",
        "path": str(dest_path),
        "pages": pages,
        "chunks": len(chunks),
        "status": "indexed",
    }
    _save_manifest(user, manifest)

    return DocumentOut(
        doc_id=doc_id,
        name=manifest[doc_id]["name"],
        pages=pages,
        chunks=len(chunks),
        status="indexed",
    )


@router.get("/{doc_id}/file")
def get_document_file(
    doc_id: str,
    user: UserContext = Depends(get_current_user),
) -> FileResponse:
    manifest = _load_manifest(user)
    if doc_id not in manifest:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Document not found.")
    file_path = Path(manifest[doc_id]["path"])
    if not file_path.exists():
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="File missing on disk.")
    return FileResponse(path=str(file_path), filename=manifest[doc_id]["name"])


@router.delete("/{doc_id}")
def delete_document(
    doc_id: str,
    user: UserContext = Depends(get_current_user),
) -> dict[str, str]:
    if user.is_demo:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Demo mode is read-only. Cannot delete sample documents.",
        )
    manifest = _load_manifest(user)
    if doc_id not in manifest:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Document not found.")

    Path(manifest[doc_id]["path"]).unlink(missing_ok=True)
    del manifest[doc_id]
    _save_manifest(user, manifest)

    cfg = load_config("config.yaml")
    chroma_dir = Path(cfg["paths"]["chroma_dir"])
    if chroma_dir.exists():
        client = chromadb.PersistentClient(path=str(chroma_dir))
        try:
            col = client.get_collection(name=user.collection_name)
            col.delete(where={"doc_id": doc_id})
        except Exception:
            pass

    return {"status": "deleted", "doc_id": doc_id}
