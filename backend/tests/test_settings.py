"""Settings fail at startup, with a message that says what to fix."""

import logging

import pytest

from app import settings


@pytest.mark.parametrize(
    ("value", "expected"),
    [("", logging.INFO), ("debug", logging.DEBUG), ("ERROR", logging.ERROR)],
)
def test_log_level_known_name_is_used(
    monkeypatch: pytest.MonkeyPatch, value: str, expected: int
) -> None:
    monkeypatch.setenv("LOG_LEVEL", value)

    assert settings._log_level("LOG_LEVEL") == expected


def test_log_level_misspelled_is_refused(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("LOG_LEVEL", "INFOO")

    with pytest.raises(RuntimeError, match="use DEBUG, INFO, WARNING or ERROR"):
        settings._log_level("LOG_LEVEL")
