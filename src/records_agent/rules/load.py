"""Read a rule-table YAML file into validated rows.

Each file is a YAML list. An empty list, or a file with only comments, is a
table that has not been filled in yet.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import yaml
from pydantic import BaseModel, ValidationError

from records_agent.exceptions import RuleTableError
from records_agent.rules.models import DenialGround, RuleRow
from records_agent.rules.wording import check_ground_ids, check_related_row_ids


def load_rule_rows(path: Path) -> tuple[RuleRow, ...]:
    """Load every rule row in `path`. Raises RuleTableError if unusable."""

    return _load(path, RuleRow)


def load_denial_grounds(path: Path) -> tuple[DenialGround, ...]:
    """Load every denial ground in `path`. Raises RuleTableError if unusable."""

    return _load(path, DenialGround)


def load_rule_tables(
    rows_path: Path,
    grounds_path: Path,
    *,
    crossref_rows_path: Path | None = None,
) -> tuple[tuple[RuleRow, ...], tuple[DenialGround, ...]]:
    """Load access rows, optional cross-reference rows, and denial grounds.

    ``hipaa_access.yaml`` is the main 164.524 table. Clauses elsewhere in the
    CFR that 164.524 quotes cross-reference live in a second file (for example
    ``hipaa_rule_crossrefs.yaml``); pass that path as ``crossref_rows_path`` so
    ``related_rows`` validation sees every id.
    """

    rows = load_rule_rows(rows_path)
    if crossref_rows_path is not None:
        rows = rows + load_rule_rows(crossref_rows_path)
    grounds = load_denial_grounds(grounds_path)
    check_ground_ids(rows, grounds)
    check_related_row_ids(rows)
    return rows, grounds


def _load[RowT: BaseModel](path: Path, model: type[RowT]) -> tuple[RowT, ...]:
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
        raise RuleTableError(f"{path} must be a YAML list of rows")

    rows: list[RowT] = []
    for index, item in enumerate(raw):
        if not isinstance(item, dict):
            raise RuleTableError(f"{path} row {index} must be a mapping")
        try:
            rows.append(model.model_validate(item))
        except ValidationError as exc:
            raise RuleTableError(f"{path} row {index} is invalid: {exc}") from exc
    return tuple(rows)
