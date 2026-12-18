"""Runtime settings loaded from the process environment.

No paths, API keys, or model names are hard-coded. `OPENROUTER_API_KEY` is
accepted and ignored until model comparison starts. Real records never go
through OpenRouter.
"""

from __future__ import annotations

import os
from enum import StrEnum

from dotenv import load_dotenv
from pydantic import BaseModel, ConfigDict, Field, ValidationError

from records_agent.exceptions import RecordsAgentError


class SettingsError(RecordsAgentError):
    """Raised when environment settings cannot be loaded."""


class LogLevel(StrEnum):
    """Allowed values for the LOG_LEVEL environment variable."""

    DEBUG = "DEBUG"
    INFO = "INFO"
    WARNING = "WARNING"
    ERROR = "ERROR"
    CRITICAL = "CRITICAL"


class Settings(BaseModel):
    """Settings the process needs in order to start."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    log_level: LogLevel
    openrouter_api_key: str | None = Field(repr=False)


def _blank_to_none(raw: str | None) -> str | None:
    if raw is None:
        return None
    stripped = raw.strip()
    return stripped or None


def load_settings() -> Settings:
    """Load settings from the environment.

    `load_dotenv` does not override variables that are already set, and it
    searches upward from the current working directory. An invalid value
    fails loudly. A blank OpenRouter key is treated as unset.
    """

    load_dotenv()
    try:
        return Settings.model_validate(
            {
                "log_level": os.environ.get("LOG_LEVEL", LogLevel.INFO.value)
                .strip()
                .upper(),
                "openrouter_api_key": _blank_to_none(
                    os.environ.get("OPENROUTER_API_KEY")
                ),
            }
        )
    except ValidationError as exc:
        allowed = ", ".join(level.value for level in LogLevel)
        problems = "; ".join(
            f"{'.'.join(str(part) for part in error['loc'])}: {error['msg']}"
            for error in exc.errors()
        )
        raise SettingsError(
            f"Invalid environment settings ({problems}). "
            f"LOG_LEVEL must be one of: {allowed}."
        ) from exc
