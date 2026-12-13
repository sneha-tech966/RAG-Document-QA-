"""Inspect stored chunks in ChromaDB to verify ingestion quality."""

import argparse
from pathlib import Path

import chromadb

from src.ingest import load_config


def inspect_chunks(config_path: str = "config.yaml", limit: int = 5) -> None:
    """Print collection count and a sample of stored chunks."""
    cfg = load_config(config_path)
    chroma_dir = Path(cfg["paths"]["chroma_dir"])
    collection_name = cfg["paths"]["collection_name"]

    if not chroma_dir.exists():
        print(f"ChromaDB directory not found at {chroma_dir}. Run `python -m src.ingest` first.")
        return

    client = chromadb.PersistentClient(path=str(chroma_dir))
    collection = client.get_collection(name=collection_name)

    total = collection.count()
    print(f"Collection '{collection_name}' contains {total} chunks.\n")

    if total == 0:
        return

    sample = collection.get(limit=limit, include=["documents", "metadatas"])
    for idx, (doc_id, text, meta) in enumerate(
        zip(sample["ids"], sample["documents"], sample["metadatas"]), start=1
    ):
        preview = text[:200].replace("\n", " ")
        print(f"[{idx}] ID: {doc_id} | Source: {meta['source_doc']} (p.{meta['page']})")
        print(f"    Length: {len(text)} chars | Preview: {preview}...\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Inspect chunks stored in ChromaDB.")
    parser.add_argument("--config", default="config.yaml", help="Path to config.yaml")
    parser.add_argument("--limit", type=int, default=5, help="Number of sample chunks to print")
    args = parser.parse_args()
    inspect_chunks(args.config, args.limit)
