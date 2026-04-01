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
        assert _logprob_to_score(0.1) == 100.0


from unittest.mock import MagicMock, patch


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
