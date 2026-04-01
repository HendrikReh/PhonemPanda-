FROM python:3.12-slim

# System deps for audio conversion
RUN apt-get update && apt-get install -y --no-install-recommends \
    ffmpeg \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

# Install uv for fast dependency resolution
RUN pip install uv --no-cache-dir

COPY pyproject.toml .
RUN uv pip install --system -r pyproject.toml

# Prefetch Whisper model so the image is self-contained
RUN python -c "from faster_whisper import WhisperModel; WhisperModel('small', compute_type='int8')"

COPY app/ ./app/
COPY static/ ./static/

EXPOSE 8000
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
