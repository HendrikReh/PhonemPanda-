FROM python:3.12-slim

# System deps for soundfile + Azure Speech SDK
RUN apt-get update && apt-get install -y --no-install-recommends \
    libsndfile1 \
    libssl3 \
    ca-certificates \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

# Install uv for fast dependency resolution
RUN pip install uv --no-cache-dir

COPY pyproject.toml .
RUN uv pip install --system -r pyproject.toml

COPY app/ ./app/

EXPOSE 8000
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
