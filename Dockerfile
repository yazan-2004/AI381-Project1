FROM python:3.12-slim-bookworm AS dependencies
WORKDIR /build
COPY requirements-runtime.txt .
RUN python -m venv /opt/venv \
    && /opt/venv/bin/pip install --no-cache-dir --requirement requirements-runtime.txt

FROM python:3.12-slim-bookworm
LABEL org.opencontainers.image.source="https://github.com/yazan-2004/AI381-Project1"
ENV PATH="/opt/venv/bin:$PATH" \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1
WORKDIR /app
COPY --from=dependencies /opt/venv /opt/venv
COPY app/ ./app/
COPY agent/ ./agent/
COPY models/churn_model.joblib ./models/churn_model.joblib
RUN apt-get update \
    && apt-get upgrade -y --no-install-recommends \
    && rm -rf /var/lib/apt/lists/*
USER 10001:10001
EXPOSE 8000

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
