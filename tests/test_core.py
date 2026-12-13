"""Unit and smoke tests for core RAG components."""

from unittest.mock import MagicMock

from eval.metrics import compute_mrr, compute_recall_at_k, is_refusal
from src.generator import REFUSAL_MESSAGE, generate_answer
from src.ingest import chunk_documents
from src.llm import LLMResponse


def test_chunk_documents_splits_and_preserves_metadata() -> None:
    docs = [{"text": "A " * 600, "source_doc": "sample.pdf", "page": 3}]
    chunks = chunk_documents(docs, chunk_size=500, chunk_overlap=100)

    assert len(chunks) > 1
    assert chunks[0]["metadata"]["source_doc"] == "sample.pdf"
    assert chunks[0]["metadata"]["page"] == 3
    assert chunks[0]["id"] == "sample.pdf_p3_c0"


def test_retrieval_metrics_recall_and_mrr() -> None:
    chunks = [
        {"source_doc": "other.pdf", "text": "unrelated"},
        {"source_doc": "doc2.pdf", "text": "the five key stages of RAG are Loading..."},
        {"source_doc": "doc3.pdf", "text": "retriever"},
    ]
    assert compute_recall_at_k(chunks, "doc2.pdf", "five key stages", k=1) == 0.0
    assert compute_recall_at_k(chunks, "doc2.pdf", "five key stages", k=3) == 1.0
    assert compute_mrr(chunks, "doc2.pdf", "five key stages") == 0.5


def test_is_refusal_detects_refusal_message() -> None:
    assert is_refusal(REFUSAL_MESSAGE) is True
    assert is_refusal("The five stages are Loading, Storing...") is False


def test_generate_answer_smoke_with_mock_llm() -> None:
    mock_llm = MagicMock()
    mock_llm.generate.return_value = LLMResponse(
        text="Loading and Storing [doc2.pdf, p.1].",
        input_tokens=50,
        output_tokens=10,
    )
    chunks = [{"text": "Loading and Storing", "source_doc": "doc2.pdf", "page": 1, "score": 0.9}]
    resp = generate_answer("What are the stages?", chunks, mock_llm)

    assert "doc2.pdf" in resp.text
    assert resp.input_tokens == 50
    mock_llm.generate.assert_called_once()
