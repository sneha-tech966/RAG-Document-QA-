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

## Evaluation Results (`dev` split, 29 questions)

| Metric | + Re-ranker & Threshold (V1) |
| :--- | :---: |
| Recall@1 | 0.0714 |
| Recall@3 | 0.1429 |
| Recall@5 | 0.1429 |
| MRR | 0.0952 |
| Avg Correctness (1-5) | **4.00** |
| Faithfulness Rate | **89.7%** |
| Refusal Accuracy | **100%** |
| False Refusal Rate | 28.6% |
| Avg Latency (s) | 6.81 |
