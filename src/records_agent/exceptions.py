"""Errors this project raises on purpose."""

from __future__ import annotations


class RecordsAgentError(Exception):
    """Base for failures the caller can handle or report."""


class RuleTableError(RecordsAgentError):
    """Raised when a rule-table file cannot be read or does not match the schema."""
