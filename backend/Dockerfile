# Backend Dockerfile
FROM python:3.11-slim AS base

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y --no-install-recommends \
    tesseract-ocr \
    libtesseract-dev \
    gcc \
    libpq-dev \
    && rm -rf /var/lib/apt/lists/*

# Install Python dependencies
COPY backend/requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt

# Copy application code
COPY backend/app ./app
COPY alembic.ini ./alembic.ini
COPY alembic ./alembic
COPY ml ./ml

# Create the entrypoint inline so the build never depends on finding
# backend/entrypoint.sh in the Docker build context (Render can fail to
# deliver it, giving "/backend/entrypoint.sh": not found).
RUN printf '#!/bin/sh\nset -e\n\necho "[entrypoint] Running database migrations..."\nalembic -c /app/alembic.ini upgrade head\n\necho "[entrypoint] Starting application..."\nexec uvicorn app.main:app --host 0.0.0.0 --port "${PORT:-8000}"\n' > /app/entrypoint.sh && chmod +x /app/entrypoint.sh

# Create non-root user
RUN useradd --create-home --shell /bin/bash appuser && chown -R appuser:appuser /app && chmod +x /app/entrypoint.sh
USER appuser

EXPOSE 8000

# Health check
HEALTHCHECK --interval=30s --timeout=10s --start-period=30s --retries=3 \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/api/v1/health', timeout=5)" || exit 1

ENTRYPOINT ["/app/entrypoint.sh"]