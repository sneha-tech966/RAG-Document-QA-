"""Dense retrieval from ChromaDB."""

import logging
from pathlib import Path
from typing import Any

import chromadb
from sentence_transformers import SentenceTransformer

logger = logging.getLogger(__name__)


class DenseRetriever:
    """Retrieves top-k relevant chunks from ChromaDB using dense embeddings."""

    def __init__(
        self,
        chroma_dir: str | Path,
        collection_name: str,
        embedding_model_name: str,
    ) -> None:
        chroma_path = Path(chroma_dir)
        if not chroma_path.exists():
            raise FileNotFoundError(
                f"ChromaDB directory not found at {chroma_path}. Run `python -m src.ingest` first."
            )

        self.client = chromadb.PersistentClient(path=str(chroma_path))
        self.collection = self.client.get_collection(name=collection_name)
        self.model = SentenceTransformer(embedding_model_name)

    def retrieve(self, query: str, top_k: int = 20) -> list[dict[str, Any]]:
        """Return top_k chunks sorted by cosine similarity (higher is better)."""
        if not query.strip():
            return []

        query_embedding = self.model.encode(query, normalize_embeddings=True).tolist()
        results = self.collection.query(
            query_embeddings=[query_embedding],
            n_results=top_k,
            include=["documents", "metadatas", "distances"],
        )

        docs = results.get("documents", [[]])[0]
        metas = results.get("metadatas", [[]])[0]
        distances = results.get("distances", [[]])[0]

        chunks: list[dict[str, Any]] = []
        for text, meta, dist in zip(docs, metas, distances):
            # Chroma cosine distance = 1 - cosine_similarity
            similarity = 1.0 - float(dist)
            chunks.append(
                {
                    "text": text,
                    "source_doc": meta.get("source_doc", "unknown"),
                    "page": meta.get("page", 1),
                    "chunk_index": meta.get("chunk_index", 0),
                    "score": round(similarity, 4),
                }
            )

        if not chunks:
            logger.warning("Retrieval returned 0 chunks for query: %s", query)

        return chunks
