# Decision Log & Experiment Notes

## Phase 0: Project Setup
- **Repository structure**: Separated `src/` (core pipeline), `eval/` (evaluation harness & metrics), `app/` (Streamlit UI), `data/raw/` (source documents), and `data/processed/` (chunks & local ChromaDB).
- **Config management**: Centralized all tunable parameters (`chunk_size`, `chunk_overlap`, `top_k`, `reranker.top_n`, `min_score_threshold`, model names) in `config.yaml` so experiments can be reproduced and logged.
- **Secrets**: `.env` is gitignored; `.env.example` documents required environment variables (`LLM_PROVIDER`, `GEMINI_API_KEY`, etc.).
- **Dependencies**: Chose `BAAI/bge-small-en-v1.5` (fast, free local embeddings), `ChromaDB` (local persistent vector store), `cross-encoder/ms-marco-MiniLM-L-6-v2` (local re-ranker), and `google-genai` (Gemini API free tier) as the default LLM.
