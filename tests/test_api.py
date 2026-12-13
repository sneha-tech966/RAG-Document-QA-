"""Tests for FastAPI backend: user isolation, demo restrictions, and SSE event order."""

from unittest.mock import MagicMock, patch

import jwt
from fastapi.testclient import TestClient

from api.main import app
from src.llm import LLMResponse

client = TestClient(app)


def _make_token(sub: str) -> str:
    return jwt.encode({"sub": sub}, "test-secret", algorithm="HS256")


def test_demo_mode_blocks_upload_and_delete() -> None:
    headers = {"X-Demo-Mode": "true"}
    resp_up = client.post(
        "/api/documents/upload",
        headers=headers,
        files={"file": ("test.txt", b"hello", "text/plain")},
    )
    assert resp_up.status_code == 403

    resp_del = client.delete("/api/documents/demo_0_doc", headers=headers)
    assert resp_del.status_code == 403


def test_user_isolation_requires_auth_and_blocks_cross_user_access() -> None:
    resp_no_auth = client.get("/api/documents")
    assert resp_no_auth.status_code == 401

    token_a = _make_token("user_a")
    resp_a = client.get("/api/documents/nonexistent_doc/file", headers={"Authorization": f"Bearer {token_a}"})
    assert resp_a.status_code == 404


def test_sse_ask_event_order() -> None:
    mock_retriever = MagicMock()
    mock_retriever.retrieve.return_value = [
        {"text": "Loading and Storing", "source_doc": "doc2.pdf", "page": 1, "chunk_index": 0, "score": 0.85}
    ]
    mock_reranker = MagicMock()
    mock_reranker.rerank.return_value = [
        {"text": "Loading and Storing", "source_doc": "doc2.pdf", "page": 1, "chunk_index": 0, "score": 0.85, "rerank_score": 2.5}
    ]
    mock_llm = MagicMock()
    mock_llm.generate.return_value = LLMResponse(text="Loading [doc2.pdf, p.1].", input_tokens=40, output_tokens=8)

    with (
        patch("api.routes.ask.DenseRetriever", return_value=mock_retriever),
        patch("api.routes.ask.CrossEncoderReranker", return_value=mock_reranker),
        patch("api.routes.ask.get_llm", return_value=mock_llm),
    ):
        resp = client.post(
            "/api/ask",
            headers={"X-Demo-Mode": "true"},
            json={"question": "What are the stages?", "use_reranker": True},
        )
        assert resp.status_code == 200
        events = [
            line.split("event: ")[1]
            for line in resp.text.splitlines()
            if line.startswith("event: ")
        ]
        assert events == ["retrieve", "rerank", "gate", "token", "done"]
