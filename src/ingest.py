"""Document ingestion pipeline: load, chunk, embed, and store in ChromaDB."""

import argparse
import logging
from pathlib import Path
from typing import Any

import chromadb
import yaml
from langchain_text_splitters import RecursiveCharacterTextSplitter
from pypdf import PdfReader
from sentence_transformers import SentenceTransformer

logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
logger = logging.getLogger(__name__)

SUPPORTED_EXTENSIONS = {".pdf", ".txt", ".md", ".html", ".htm"}


def load_config(config_path: str = "config.yaml") -> dict[str, Any]:
    """Load YAML configuration."""
    with open(config_path, "r", encoding="utf-8") as f:
        return yaml.safe_load(f)


def load_documents(raw_dir: Path) -> list[dict[str, Any]]:
    """Load supported documents from raw_dir, returning text + metadata per page/file."""
    if not raw_dir.exists():
        raise FileNotFoundError(f"Raw data directory not found: {raw_dir}")

    docs: list[dict[str, Any]] = []
    files = sorted(
        p for p in raw_dir.rglob("*") if p.is_file() and p.suffix.lower() in SUPPORTED_EXTENSIONS
    )

    if not files:
        logger.warning("No supported documents found in %s", raw_dir)
        return docs

    for file_path in files:
        ext = file_path.suffix.lower()
        if ext == ".pdf":
            reader = PdfReader(str(file_path))
            for page_num, page in enumerate(reader.pages, start=1):
                text = (page.extract_text() or "").strip()
                if text:
                    docs.append(
                        {
                            "text": text,
                            "source_doc": file_path.name,
                            "page": page_num,
                        }
                    )
        else:
            text = file_path.read_text(encoding="utf-8", errors="ignore").strip()
            if text:
                docs.append(
                    {
                        "text": text,
                        "source_doc": file_path.name,
                        "page": 1,
                    }
                )

    logger.info("Loaded %d page/file entries from %d files.", len(docs), len(files))
    return docs


def chunk_documents(
    docs: list[dict[str, Any]], chunk_size: int, chunk_overlap: int
) -> list[dict[str, Any]]:
    """Split loaded documents into overlapping text chunks with metadata."""
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=chunk_size,
        chunk_overlap=chunk_overlap,
        separators=["\n\n", "\n", ". ", " ", ""],
    )

    chunks: list[dict[str, Any]] = []
    for doc in docs:
        splits = splitter.split_text(doc["text"])
        for idx, chunk_text in enumerate(splits):
            chunks.append(
                {
                    "id": f"{doc['source_doc']}_p{doc['page']}_c{idx}",
                    "text": chunk_text,
                    "metadata": {
                        "source_doc": doc["source_doc"],
                        "page": doc["page"],
                        "chunk_index": idx,
                    },
                }
            )

    logger.info("Created %d chunks (size=%d, overlap=%d).", len(chunks), chunk_size, chunk_overlap)
    return chunks


def store_chunks(
    chunks: list[dict[str, Any]],
    chroma_dir: Path,
    collection_name: str,
    embedding_model_name: str,
) -> None:
    """Embed chunks locally and upsert them into a persistent ChromaDB collection."""
    if not chunks:
        logger.warning("No chunks to store. Skipping ChromaDB upsert.")
        return

    logger.info("Loading embedding model: %s", embedding_model_name)
    model = SentenceTransformer(embedding_model_name)

    texts = [c["text"] for c in chunks]
    embeddings = model.encode(texts, show_progress_bar=True, normalize_embeddings=True).tolist()

    chroma_dir.mkdir(parents=True, exist_ok=True)
    client = chromadb.PersistentClient(path=str(chroma_dir))
    collection = client.get_or_create_collection(
        name=collection_name,
        metadata={"hnsw:space": "cosine"},
    )

    collection.upsert(
        ids=[c["id"] for c in chunks],
        documents=texts,
        embeddings=embeddings,
        metadatas=[c["metadata"] for c in chunks],
    )
    logger.info("Stored %d chunks in ChromaDB collection '%s'.", len(chunks), collection_name)


def run_ingestion(config_path: str = "config.yaml") -> None:
    """Run the full ingestion pipeline."""
    cfg = load_config(config_path)
    raw_dir = Path(cfg["paths"]["raw_data_dir"])
    chroma_dir = Path(cfg["paths"]["chroma_dir"])

    docs = load_documents(raw_dir)
    if not docs:
        return

    chunks = chunk_documents(
        docs,
        chunk_size=cfg["chunking"]["chunk_size"],
        chunk_overlap=cfg["chunking"]["chunk_overlap"],
    )
    store_chunks(
        chunks=chunks,
        chroma_dir=chroma_dir,
        collection_name=cfg["paths"]["collection_name"],
        embedding_model_name=cfg["embeddings"]["model_name"],
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Ingest documents into ChromaDB.")
    parser.add_argument("--config", default="config.yaml", help="Path to config.yaml")
    args = parser.parse_args()
    run_ingestion(args.config)
