FROM python:3.11-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY config.yaml .
COPY src/ src/
COPY api/ api/
COPY eval/ eval/
COPY data/raw/ data/raw/

# Pre-ingest sample documents for Demo Mode
RUN python -m src.ingest --config config.yaml

EXPOSE 7860

CMD ["uvicorn", "api.main:app", "--host", "0.0.0.0", "--port", "7860"]
