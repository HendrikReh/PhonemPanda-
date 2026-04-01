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
