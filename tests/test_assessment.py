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
