# Decision Log & Experiment Notes

## Phase 0: Project Setup
- **Repository structure**: Separated `src/` (core pipeline), `eval/` (evaluation harness & metrics), `app/` (Streamlit UI), `data/raw/` (source documents), and `data/processed/` (chunks & local ChromaDB).
- **Config management**: Centralized all tunable parameters (`chunk_size`, `chunk_overlap`, `top_k`, `reranker.top_n`, `min_score_threshold`, model names) in `config.yaml` so experiments can be reproduced and logged.
- **Secrets**: `.env` is gitignored; `.env.example` documents required environment variables (`LLM_PROVIDER`, `GEMINI_API_KEY`, etc.).
- **Dependencies**: Chose `BAAI/bge-small-en-v1.5` (fast, free local embeddings), `ChromaDB` (local persistent vector store), `cross-encoder/ms-marco-MiniLM-L-6-v2` (local re-ranker), and `google-genai` (Gemini API free tier) as the default LLM.

## Phase 1: Ingestion
- **Document loading**: `src/ingest.py` loads `.pdf` (page-by-page via `pypdf`) and `.txt`/`.md`/`.html` from `data/raw/`.
- **Chunking**: Used `RecursiveCharacterTextSplitter` with `chunk_size=800` and `chunk_overlap=150`.
  - *Trade-off*: Smaller chunks (e.g., 300–500) improve precision for exact fact lookup but can lose surrounding context for summaries. Larger chunks (e.g., 1000+) preserve context but dilute embedding similarity and can crowd the LLM prompt. Overlap (150 chars) prevents sentences/ideas from being cut in half at boundaries.
- **Embeddings & Storage**: Embedded locally with `BAAI/bge-small-en-v1.5` (normalized cosine embeddings) and persisted in ChromaDB (`data/processed/chroma_db`).

## Phase 2: Retrieval + Generation
- **Pluggable LLM (`src/llm.py`)**: Created `BaseLLM` abstract class and `GeminiLLM` implementation using `google-genai` (`gemini-2.5-flash`). Swapping providers later only requires adding a subclass and updating `get_llm()`.
- **Dense Retriever (`src/retriever.py`)**: Queries ChromaDB with normalized `BAAI/bge-small-en-v1.5` embeddings and converts cosine distance (`1 - similarity`) back to similarity scores.
- **Grounded Prompt (`src/generator.py`)**: Instructs the LLM to answer *only* from retrieved context, cite `[source_doc, p.page]`, and return a fixed refusal string when context is insufficient.
- **Pipeline (`src/pipeline.py`)**: Connects retrieval and generation, tracks latency and token usage, and exposes a CLI.

## Phase 3: Evaluation Harness
- **Eval set (`eval/eval_set.json`)**: Created 3-entry template + `eval/validate_eval_set.py` schema validator (`fact`, `multi_hop`, `summary`, `unanswerable`; `dev` vs `test` splits).
- **Metrics (`eval/metrics.py`)**: Implemented `recall@1/3/5`, `MRR`, LLM-as-judge correctness (1–5), LLM-as-judge faithfulness (0/1), refusal accuracy, and false refusal rate.
- **Runner (`eval/run_eval.py`)**: Evaluates a split and saves timestamped JSON + CSV reports alongside `config.yaml` in `eval/results/`.

## Phase 4: Re-ranker
- **Cross-Encoder (`src/reranker.py`)**: Added `CrossEncoderReranker` using `cross-encoder/ms-marco-MiniLM-L-6-v2` to re-score the top-20 dense retrieval candidates and select the top-5.
- **Pipeline (`src/pipeline.py`)**: Added `use_reranker` flag (defaulting to `config.yaml`'s `reranker.enabled: true`) so we can toggle it in evals and the Streamlit UI.

## Phase 5: Refusal Threshold Tuning
- **Confidence Gating (`src/pipeline.py`)**: Added `min_score_threshold` check on the top re-ranked chunk's `rerank_score`. If below threshold (`-2.0` default for `ms-marco-MiniLM-L-6-v2` logits), the pipeline refuses immediately without calling the LLM (`0` tokens used).

## Phase 6: Streamlit UI, Tests & Documentation
- **UI (`app/streamlit_app.py`)**: Built a 2-tab Streamlit app with a re-ranker on/off sidebar toggle, source citations, expandable before/after chunk scores, and an Evaluation Results tab with metrics and charts.
- **Tests (`tests/test_core.py`)**: Added `pytest` unit and smoke tests for chunking, retrieval metrics, refusal detection, and grounded generation.
- **Docs (`README.md`)**: Added Mermaid architecture diagram, setup/usage instructions, and baseline vs. re-ranker results table.

## V1 Full Evaluation (`dev` split, 29 questions, 2026-12-16)
- **Results**: `recall@5 = 0.1429`, `MRR = 0.0952`, `avg_correctness = 4.00/5`, `faithfulness_rate = 0.8966`, `refusal_accuracy = 1.00`, `false_refusal_rate = 0.2857`, `avg_latency_s = 6.81s`.
- **Observations**:
  - `refusal_accuracy = 1.00` and `faithfulness_rate = 89.7%` show strong hallucination control.
  - `false_refusal_rate = 28.6%` indicates `min_score_threshold = -2.0` is slightly strict for some answerable questions; lowering it (e.g. to `-3.5`) is a clear next tuning step.
