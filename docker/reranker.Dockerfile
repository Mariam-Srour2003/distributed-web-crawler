# The re-ranker service (P17, decision D-124). Not part of the default
# start: compose profile "rerank". The CPU build of torch keeps the image
# small; the model itself is not in the image, it is downloaded once into
# the reranker-models volume on the first start.
FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    HF_HOME=/models \
    HF_HUB_DISABLE_TELEMETRY=1

RUN pip install --no-cache-dir --index-url https://download.pytorch.org/whl/cpu torch==2.5.1 \
 && pip install --no-cache-dir transformers==4.46.3 fastapi==0.115.6 uvicorn==0.32.1 sentencepiece==0.2.0

WORKDIR /app
COPY services/reranker/app.py ./app.py

RUN useradd --create-home --uid 10001 reranker && mkdir -p /models && chown reranker /models
USER reranker

EXPOSE 8000
CMD ["uvicorn", "app:app", "--host", "0.0.0.0", "--port", "8000"]
