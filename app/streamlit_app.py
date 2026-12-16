"""Streamlit UI for Grounded Document Q&A (RAG + Re-ranker)."""

import json
import sys
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import altair as alt
import pandas as pd
import streamlit as st

from src.generator import REFUSAL_MESSAGE
from src.ingest import run_ingestion
from src.pipeline import RAGPipeline

st.set_page_config(page_title="Grounded Document Q&A", page_icon="📄", layout="wide")


def inject_styles() -> None:
    """Load custom neo-brutalist CSS from app/assets/style.css."""
    css_path = Path(__file__).parent / "assets" / "style.css"
    if css_path.exists():
        st.markdown(f"<style>{css_path.read_text(encoding='utf-8')}</style>", unsafe_allow_html=True)


@st.cache_resource
def load_pipeline() -> RAGPipeline:
    """Cache RAGPipeline; auto-ingest sample docs if ChromaDB is missing."""
    if not Path("data/processed/chroma_db").exists():
        run_ingestion("config.yaml")
    return RAGPipeline(config_path="config.yaml")


def load_eval_reports(results_dir: str = "eval/results") -> list[dict[str, Any]]:
    """Load all evaluation JSON reports sorted newest first."""
    path = Path(results_dir)
    if not path.exists():
        return []
    files = sorted(path.glob("eval_*.json"), reverse=True)
    return [json.loads(f.read_text(encoding="utf-8")) for f in files]


def render_hero() -> None:
    """Render the neo-brutalist hero card and marquee ribbon."""
    st.markdown(
        """
        <div class="nb-hero">
          <h1>Ask your documents. Get grounded answers.</h1>
          <p style="color:#5B5B50; margin:0 0 10px 0; font-size:1.02rem;">
            Dense retrieval + cross-encoder re-ranking + confidence gating, with verifiable sources.
          </p>
          <span class="nb-pill">Dense Retrieval</span>
          <span class="nb-pill">Cross-Encoder Re-rank</span>
          <span class="nb-pill nb-pill-accent">Cited Sources</span>
        </div>
        <div class="nb-marquee-wrap" aria-hidden="true">
          <div class="nb-marquee-track">
            GROUNDED &bull; CITED &bull; EVALUATED &bull; ZERO HALLUCINATION &bull;
            GROUNDED &bull; CITED &bull; EVALUATED &bull; ZERO HALLUCINATION &bull;
            GROUNDED &bull; CITED &bull; EVALUATED &bull; ZERO HALLUCINATION &bull;
          </div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_sidebar() -> bool:
    """Render Settings and Documents cards in the sidebar; return use_reranker."""
    with st.sidebar:
        st.markdown("### Settings")
        use_reranker = st.toggle("Enable Cross-Encoder Re-ranker", value=True)
        status_text = "ON: Dense + Re-rank" if use_reranker else "OFF: Dense only"
        pill_cls = "nb-pill nb-pill-accent" if use_reranker else "nb-pill"
        st.markdown(f'<span class="{pill_cls}">{status_text}</span>', unsafe_allow_html=True)
        st.caption("Toggle to compare dense retrieval alone vs. cross-encoder re-ranking.")

        st.divider()
        st.markdown("### Documents")
        uploaded_files = st.file_uploader(
            "Drop PDF, TXT, MD or HTML files here",
            type=["pdf", "txt", "md", "html", "htm"],
            accept_multiple_files=True,
        )
        if uploaded_files and st.button("Ingest Uploaded Docs"):
            raw_dir = Path("data/raw")
            raw_dir.mkdir(parents=True, exist_ok=True)
            for f in uploaded_files:
                (raw_dir / f.name).write_bytes(f.getbuffer())
            with st.spinner("Chunking, embedding, and indexing..."):
                run_ingestion("config.yaml")
                load_pipeline.clear()
            st.session_state["indexed_files"] = [f.name for f in uploaded_files]
            st.success(f"Indexed {len(uploaded_files)} file(s).")

        raw_docs = list(Path("data/raw").glob("*")) if Path("data/raw").exists() else []
        st.caption(f"Indexed documents in library: **{len(raw_docs)}**")
    return use_reranker


def render_answer_card(result: dict[str, Any], use_reranker: bool) -> None:
    """Render the answer card or friendly refusal card."""
    is_refusal = REFUSAL_MESSAGE.lower() in result["answer"].lower()
    mode_label = "Re-ranker ON" if use_reranker else "Re-ranker OFF"

    if is_refusal:
        st.warning(f"**Not found in your documents.** ({mode_label} · {result['latency_s']}s)")
        return

    st.markdown(
        f"""
        <div class="nb-answer-header">
          <span>Answer</span>
          <span style="font-size:0.78rem;">{mode_label} &bull; {result['latency_s']}s &bull; {result['input_tokens']} in / {result['output_tokens']} out</span>
        </div>
        <div class="nb-answer-body">{result['answer']}</div>
        """,
        unsafe_allow_html=True,
    )


def render_sources(result: dict[str, Any], use_reranker: bool) -> None:
    """Render numbered source cards with scores and passages."""
    if not result.get("sources"):
        return
    st.markdown("#### Sources")
    for idx, src in enumerate(result["sources"], start=1):
        score_str = (
            f"rerank={src.get('rerank_score', 'N/A')} | dense={src['score']}"
            if use_reranker
            else f"dense={src['score']}"
        )
        with st.expander(f"[{idx}] {src['source_doc']} — Page {src['page']} ({score_str})"):
            st.write(src["snippet"] + "...")


def render_eval_tab() -> None:
    """Render Evaluation Results tab with metrics, chart, and filterable table."""
    reports = load_eval_reports()
    if not reports:
        st.info("No evaluation results found. Run `python -m eval.run_eval --split dev` first.")
        return

    latest = reports[0]
    summary = latest["summary"]

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Recall@5", f"{summary.get('recall@5', 0):.2f}")
    c2.metric("MRR", f"{summary.get('mrr', 0):.2f}")
    c3.metric("Faithfulness", f"{summary.get('faithfulness_rate', 0):.0%}")
    c4.metric("Avg Latency", f"{summary.get('avg_latency_s', 0):.2f}s")

    chart_df = pd.DataFrame(
        {
            "Metric": ["Recall@1", "Recall@3", "Recall@5", "MRR", "Faithfulness", "Refusal Acc"],
            "Score": [
                summary.get("recall@1", 0),
                summary.get("recall@3", 0),
                summary.get("recall@5", 0),
                summary.get("mrr", 0),
                summary.get("faithfulness_rate", 0),
                summary.get("refusal_accuracy", 0),
            ],
        }
    )
    chart = (
        alt.Chart(chart_df)
        .mark_bar(color="#E8472B", cornerRadiusTopLeft=6, cornerRadiusTopRight=6)
        .encode(x=alt.X("Metric:N", sort=None), y=alt.Y("Score:Q", scale=alt.Scale(domain=[0, 1])))
        .properties(height=280)
    )
    st.altair_chart(chart, use_container_width=True)

    df = pd.DataFrame(latest["results"])
    q_types = ["All"] + sorted(df["question_type"].dropna().unique().tolist())
    selected_type = st.selectbox("Filter by question type", q_types)
    if selected_type != "All":
        df = df[df["question_type"] == selected_type]

    st.dataframe(df, use_container_width=True)
    st.download_button(
        "Download CSV",
        data=df.to_csv(index=False).encode("utf-8"),
        file_name="eval_results.csv",
        mime="text/csv",
    )


def main() -> None:
    inject_styles()
    use_reranker = render_sidebar()
    render_hero()

    tab_qa, tab_eval = st.tabs(["Ask a Question", "Evaluation Results"])

    with tab_qa:
        st.markdown("**Try an example:**")
        examples = [
            "What are the five key stages of RAG?",
            "What does the retriever do in RAG?",
            "What is the capital of Mars?",
        ]
        cols = st.columns(len(examples))
        for col, ex in zip(cols, examples):
            if col.button(ex, key=f"ex_{ex}"):
                st.session_state["question_input"] = ex

        question = st.text_input(
            "Your question",
            key="question_input",
            placeholder="Ask anything grounded in your uploaded documents...",
        )

        if st.button("Ask", type="primary") and question.strip():
            with st.spinner("Retrieving and re-ranking..."):
                try:
                    pipeline = load_pipeline()
                    st.session_state["last_result"] = pipeline.ask(question, use_reranker=use_reranker)
                except Exception as exc:
                    st.error(f"Could not process question: {exc}")

        if "last_result" in st.session_state:
            res = st.session_state["last_result"]
            render_answer_card(res, use_reranker)
            render_sources(res, use_reranker)

    with tab_eval:
        render_eval_tab()


if __name__ == "__main__":
    main()
