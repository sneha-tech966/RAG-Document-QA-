"""SSE streaming /api/ask endpoint."""

import json
import time
from typing import Any, AsyncGenerator

from fastapi import APIRouter, Depends, Request
from fastapi.responses import StreamingResponse

from api.auth import UserContext, enforce_demo_limits, get_current_user
from api.schemas import AskRequest
from src.generator import generate_answer
from src.ingest import load_config
from src.llm import get_llm
from src.reranker import CrossEncoderReranker
from src.retriever import DenseRetriever

router = APIRouter(prefix="/api", tags=["ask"])


def _sse_event(event: str, data: dict[str, Any]) -> str:
    return f"event: {event}\ndata: {json.dumps(data)}\n\n"


@router.post("/ask")
async def ask_question(
    payload: AskRequest,
    request: Request,
    user: UserContext = Depends(get_current_user),
) -> StreamingResponse:
    enforce_demo_limits(request, user)

    async def event_stream() -> AsyncGenerator[str, None]:
        try:
            cfg = load_config("config.yaml")
            t0 = time.perf_counter()

            # 1. Retrieve
            t_ret = time.perf_counter()
            retriever = DenseRetriever(
                chroma_dir=cfg["paths"]["chroma_dir"],
                collection_name=user.collection_name,
                embedding_model_name=cfg["embeddings"]["model_name"],
            )
            retrieved = retriever.retrieve(payload.question, top_k=cfg["retrieval"]["top_k"])
            ret_ms = round((time.perf_counter() - t_ret) * 1000, 1)
            for idx, c in enumerate(retrieved):
                c.setdefault("chunk_id", f"{c['source_doc']}_p{c['page']}_c{c['chunk_index']}")
                c["old_rank"] = idx + 1
            yield _sse_event(
                "retrieve",
                {"stage": "retrieve", "latency_ms": ret_ms, "chunks": retrieved},
            )

            # 2. Re-rank (optional)
            top_n = cfg["reranker"]["top_n"]
            if payload.use_reranker:
                t_rr = time.perf_counter()
                reranker = CrossEncoderReranker(model_name=cfg["reranker"]["model_name"])
                selected = reranker.rerank(payload.question, retrieved, top_n=top_n)
                rr_ms = round((time.perf_counter() - t_rr) * 1000, 1)
                for idx, c in enumerate(selected):
                    c["new_rank"] = idx + 1
                yield _sse_event(
                    "rerank",
                    {"stage": "rerank", "latency_ms": rr_ms, "chunks": selected},
                )
            else:
                selected = retrieved[:top_n]
                for idx, c in enumerate(selected):
                    c["new_rank"] = idx + 1
                yield _sse_event(
                    "rerank",
                    {"stage": "rerank", "skipped": True, "latency_ms": 0.0, "chunks": selected},
                )

            # 3. Confidence Gate
            t_gate = time.perf_counter()
            if payload.use_reranker:
                threshold = cfg["reranker"].get("min_score_threshold", -2.0)
                best_score = selected[0]["rerank_score"] if selected else -999.0
            else:
                threshold = cfg["reranker"].get("cosine_threshold", 0.45)
                best_score = selected[0]["score"] if selected else 0.0

            passed = bool(selected) and best_score >= threshold
            gate_ms = round((time.perf_counter() - t_gate) * 1000, 1)
            yield _sse_event(
                "gate",
                {
                    "stage": "gate",
                    "passed": passed,
                    "best_score": best_score,
                    "threshold": threshold,
                    "latency_ms": gate_ms,
                },
            )

            if not passed:
                yield _sse_event(
                    "refusal",
                    {
                        "message": "Not found in your documents",
                        "closest_passages": selected[:3],
                    },
                )
                return

            # 4. Generate
            llm = get_llm(
                provider=cfg["llm"]["provider"],
                model_name=cfg["llm"]["model_name"],
            )
            llm_resp = generate_answer(
                question=payload.question,
                chunks=selected,
                llm=llm,
                temperature=cfg["llm"]["temperature"],
                max_tokens=cfg["llm"]["max_tokens"],
            )
            yield _sse_event("token", {"text": llm_resp.text})

            total_ms = round((time.perf_counter() - t0) * 1000, 1)
            citations = [
                {
                    "doc_id": c.get("doc_id", c["source_doc"]),
                    "doc_name": c["source_doc"],
                    "page": c["page"],
                    "chunk_id": c.get("chunk_id", f"{c['source_doc']}_p{c['page']}_c{c['chunk_index']}"),
                    "bboxes": [],
                    "passage": c["text"][:220],
                }
                for c in selected
            ]
            yield _sse_event(
                "done",
                {
                    "latency_ms": total_ms,
                    "input_tokens": llm_resp.input_tokens,
                    "output_tokens": llm_resp.output_tokens,
                    "citations": citations,
                },
            )
        except Exception as exc:
            yield _sse_event("error", {"message": str(exc)})

    return StreamingResponse(event_stream(), media_type="text/event-stream")
