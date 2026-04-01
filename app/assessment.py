"""Azure Speech pronunciation assessment for German."""

import io
import json
import logging
import subprocess

import azure.cognitiveservices.speech as speechsdk

from app.config import settings

logger = logging.getLogger(__name__)


def _to_pcm_wav(audio_bytes: bytes) -> bytes:
    """Convert arbitrary audio bytes to 16kHz 16-bit mono PCM WAV.

    Azure Speech SDK requires PCM; browser sends WebM/Opus.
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
    """Run Azure pronunciation assessment and return structured scores.

    Returns phoneme-level detail, word scores, and overall metrics.
    """
    try:
        pcm_bytes = _to_pcm_wav(audio_bytes)
    except Exception as exc:
        logger.warning("Audio conversion failed: %s", exc)
        return {"success": False, "error": f"Audio conversion failed: {exc}"}

    speech_config = speechsdk.SpeechConfig(
        subscription=settings.azure_speech_key,
        region=settings.azure_speech_region,
    )
    speech_config.speech_recognition_language = "de-DE"

    pronunciation_config = speechsdk.PronunciationAssessmentConfig(
        reference_text=reference_text,
        grading_system=speechsdk.PronunciationAssessmentGradingSystem.HundredMark,
        granularity=speechsdk.PronunciationAssessmentGranularity.Phoneme,
        enable_miscue=True,
    )

    stream = speechsdk.audio.PushAudioInputStream()
    stream.write(pcm_bytes)
    stream.close()

    audio_config = speechsdk.audio.AudioConfig(stream=stream)
    recognizer = speechsdk.SpeechRecognizer(
        speech_config=speech_config, audio_config=audio_config
    )
    pronunciation_config.apply_to(recognizer)

    result = recognizer.recognize_once_async().get()

    if result.reason != speechsdk.ResultReason.RecognizedSpeech:
        reason = str(result.reason)
        logger.warning("Recognition failed: %s", reason)
        return {"success": False, "error": f"Recognition failed: {reason}"}

    pa = speechsdk.PronunciationAssessmentResult(result)
    raw = json.loads(
        result.properties.get(speechsdk.PropertyId.SpeechServiceResponse_JsonResult, "{}")
    )
    words = raw.get("NBest", [{}])[0].get("Words", [])

    return {
        "success": True,
        "recognized_text": result.text,
        "accuracy_score": round(pa.accuracy_score, 1),
        "fluency_score": round(pa.fluency_score, 1),
        "completeness_score": round(pa.completeness_score, 1),
        "pronunciation_score": round(pa.pronunciation_score, 1),
        "words": [
            {
                "word": w.get("Word", ""),
                "accuracy_score": round(
                    w.get("PronunciationAssessment", {}).get("AccuracyScore", 0), 1
                ),
                "error_type": w.get("PronunciationAssessment", {}).get("ErrorType", "None"),
                "phonemes": [
                    {
                        "phoneme": p.get("Phoneme", ""),
                        "accuracy_score": round(
                            p.get("PronunciationAssessment", {}).get("AccuracyScore", 0), 1
                        ),
                    }
                    for p in w.get("Phonemes", [])
                ],
            }
            for w in words
        ],
    }
