"""Read a rule-table YAML file into validated rows.

The file is a YAML list. An empty list, or a file with only comments, is a
table that has not been filled in yet.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import yaml
from pydantic import ValidationError

from records_agent.exceptions import RuleTableError
from records_agent.rules.models import RuleRow


def load_rule_rows(path: Path) -> tuple[RuleRow, ...]:
    """Load every row in `path`. Raises RuleTableError if the file is unusable."""

    try:
        text = path.read_text(encoding="utf-8")
    except OSError as exc:
        raise RuleTableError(f"Cannot read rule table {path}: {exc}") from exc

    try:
        raw: Any = yaml.safe_load(text)
    except yaml.YAMLError as exc:
        raise RuleTableError(f"{path} is not valid YAML: {exc}") from exc

    if raw is None:
        raw = []
    if not isinstance(raw, list):
        raise RuleTableError(f"{path} must be a YAML list of rule rows")

    rows: list[RuleRow] = []
    for index, item in enumerate(raw):
        if not isinstance(item, dict):
            raise RuleTableError(f"{path} row {index} must be a mapping")
        try:
            rows.append(RuleRow.model_validate(item))
        except ValidationError as exc:
            raise RuleTableError(f"{path} row {index} is invalid: {exc}") from exc
    return tuple(rows)
