# Grounded Document Q&A (RAG + Re-ranker + Eval Harness)

A grounded Document Question-Answering bot built with Retrieval-Augmented Generation (RAG), a cross-encoder re-ranker, confidence-based refusal gating, and a quantitative evaluation harness.

## Architecture

```mermaid
flowchart LR
    Q[User Question] --> R[Dense Retriever<br/>bge-small-en-v1.5 + ChromaDB]
    R -->|Top 20| RR[Cross-Encoder Re-ranker<br/>ms-marco-MiniLM-L-6-v2]
    RR -->|Top 5| G{Confidence >= Threshold?}
    G -->|No| REF[Refuse without LLM]
    G -->|Yes| LLM[Gemini API<br/>Grounded Prompt + Citations]
```

## Setup

1. **Create a virtual environment & install dependencies:**
   ```powershell
   python -m venv .venv
   .\.venv\Scripts\Activate.ps1
   pip install -r requirements.txt
   ```
2. **Configure environment variables:**
   ```powershell
   Copy-Item .env.example .env
   # Add your GEMINI_API_KEY in .env
   ```
3. **Ingest documents** (place `.pdf`, `.txt`, `.md`, or `.html` files in `data/raw/`):
   ```powershell
   python -m src.ingest --config config.yaml
   ```

## Usage

- **Ask a question via CLI:**
  ```powershell
  python -m src.pipeline --question "What are the five key stages of RAG?"
  ```
- **Run evaluation harness:**
  ```powershell
  python -m eval.run_eval --config config.yaml --split dev
  ```
- **Launch Streamlit UI:**
  ```powershell
  streamlit run app/streamlit_app.py
  ```
- **Run tests:**
  ```powershell
  pytest
  ```

## Evaluation Results (`dev` split, 3-item template)

| Metric | Baseline (Dense Only) | + Re-ranker & Threshold |
| :--- | :---: | :---: |
| Recall@5 | 0.50 | 0.50 |
| MRR | 0.50 | 0.50 |
| Avg Correctness (1-5) | 4.67 | 4.33 |
| Faithfulness Rate | 0.67 | **1.00** |
| Refusal Accuracy | 1.00 | 1.00 |
| False Refusal Rate | 0.00 | 0.00 |
| Avg Latency (s) | 0.84 | 2.93 |
