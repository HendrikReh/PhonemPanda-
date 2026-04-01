# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Commands

```bash
# Install dependencies
uv venv && uv pip install -e ".[dev]"

# Run server (http://127.0.0.1:8000)
uvicorn app.main:app --host 127.0.0.1 --port 8000

# Run all tests
pytest tests/ -v

# Run a single test
pytest tests/test_assessment.py::TestNormalize::test_lowercase -v

# Prefetch Whisper model (~460 MB, optional — auto-downloads on first request)
python -c "from faster_whisper import WhisperModel; WhisperModel('small', compute_type='int8')"
```

## Architecture

Single-server app: FastAPI backend + single-page HTML frontend. No build step.

**Request flow for pronunciation assessment:**
1. Browser records audio via MediaRecorder (WebM/Opus)
2. POST `/api/assess` with multipart form (audio blob + reference word)
3. `assessment.py`: ffmpeg converts WebM → 16kHz PCM WAV via subprocess pipe
4. `faster-whisper` transcribes the audio (German, `small` model, int8)
5. Scoring: accuracy from log-probability `(1 + avg_logprob) × 100`, completeness from normalized text match, pronunciation as weighted combo. Wrong word → accuracy capped at 10.
6. Frontend renders 3-score grid and match/mismatch display

**Whisper model loading:** Lazy singleton behind `threading.Lock` in `assessment.py`. First request triggers download. Concurrent requests block on the lock, not double-init.

**Word list:** `app/words.py` — flat list of TypedDict entries `{word, hint, category}`. Adding entries or new categories requires only appending to `WORD_LIST`; the UI picks up new categories automatically.

**Frontend features:** Push-to-talk (hold spacebar), TTS word preview (🔊 normal / 🐢 slow via SpeechSynthesis API), recording playback, real-time waveform visualization.

## Key Conventions

- Use `uv add` instead of `pip install` in documentation and comments
- The project directory name has a trailing space — use quotes in shell commands: `cd "/path/PhonemPanda "`
- Audio conversion relies on system ffmpeg, not a Python library
- Tests mock `_get_model` and `_to_pcm_wav` to avoid Whisper download and ffmpeg dependency in CI
