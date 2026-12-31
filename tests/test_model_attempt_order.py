"""Primary channel retries before any paid fallback channel is tried."""

from src.analyzer import build_model_attempts


def test_primary_retried_once_before_single_fallback():
    assert build_model_attempts("primary/model", ["fallback/model"]) == [
        "primary/model",
        "primary/model",
        "fallback/model",
    ]


def test_fallback_capped_at_one_model():
    assert build_model_attempts(
        "primary/model", ["fallback/a", "fallback/b"]
    ) == ["primary/model", "primary/model", "fallback/a"]


def test_no_fallback_keeps_single_attempt():
    assert build_model_attempts("primary/model", []) == ["primary/model"]
    assert build_model_attempts("primary/model", None) == ["primary/model"]


def test_duplicate_fallback_of_primary_ignored():
    assert build_model_attempts("primary/model", ["primary/model"]) == [
        "primary/model"
    ]


def test_missing_primary():
    assert build_model_attempts("", ["fallback/model"]) == []
    assert build_model_attempts(None, None) == []
