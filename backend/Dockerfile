FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

WORKDIR /app

# Create a non-root user for security
RUN groupadd --system appuser && useradd --system --gid appuser --create-home appuser

# Install dependencies first for Docker layer caching (editable install so /app/app is always used)
COPY pyproject.toml README.md ./
RUN mkdir -p app && touch app/__init__.py \
    && pip install --upgrade pip \
    && pip install -e ".[dev]"

# Copy application code
COPY alembic.ini ./
COPY migrations ./migrations
COPY app ./app
COPY tests ./tests

# Ensure upload storage directory exists and belongs to appuser
RUN mkdir -p /app/storage/uploads && chown -R appuser:appuser /app

USER appuser

EXPOSE 8000

CMD ["sh", "-c", "alembic upgrade head && uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8000}"]
