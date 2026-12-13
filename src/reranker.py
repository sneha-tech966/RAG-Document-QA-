"""Cross-encoder re-ranker for retrieved chunks."""

from typing import Any

from sentence_transformers import CrossEncoder


class CrossEncoderReranker:
    """Re-ranks retrieved chunks using a cross-encoder model."""

    def __init__(self, model_name: str = "cross-encoder/ms-marco-MiniLM-L-6-v2") -> None:
        self.model = CrossEncoder(model_name)

    def rerank(
        self, query: str, chunks: list[dict[str, Any]], top_n: int = 5
    ) -> list[dict[str, Any]]:
        """Score (query, chunk_text) pairs and return top_n chunks sorted by rerank_score."""
        if not chunks:
            return []

        pairs = [(query, c["text"]) for c in chunks]
        scores = self.model.predict(pairs)

        reranked = []
        for chunk, score in zip(chunks, scores):
            updated = dict(chunk)
            updated["rerank_score"] = round(float(score), 4)
            reranked.append(updated)

        reranked.sort(key=lambda x: x["rerank_score"], reverse=True)
        return reranked[:top_n]
