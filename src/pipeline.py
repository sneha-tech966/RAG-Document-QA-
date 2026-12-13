"""End-to-end RAG pipeline tying retrieval and generation together."""

import argparse
import logging
import time
from typing import Any

from src.generator import REFUSAL_MESSAGE, generate_answer
from src.ingest import load_config
from src.llm import get_llm
from src.reranker import CrossEncoderReranker
from src.retriever import DenseRetriever

logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")


class RAGPipeline:
    """End-to-end Document Q&A pipeline."""

    def __init__(self, config_path: str = "config.yaml") -> None:
        self.cfg = load_config(config_path)
        self.retriever = DenseRetriever(
            chroma_dir=self.cfg["paths"]["chroma_dir"],
            collection_name=self.cfg["paths"]["collection_name"],
            embedding_model_name=self.cfg["embeddings"]["model_name"],
        )
        self.llm = get_llm(
            provider=self.cfg["llm"]["provider"],
            model_name=self.cfg["llm"]["model_name"],
        )
        self.reranker = CrossEncoderReranker(
            model_name=self.cfg["reranker"]["model_name"]
        )

    def ask(self, question: str, use_reranker: bool | None = None) -> dict[str, Any]:
        """Run retrieval (+ optional re-ranking) + generation for a single question."""
        start_time = time.perf_counter()

        top_k = self.cfg["retrieval"]["top_k"]
        top_n = self.cfg["reranker"]["top_n"]
        rerank_enabled = (
            use_reranker if use_reranker is not None else self.cfg["reranker"]["enabled"]
        )

        retrieved_chunks = self.retriever.retrieve(question, top_k=top_k)
        if rerank_enabled:
            selected_chunks = self.reranker.rerank(question, retrieved_chunks, top_n=top_n)
            min_threshold = self.cfg["reranker"].get("min_score_threshold", -2.0)
            if not selected_chunks or selected_chunks[0]["rerank_score"] < min_threshold:
                latency_s = round(time.perf_counter() - start_time, 3)
                return {
                    "question": question,
                    "answer": REFUSAL_MESSAGE,
                    "sources": [],
                    "retrieved_chunks": retrieved_chunks,
                    "latency_s": latency_s,
                    "input_tokens": 0,
                    "output_tokens": 0,
                }
        else:
            selected_chunks = retrieved_chunks[:top_n]

        llm_resp = generate_answer(
            question=question,
            chunks=selected_chunks,
            llm=self.llm,
            temperature=self.cfg["llm"]["temperature"],
            max_tokens=self.cfg["llm"]["max_tokens"],
        )

        latency_s = round(time.perf_counter() - start_time, 3)

        return {
            "question": question,
            "answer": llm_resp.text,
            "sources": [
                {
                    "source_doc": c["source_doc"],
                    "page": c["page"],
                    "score": c["score"],
                    "snippet": c["text"][:200],
                }
                for c in selected_chunks
            ],
            "retrieved_chunks": retrieved_chunks,
            "latency_s": latency_s,
            "input_tokens": llm_resp.input_tokens,
            "output_tokens": llm_resp.output_tokens,
        }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Ask a question using the RAG pipeline.")
    parser.add_argument("--question", required=True, help="Question to ask")
    parser.add_argument("--config", default="config.yaml", help="Path to config.yaml")
    args = parser.parse_args()

    pipeline = RAGPipeline(config_path=args.config)
    result = pipeline.ask(args.question)

    print(f"\nQuestion: {result['question']}")
    print(f"\nAnswer:\n{result['answer']}")
    print(f"\nLatency: {result['latency_s']}s | Tokens: {result['input_tokens']} in / {result['output_tokens']} out")
    print("\nSources:")
    for src in result["sources"]:
        print(f"  - {src['source_doc']} (p.{src['page']}, score={src['score']})")
