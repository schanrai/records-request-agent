"""configure_logging writes one JSON line to stderr and does not duplicate it."""

from __future__ import annotations

import json
from typing import Any

import pytest

from records_agent.log import configure_logging


def _lines(capsys: pytest.CaptureFixture[str]) -> list[dict[str, Any]]:
    captured = capsys.readouterr().err.strip()
    if not captured:
        return []
    return [json.loads(line) for line in captured.splitlines()]


def test_configure_logging_writes_one_json_line(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setenv("LOG_LEVEL", "INFO")
    logger = configure_logging()

    logger.info("ready")

    [payload] = _lines(capsys)
    assert payload["message"] == "ready"
    assert payload["level"] == "INFO"
    assert payload["logger"] == "records_agent"
    assert "timestamp" in payload


def test_configure_logging_replaces_its_handler(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setenv("LOG_LEVEL", "INFO")
    logger = configure_logging()
    configure_logging()

    logger.info("once")

    assert len(_lines(capsys)) == 1
