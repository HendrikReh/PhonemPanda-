# Whisper Migration Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Replace Azure Speech Services with local Whisper (via `faster-whisper`) for free, offline pronunciation assessment.

**Architecture:** FastAPI backend uses `faster-whisper` with the `small` model to transcribe recorded audio and derive pronunciation scores from log-probability confidence. ffmpeg converts browser WebM/Opus to PCM WAV. The model is lazily loaded behind a threading lock. The frontend is simplified to show 3 scores and a recognized-vs-expected display.

**Tech Stack:** Python 3.12, FastAPI, faster-whisper, ffmpeg, pytest

**Spec:** `docs/superpowers/specs/2026-04-01-whisper-migration-design.md`

---

## File Structure

| File | Action | Responsibility |
|---|---|---|
| `app/assessment.py` | Rewrite | Audio conversion + Whisper-based pronunciation assessment |
| `app/config.py` | Delete | No longer needed (no API keys) |
| `app/main.py` | Modify | Remove config import, update response handling |
| `pyproject.toml` | Modify | Swap Azure dep for faster-whisper, add pytest |
| `static/index.html` | Modify | 3-score grid, recognized-vs-expected display, remove phoneme/fluency UI |
| `Dockerfile` | Rewrite | ffmpeg, faster-whisper, model prefetch |
| `README.md` | Rewrite | Remove Azure, document Whisper setup |
| `tests/test_assessment.py` | Create | Unit tests for normalize, scoring, WAV conversion |

---

### Task 1: Update Dependencies

**Files:**
- Modify: `pyproject.toml`
- Delete: `app/config.py`

- [ ] **Step 1: Update pyproject.toml**

Replace Azure dependency with faster-whisper and add pytest as a dev dependency:

```toml
[project]
name = "phonem-panda"
version = "0.2.0"
description = "German pronunciation trainer"
requires-python = ">=3.12"
dependencies = [
    "fastapi",
    "uvicorn[standard]",
    "python-multipart",
    "faster-whisper",
]

[project.optional-dependencies]
dev = ["pytest"]

[tool.setuptools]
packages = ["app"]
```

- [ ] **Step 2: Delete app/config.py**

```bash
rm app/config.py
```

- [ ] **Step 3: Install updated dependencies**

```bash
uv pip install -e ".[dev]"
```

Expected: installs faster-whisper and pytest successfully.

- [ ] **Step 4: Commit**

```bash
git add pyproject.toml
git rm app/config.py
git commit -m "chore: swap azure-speech for faster-whisper, add pytest"
```

---

### Task 2: Rewrite assessment.py — Helpers

**Files:**
- Create: `tests/test_assessment.py`
- Modify: `app/assessment.py`

- [ ] **Step 1: Create test file with tests for `_normalize` and `_logprob_to_score`**

```python
"""Tests for app.assessment helpers and scoring logic."""

import pytest


class TestNormalize:
    def test_lowercase(self):
        from app.assessment import _normalize
        assert _normalize("Müde") == "müde"

    def test_strip_punctuation(self):
        from app.assessment import _normalize
        assert _normalize("Müde.") == "müde"
        assert _normalize('"Hallo"') == "hallo"

    def test_unicode_nfc(self):
        from app.assessment import _normalize
        # ü as u + combining diaeresis vs precomposed ü
        decomposed = "Mu\u0308de"
        assert _normalize(decomposed) == "müde"

    def test_whitespace_collapse(self):
        from app.assessment import _normalize
        assert _normalize("  Guten   Tag  ") == "guten tag"

    def test_empty_string(self):
        from app.assessment import _normalize
        assert _normalize("") == ""


class TestLogprobToScore:
    def test_perfect_confidence(self):
        from app.assessment import _logprob_to_score
        assert _logprob_to_score(0.0) == 100.0

    def test_low_confidence(self):
        from app.assessment import _logprob_to_score
        assert _logprob_to_score(-1.0) == 0.0

    def test_typical_value(self):
        from app.assessment import _logprob_to_score
        assert _logprob_to_score(-0.35) == 65.0

    def test_clamp_below_zero(self):
        from app.assessment import _logprob_to_score
        assert _logprob_to_score(-1.5) == 0.0

    def test_clamp_above_hundred(self):
        from app.assessment import _logprob_to_score
        # Shouldn't happen in practice but guard against it
        assert _logprob_to_score(0.1) == 100.0
```

- [ ] **Step 2: Run tests to verify they fail**

```bash
pytest tests/test_assessment.py -v
```

Expected: FAIL — `_normalize` and `_logprob_to_score` don't exist yet.

- [ ] **Step 3: Write the helpers in assessment.py**

Replace the entire contents of `app/assessment.py` with:

```python
"""Whisper-based pronunciation assessment for German."""

import io
import logging
import re
import subprocess
import threading
import unicodedata

from faster_whisper import WhisperModel

logger = logging.getLogger(__name__)

_model: WhisperModel | None = None
_model_lock = threading.Lock()


def _get_model() -> WhisperModel:
    """Return the shared WhisperModel, initializing on first call."""
    global _model
    if _model is not None:
        return _model
    with _model_lock:
        if _model is not None:
            return _model
        logger.info("Loading Whisper 'small' model (first request — may download ~460 MB)…")
        _model = WhisperModel("small", compute_type="int8")
        return _model


def _normalize(text: str) -> str:
    """Normalize text for comparison: NFC, lowercase, strip punctuation, collapse whitespace."""
    text = unicodedata.normalize("NFC", text)
    text = text.lower()
    text = re.sub(r"[^\w\s]", "", text)
    text = re.sub(r"\s+", " ", text).strip()
    return text


def _logprob_to_score(avg_logprob: float) -> float:
    """Map Whisper avg_logprob to a 0–100 score."""
    raw = (1.0 + avg_logprob) * 100
    return max(0.0, min(100.0, round(raw, 1)))


def _to_pcm_wav(audio_bytes: bytes) -> bytes:
    """Convert arbitrary audio bytes to 16kHz 16-bit mono PCM WAV.

    Uses ffmpeg for broad codec support (WebM, Opus, OGG, etc.).
    """
    result = subprocess.run(
        [
            "ffmpeg", "-i", "pipe:0",
            "-ar", "16000",
            "-ac", "1",
            "-sample_fmt", "s16",
            "-f", "wav",
            "pipe:1",
        ],
        input=audio_bytes,
        capture_output=True,
    )
    if result.returncode != 0:
        raise RuntimeError(f"ffmpeg failed: {result.stderr.decode(errors='replace')}")
    return result.stdout


def assess_pronunciation(audio_bytes: bytes, reference_text: str) -> dict:
    """Assess pronunciation by transcribing audio with Whisper and comparing to reference."""
    try:
        pcm_bytes = _to_pcm_wav(audio_bytes)
    except Exception as exc:
        logger.warning("Audio conversion failed: %s", exc)
        return {"success": False, "error": f"Audio conversion failed: {exc}"}

    model = _get_model()

    try:
        segments, info = model.transcribe(
            io.BytesIO(pcm_bytes),
            language="de",
            beam_size=5,
        )
        segment_list = list(segments)
    except Exception as exc:
        logger.warning("Whisper transcription failed: %s", exc)
        return {"success": False, "error": f"Transcription failed: {exc}"}

    if not segment_list:
        return {
            "success": True,
            "recognized_text": "",
            "accuracy_score": 0.0,
            "completeness_score": 0.0,
            "pronunciation_score": 0.0,
            "match": False,
        }

    recognized_text = " ".join(s.text.strip() for s in segment_list)
    avg_logprob = sum(s.avg_logprob for s in segment_list) / len(segment_list)

    norm_recognized = _normalize(recognized_text)
    norm_reference = _normalize(reference_text)
    match = norm_recognized == norm_reference

    accuracy = _logprob_to_score(avg_logprob)
    if not match:
        accuracy = min(accuracy, 10.0)

    completeness = 100.0 if match else 0.0
    pronunciation = round(0.7 * accuracy + 0.3 * completeness, 1)

    return {
        "success": True,
        "recognized_text": recognized_text,
        "accuracy_score": round(accuracy, 1),
        "completeness_score": completeness,
        "pronunciation_score": pronunciation,
        "match": match,
    }
```

- [ ] **Step 4: Run tests to verify they pass**

```bash
pytest tests/test_assessment.py -v
```

Expected: All 10 tests PASS.

- [ ] **Step 5: Commit**

```bash
git add app/assessment.py tests/test_assessment.py
git commit -m "feat: rewrite assessment with Whisper + add helper tests"
```

---

### Task 3: Tests for Scoring Logic

**Files:**
- Modify: `tests/test_assessment.py`

- [ ] **Step 1: Add scoring integration tests to `tests/test_assessment.py`**

Append to the test file:

```python
from unittest.mock import MagicMock, patch


class TestAssessPronunciationScoring:
    """Test scoring logic with mocked Whisper model."""

    def _make_segment(self, text: str, avg_logprob: float):
        seg = MagicMock()
        seg.text = text
        seg.avg_logprob = avg_logprob
        return seg

    @patch("app.assessment._get_model")
    def test_correct_word_high_confidence(self, mock_get_model):
        from app.assessment import assess_pronunciation

        segment = self._make_segment("Müde", -0.1)
        mock_model = MagicMock()
        mock_model.transcribe.return_value = ([segment], MagicMock())
        mock_get_model.return_value = mock_model

        result = assess_pronunciation(b"fake-pcm-wav-data", "Müde")

        assert result["success"] is True
        assert result["match"] is True
        assert result["accuracy_score"] == 90.0
        assert result["completeness_score"] == 100.0
        assert result["pronunciation_score"] == 93.0

    @patch("app.assessment._get_model")
    def test_wrong_word_caps_accuracy(self, mock_get_model):
        from app.assessment import assess_pronunciation

        segment = self._make_segment("Mutter", -0.1)
        mock_model = MagicMock()
        mock_model.transcribe.return_value = ([segment], MagicMock())
        mock_get_model.return_value = mock_model

        result = assess_pronunciation(b"fake-pcm-wav-data", "Müde")

        assert result["success"] is True
        assert result["match"] is False
        assert result["accuracy_score"] <= 10.0
        assert result["completeness_score"] == 0.0
        assert result["pronunciation_score"] <= 7.0

    @patch("app.assessment._get_model")
    def test_no_segments_all_zeros(self, mock_get_model):
        from app.assessment import assess_pronunciation

        mock_model = MagicMock()
        mock_model.transcribe.return_value = ([], MagicMock())
        mock_get_model.return_value = mock_model

        result = assess_pronunciation(b"fake-pcm-wav-data", "Müde")

        assert result["success"] is True
        assert result["match"] is False
        assert result["accuracy_score"] == 0.0
        assert result["completeness_score"] == 0.0
        assert result["pronunciation_score"] == 0.0
```

Note: These tests also patch `_to_pcm_wav` implicitly — since `_get_model` is mocked, `model.transcribe` receives the raw bytes. However, `_to_pcm_wav` will be called first and fail on `b"fake-pcm-wav-data"`. We need to also patch `_to_pcm_wav`:

Update the three test methods to also patch `_to_pcm_wav`:

```python
class TestAssessPronunciationScoring:
    """Test scoring logic with mocked Whisper model."""

    def _make_segment(self, text: str, avg_logprob: float):
        seg = MagicMock()
        seg.text = text
        seg.avg_logprob = avg_logprob
        return seg

    @patch("app.assessment._to_pcm_wav", return_value=b"RIFF fake wav data")
    @patch("app.assessment._get_model")
    def test_correct_word_high_confidence(self, mock_get_model, mock_wav):
        from app.assessment import assess_pronunciation

        segment = self._make_segment("Müde", -0.1)
        mock_model = MagicMock()
        mock_model.transcribe.return_value = ([segment], MagicMock())
        mock_get_model.return_value = mock_model

        result = assess_pronunciation(b"fake-audio", "Müde")

        assert result["success"] is True
        assert result["match"] is True
        assert result["accuracy_score"] == 90.0
        assert result["completeness_score"] == 100.0
        assert result["pronunciation_score"] == 93.0

    @patch("app.assessment._to_pcm_wav", return_value=b"RIFF fake wav data")
    @patch("app.assessment._get_model")
    def test_wrong_word_caps_accuracy(self, mock_get_model, mock_wav):
        from app.assessment import assess_pronunciation

        segment = self._make_segment("Mutter", -0.1)
        mock_model = MagicMock()
        mock_model.transcribe.return_value = ([segment], MagicMock())
        mock_get_model.return_value = mock_model

        result = assess_pronunciation(b"fake-audio", "Müde")

        assert result["success"] is True
        assert result["match"] is False
        assert result["accuracy_score"] <= 10.0
        assert result["completeness_score"] == 0.0
        assert result["pronunciation_score"] <= 7.0

    @patch("app.assessment._to_pcm_wav", return_value=b"RIFF fake wav data")
    @patch("app.assessment._get_model")
    def test_no_segments_all_zeros(self, mock_get_model, mock_wav):
        from app.assessment import assess_pronunciation

        mock_model = MagicMock()
        mock_model.transcribe.return_value = ([], MagicMock())
        mock_get_model.return_value = mock_model

        result = assess_pronunciation(b"fake-audio", "Müde")

        assert result["success"] is True
        assert result["match"] is False
        assert result["accuracy_score"] == 0.0
        assert result["completeness_score"] == 0.0
        assert result["pronunciation_score"] == 0.0
```

- [ ] **Step 2: Run tests to verify they pass**

```bash
pytest tests/test_assessment.py -v
```

Expected: All 13 tests PASS.

- [ ] **Step 3: Commit**

```bash
git add tests/test_assessment.py
git commit -m "test: add scoring integration tests with mocked Whisper"
```

---

### Task 4: Update main.py

**Files:**
- Modify: `app/main.py`

- [ ] **Step 1: Rewrite main.py to remove config import and simplify assess endpoint**

```python
"""German pronunciation trainer – FastAPI backend."""

from pathlib import Path

from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from app.assessment import assess_pronunciation
from app.words import WORD_LIST, get_categories

app = FastAPI(title="German Pronunciation Trainer", version="0.2.0")

STATIC_DIR = Path(__file__).parent / "static"
app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")


@app.get("/", include_in_schema=False)
async def index():
    return FileResponse(STATIC_DIR / "index.html")


@app.get("/api/words")
async def list_words(category: str | None = None):
    """Return the full word list, optionally filtered by category."""
    words = WORD_LIST
    if category:
        words = [w for w in words if w["category"] == category]
    return {"words": words, "total": len(words)}


@app.get("/api/categories")
async def list_categories():
    """Return all available word categories."""
    return {"categories": get_categories()}


@app.post("/api/assess")
async def assess(
    audio: UploadFile = File(...),
    word: str = Form(...),
):
    """Assess pronunciation of an uploaded audio file against the reference word."""
    if not audio.content_type or not audio.content_type.startswith(("audio/", "video/")):
        raise HTTPException(status_code=415, detail="Audio file required")

    audio_bytes = await audio.read()
    if len(audio_bytes) < 1000:
        raise HTTPException(status_code=400, detail="Audio too short – did the recording work?")

    result = assess_pronunciation(audio_bytes, word)
    if not result["success"]:
        raise HTTPException(status_code=422, detail=result.get("error", "Assessment failed"))

    return JSONResponse(content=result)
```

(Only change from the original: version bumped to 0.2.0, config import already wasn't used in main.py directly — it was only imported in assessment.py which is already rewritten.)

- [ ] **Step 2: Verify the app imports cleanly**

```bash
python -c "from app.main import app; print('OK')"
```

Expected: `OK` (or Whisper model loading message on first import — that's fine, the model loads lazily on first request, not on import).

- [ ] **Step 3: Commit**

```bash
git add app/main.py
git commit -m "chore: bump version to 0.2.0, remove Azure references from main"
```

---

### Task 5: Update Frontend

**Files:**
- Modify: `static/index.html`

- [ ] **Step 1: Update the score grid from 4 boxes to 3**

In `static/index.html`, replace the `overall-scores` div (lines 248–265) with:

```html
      <div class="overall-scores">
        <div class="score-box">
          <div class="val" id="s-pron">–</div>
          <div class="lbl">Gesamtbewertung</div>
        </div>
        <div class="score-box">
          <div class="val" id="s-acc">–</div>
          <div class="lbl">Genauigkeit</div>
        </div>
        <div class="score-box">
          <div class="val" id="s-comp">–</div>
          <div class="lbl">Vollständigkeit</div>
        </div>
      </div>
```

- [ ] **Step 2: Update the CSS grid to 3 columns**

Replace the `.overall-scores` CSS rule:

```css
    .overall-scores {
      display: grid; grid-template-columns: repeat(3,1fr);
      gap: 0.75rem; margin-bottom: 1.2rem;
    }
```

- [ ] **Step 3: Replace phoneme breakdown with recognized-vs-expected display**

Replace the phoneme section HTML (lines 268–270):

```html
      <div class="recognized-section" id="recognized-section">
        <div class="match-display" id="match-display"></div>
      </div>
```

Add CSS for the match display (inside the `<style>` block):

```css
    .match-display {
      background: var(--surface2); border-radius: 10px;
      padding: 1rem; text-align: center; margin-bottom: 0.5rem;
    }
    .match-display .recognized-word {
      font-size: 1.8rem; font-weight: 700; margin-bottom: 0.3rem;
    }
    .match-display .match-label {
      font-size: 0.85rem;
    }
    .match-display.is-match { border: 1.5px solid var(--green); }
    .match-display.is-match .recognized-word { color: var(--green); }
    .match-display.is-match .match-label { color: var(--green); }
    .match-display.is-mismatch { border: 1.5px solid var(--red); }
    .match-display.is-mismatch .recognized-word { color: var(--red); }
    .match-display.is-mismatch .match-label { color: var(--red); }
```

- [ ] **Step 4: Rewrite the `showScores` JS function**

Replace the entire `showScores` function and remove the `setScore` helper's fluency call:

```javascript
function showScores(data) {
  setScore('s-pron', data.pronunciation_score);
  setScore('s-acc',  data.accuracy_score);
  setScore('s-comp', data.completeness_score);

  const matchDisplay = document.getElementById('match-display');
  if (data.match) {
    matchDisplay.className = 'match-display is-match';
    matchDisplay.innerHTML =
      `<div class="recognized-word">"${data.recognized_text}"</div>` +
      `<div class="match-label">✓ Richtig erkannt</div>`;
  } else {
    matchDisplay.className = 'match-display is-mismatch';
    matchDisplay.innerHTML =
      `<div class="recognized-word">"${data.recognized_text || '—'}"</div>` +
      `<div class="match-label">✗ Erwartet: "${words[currentIdx].word}"</div>`;
  }

  drawScoreWaveform(data.pronunciation_score);
  scorePanel.style.display = 'block';
}
```

- [ ] **Step 5: Clean up `hideScores` function**

Replace:

```javascript
function hideScores() {
  scorePanel.style.display = 'none';
  document.getElementById('recognized').innerHTML = '';
}
```

With:

```javascript
function hideScores() {
  scorePanel.style.display = 'none';
  document.getElementById('match-display').innerHTML = '';
  document.getElementById('match-display').className = 'match-display';
}
```

- [ ] **Step 6: Remove the old recognized-text div**

Remove this line from the HTML (line 272):

```html
      <div class="recognized" id="recognized"></div>
```

And remove all related CSS (`.recognized` and `.recognized span` rules) and the old phoneme-related CSS (`.phoneme-section`, `.word-row`, `.word-row-header`, `.word-name`, `.word-score`, `.phonemes`, `.ph`, `.error-badge`).

- [ ] **Step 7: Test manually in browser**

```bash
uvicorn app.main:app --host 127.0.0.1 --port 8000
```

Open http://127.0.0.1:8000. Verify:
- 3 score boxes display (not 4)
- No phoneme breakdown section visible
- Record a word → scores appear with recognized-vs-expected display
- Match shows green, mismatch shows red

- [ ] **Step 8: Commit**

```bash
git add static/index.html
git commit -m "feat: update frontend for Whisper — 3-score grid, match display"
```

---

### Task 6: Update Dockerfile

**Files:**
- Modify: `Dockerfile`

- [ ] **Step 1: Rewrite Dockerfile**

```dockerfile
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
```

- [ ] **Step 2: Commit**

```bash
git add Dockerfile
git commit -m "chore: update Dockerfile for Whisper + ffmpeg"
```

---

### Task 7: Update README

**Files:**
- Modify: `README.md`

- [ ] **Step 1: Rewrite README.md**

```markdown
# PhonemPanda

A web-based German pronunciation trainer designed for Chinese-L1 learners. Record yourself saying a German word, and get instant feedback powered by Whisper speech recognition running locally on your machine.

Words are grouped by phonetic challenge areas that are typically difficult for Chinese speakers: umlauts, the uvular R, CH sounds, consonant clusters, vowel length contrasts, diphthongs, and W/V distinctions.

## System Requirements

- Python 3.12+
- [ffmpeg](https://ffmpeg.org/) (converts browser WebM/Opus audio to PCM WAV)
- A modern browser with microphone access
- ~460 MB disk space for the Whisper model (downloaded automatically on first use)

## Installation

```bash
# Install ffmpeg (macOS)
brew install ffmpeg

# Create a virtual environment and install dependencies
uv venv
uv pip install -e .
```

### Prefetch the Whisper Model

The model downloads automatically on the first assessment request. To download it ahead of time (e.g. before going offline):

```bash
python -c "from faster_whisper import WhisperModel; WhisperModel('small', compute_type='int8')"
```

## Running

```bash
uvicorn app.main:app --host 127.0.0.1 --port 8000
```

Then open http://127.0.0.1:8000 in your browser.

### Docker

```bash
docker build -t phonem-panda .
docker run -p 8000:8000 phonem-panda
```

The Docker image includes the Whisper model — no additional downloads needed at runtime.

## Updating the Word List

Words live in `app/words.py` in the `WORD_LIST` list. Each entry is a dictionary with three fields:

```python
{"word": "Müde", "hint": "Lippen runden wie bei 'u', aber 'i' sagen", "category": "Umlaute"}
```

| Field      | Description                                                    |
|------------|----------------------------------------------------------------|
| `word`     | The German word to practise                                    |
| `hint`     | A short pronunciation tip shown to the learner (in German)     |
| `category` | Groups the word in the UI; pick an existing category or add a new one |

To add words, append entries to `WORD_LIST`. New categories appear in the UI automatically. Restart the server after editing.

## Project Structure

```
app/
  main.py          FastAPI application and API routes
  assessment.py    Audio conversion (ffmpeg) + Whisper pronunciation assessment
  words.py         Word list and category helpers
static/
  index.html       Single-page frontend
tests/
  test_assessment.py  Unit tests for assessment logic
Dockerfile         Container build (includes Whisper model)
pyproject.toml     Python dependencies
```
```

- [ ] **Step 2: Commit**

```bash
git add README.md
git commit -m "docs: update README for Whisper migration"
```

---

### Task 8: Run Full Test Suite and Manual Verification

- [ ] **Step 1: Run all tests**

```bash
pytest tests/ -v
```

Expected: All 13 tests PASS.

- [ ] **Step 2: Start the server and test end-to-end**

```bash
uvicorn app.main:app --host 127.0.0.1 --port 8000
```

Open http://127.0.0.1:8000. Verify:
- Page loads with category bar and word display
- 3 score boxes visible (Gesamtbewertung, Genauigkeit, Vollständigkeit)
- Record a word → first request may be slow (model download/load)
- Correct pronunciation → green match display, high scores
- Wrong word → red mismatch display, low scores (accuracy ≤ 10)
- Silence / very short recording → error message about audio too short

- [ ] **Step 3: Final commit if any fixes needed**

```bash
git add -A
git commit -m "fix: post-migration adjustments"
```

(Skip this step if no fixes are needed.)
