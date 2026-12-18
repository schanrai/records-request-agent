"""Settings fail loudly on a bad log level and treat a blank key as unset."""

from __future__ import annotations

import pytest

from records_agent.config import SettingsError, load_settings


def test_blank_openrouter_key_is_unset(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("LOG_LEVEL", "INFO")
    monkeypatch.setenv("OPENROUTER_API_KEY", "  ")

    settings = load_settings()

    assert settings.log_level.value == "INFO"
    assert settings.openrouter_api_key is None


def test_invalid_log_level_fails(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("LOG_LEVEL", "loud")

    with pytest.raises(SettingsError, match="LOG_LEVEL"):
        load_settings()
