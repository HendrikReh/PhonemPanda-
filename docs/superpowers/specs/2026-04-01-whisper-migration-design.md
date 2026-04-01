# Whisper Migration Design

Replace Azure Speech Services with local Whisper (via `faster-whisper`) for free, API-key-free pronunciation assessment. The model requires a one-time download (~460 MB) on first use; after that the app works fully offline.

## Model Provisioning

- Use `faster-whisper` with the `small` model
- Model is **lazily loaded on first request** behind a `threading.Lock`. A module-level `_model: WhisperModel | None = None` and `_model_lock = threading.Lock()` guard initialization. `_get_model()` acquires the lock, checks `_model`, and initializes only once. Concurrent first requests block on the lock rather than double-initializing.
- On first call, `faster-whisper` downloads and caches the model in its default cache dir (`~/.cache/huggingface/`). Subsequent starts use the cache — no network needed.
- A CLI prefetch command is documented in the README: `python -c "from faster_whisper import WhisperModel; WhisperModel('small')"` so users can download the model before going offline.
- Language forced to `de` (German)
- Audio conversion stays as-is: ffmpeg converts browser WebM/Opus → 16kHz mono PCM WAV

## Scoring

Whisper provides word-level transcription with log-probability confidence. No phoneme data.

### Text Normalization

Before any comparison, both the reference word and the recognized text are normalized via `_normalize(text)`:
1. Unicode NFC normalization
2. Lowercased
3. All characters except letters, digits, and spaces removed (via `re.sub(r"[^\w\s]", "", ...)`)
4. Whitespace collapsed and trimmed

This prevents false mismatches from Whisper adding punctuation, varying case, or minor orthographic differences.

### Word Match

The normalized recognized text is compared to the normalized reference word. A match is defined as: the normalized reference equals the normalized recognized text (exact equality after normalization).

### Log-Probability to Score Mapping

Whisper's `avg_logprob` is a negative float. Typical values range from about -1.0 (low confidence) to 0.0 (perfect confidence). The mapping formula:

```
raw = (1.0 + avg_logprob) * 100
accuracy = clamp(raw, 0, 100)
```

Examples:
- `avg_logprob = -0.10` → `raw = 90` → accuracy 90
- `avg_logprob = -0.35` → `raw = 65` → accuracy 65
- `avg_logprob = -0.80` → `raw = 20` → accuracy 20
- `avg_logprob = -1.20` → `raw = -20` → accuracy 0 (clamped)
- `avg_logprob =  0.00` → `raw = 100` → accuracy 100 (clamped)

### Score Calculation

- **Completeness score**: 100 if word match is true, 0 otherwise.
- **Accuracy score**: Mapped from `avg_logprob` as above. **If word match is false, accuracy is clamped to a maximum of 10** — saying the wrong word confidently must not produce a passable score.
- **Pronunciation score**: `(0.7 * accuracy) + (0.3 * completeness)`. With a mismatch this yields at most 7, which is an unambiguous failure.
- **Fluency score**: Removed. Not meaningful for single-word assessment.

If Whisper returns no segments (silence / unrecognizable audio), all scores are 0.

## API Response Format

```json
{
  "success": true,
  "recognized_text": "Müde",
  "accuracy_score": 90.0,
  "completeness_score": 100,
  "pronunciation_score": 93.0,
  "match": true
}
```

When the word doesn't match:

```json
{
  "success": true,
  "recognized_text": "Mutter",
  "accuracy_score": 8.5,
  "completeness_score": 0,
  "pronunciation_score": 6.0,
  "match": false
}
```

Changes from the Azure response:
- `fluency_score`: removed
- `words` array: removed (was Azure-specific with phoneme/miscue data that Whisper cannot provide)
- `match` field: added (boolean, whether recognized text matches the reference after normalization)

The frontend is fully migrated to this schema. No graceful-degradation or backwards-compatibility logic — the old fields are gone and the UI no longer references them.

## Files Changed

### `app/assessment.py`
- Remove Azure SDK usage and all Azure imports
- Add `threading.Lock`-guarded lazy model loading via `_get_model()`
- New `_normalize(text)` helper for text normalization
- New `_logprob_to_score(avg_logprob)` implementing the mapping formula
- New `assess_pronunciation()` using Whisper transcription + scoring rules above
- `_to_pcm_wav()` unchanged (still uses ffmpeg)

### `app/config.py`
- Delete entirely. No API keys needed.

### `pyproject.toml`
- Remove `azure-cognitiveservices-speech`
- Add `faster-whisper`

### `static/index.html`
- Remove fluency score box — 3 score boxes in a `repeat(3,1fr)` grid: Gesamtbewertung, Genauigkeit, Vollständigkeit
- Remove phoneme breakdown section entirely
- Replace with a recognized-vs-expected display: show the recognized text and whether it matched, color-coded (green for match, red for mismatch)
- Remove all references to `fluency_score`, `words`, and `phonemes` from the JS

### `Dockerfile`
- Remove `azure-cognitiveservices-speech` system packages (`libssl3` no longer needed for Azure SDK)
- Add `ffmpeg` to the apt-get install list
- Add a model prefetch step: `RUN python -c "from faster_whisper import WhisperModel; WhisperModel('small')"` so the image is self-contained

### `README.md`
- Remove Azure configuration section and env vars
- Add model prefetch command for local development
- Note first-request download behavior
- Update system requirements (remove Azure key, keep ffmpeg)

### `tests/test_assessment.py` (new)
- Test `_normalize()`: punctuation stripping, case folding, unicode NFC, whitespace collapse
- Test `_logprob_to_score()`: boundary values (-1.0 → 0, 0.0 → 100, -0.35 → 65), clamping at both ends
- Test scoring logic: correct word match → high scores, wrong word → accuracy capped at 10, no segments → all zeros
- Test `_to_pcm_wav()`: verify ffmpeg produces valid WAV header from a minimal audio fixture
- Mock `faster-whisper` model to avoid downloading in CI

## Deployment Sequence

Single-server app — all changes ship together in one step:

1. Update backend (`assessment.py`, delete `config.py`, update `pyproject.toml`)
2. Update frontend (`index.html`) to match new response shape
3. Update `Dockerfile`
4. Update `README.md`
5. Add tests

No backwards-compatibility shim needed — the old Azure path is fully removed in one step.
