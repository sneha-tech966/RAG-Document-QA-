"""Streamlit UI for the RAG Document Q&A Bot."""

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import pandas as pd
import streamlit as st

from src.ingest import run_ingestion
from src.pipeline import RAGPipeline

st.set_page_config(page_title="RAG Document Q&A", page_icon="📄", layout="wide")


@st.cache_resource
def load_pipeline() -> RAGPipeline:
    """Cache the RAGPipeline so models load only once; auto-ingest if ChromaDB is missing."""
    if not Path("data/processed/chroma_db").exists():
        run_ingestion("config.yaml")
    return RAGPipeline(config_path="config.yaml")


def load_latest_eval_results(results_dir: str = "eval/results") -> dict | None:
    """Load the most recent JSON evaluation report."""
    path = Path(results_dir)
    if not path.exists():
        return None
    files = sorted(path.glob("eval_*.json"), reverse=True)
    if not files:
        return None
    return json.loads(files[0].read_text(encoding="utf-8"))


st.title("📄 Grounded Document Q&A (RAG + Re-ranker)")

with st.sidebar:
    st.header("Settings")
    use_reranker = st.toggle("Enable Cross-Encoder Re-ranker", value=True)
    st.caption(
        "Toggle the re-ranker on/off to compare dense retrieval alone vs. "
        "dense retrieval + cross-encoder re-ranking."
    )

    st.divider()
    st.header("Upload Documents")
    uploaded_files = st.file_uploader(
        "Add PDF, TXT, MD, or HTML files",
        type=["pdf", "txt", "md", "html", "htm"],
        accept_multiple_files=True,
    )
    if uploaded_files and st.button("Ingest Uploaded Docs"):
        raw_dir = Path("data/raw")
        raw_dir.mkdir(parents=True, exist_ok=True)
        for f in uploaded_files:
            (raw_dir / f.name).write_bytes(f.getbuffer())
        with st.spinner("Chunking, embedding, and storing in ChromaDB..."):
            run_ingestion("config.yaml")
            load_pipeline.clear()
        st.success(f"Ingested {len(uploaded_files)} file(s)! Ready for questions.")

tab_qa, tab_eval = st.tabs(["Ask a Question", "Evaluation Results"])

with tab_qa:
    question = st.text_input(
        "Ask a question about your documents:",
        placeholder="e.g., What are the five key stages of RAG?",
    )

    if st.button("Ask", type="primary") and question.strip():
        with st.spinner("Retrieving and generating answer..."):
            pipeline = load_pipeline()
            result = pipeline.ask(question, use_reranker=use_reranker)

        st.subheader("Answer")
        st.write(result["answer"])
        st.caption(
            f"Latency: {result['latency_s']}s | "
            f"Tokens: {result['input_tokens']} in / {result['output_tokens']} out"
        )

        if result["sources"]:
            st.subheader("Sources")
            for src in result["sources"]:
                score_label = (
                    f"rerank={src.get('rerank_score', 'N/A')}"
                    if use_reranker
                    else f"sim={src['score']}"
                )
                with st.expander(f"{src['source_doc']} — Page {src['page']} ({score_label})"):
                    st.write(src["snippet"] + "...")

        with st.expander("Retrieved Chunks (Before & After Re-ranking)"):
            st.write(f"Total retrieved (dense top-k): {len(result['retrieved_chunks'])}")
            for idx, chunk in enumerate(result["retrieved_chunks"][:10], start=1):
                st.markdown(
                    f"**#{idx}** `{chunk['source_doc']}` (p.{chunk['page']}) | "
                    f"Dense sim: `{chunk['score']}`"
                )
                st.caption(chunk["text"][:250] + "...")

with tab_eval:
    st.subheader("Latest Evaluation Report")
    report = load_latest_eval_results()
    if not report:
        st.info("No evaluation results found yet. Run `python -m eval.run_eval --split dev` first.")
    else:
        summary = report["summary"]
        col1, col2, col3, col4 = st.columns(4)
        col1.metric("Recall@5", summary.get("recall@5", 0.0))
        col2.metric("MRR", summary.get("mrr", 0.0))
        col3.metric("Refusal Accuracy", summary.get("refusal_accuracy", 0.0))
        col4.metric("Avg Latency (s)", summary.get("avg_latency_s", 0.0))

        chart_df = pd.DataFrame(
            {
                "Metric": ["Recall@1", "Recall@3", "Recall@5", "MRR", "Faithfulness", "Refusal Acc"],
                "Score": [
                    summary.get("recall@1", 0.0),
                    summary.get("recall@3", 0.0),
                    summary.get("recall@5", 0.0),
                    summary.get("mrr", 0.0),
                    summary.get("faithfulness_rate", 0.0),
                    summary.get("refusal_accuracy", 0.0),
                ],
            }
        ).set_index("Metric")
        st.bar_chart(chart_df)

        st.subheader("Per-Question Results")
        st.dataframe(pd.DataFrame(report["results"]), use_container_width=True)
