"""Golden-set YAML shape and citation-scope invariants (milestone 2 preview)."""

from __future__ import annotations

from pathlib import Path

import yaml

from records_agent.exceptions import RuleTableError

_REPO = Path(__file__).parents[2]
_PATH = _REPO / "evals" / "golden_set.yaml"


def _cases() -> list[dict[str, object]]:
    try:
        raw = yaml.safe_load(_PATH.read_text(encoding="utf-8"))
    except yaml.YAMLError as exc:
        raise RuleTableError(f"{_PATH} is not valid YAML: {exc}") from exc
    if not isinstance(raw, list):
        raise RuleTableError(f"{_PATH} must be a YAML list of cases")
    return raw


def _case_id(case: dict[str, object], index: int) -> str:
    if "id" not in case:
        raise AssertionError(f"case at index {index} missing id")
    raw_id = case["id"]
    if isinstance(raw_id, int):
        return str(raw_id)
    if isinstance(raw_id, str) and raw_id.strip():
        return raw_id.strip()
    raise AssertionError(
        f"case at index {index} id must be a non-empty string or integer, "
        f"got {raw_id!r}"
    )


def test_every_case_declares_citation_scope_fields() -> None:
    for index, case in enumerate(_cases()):
        assert isinstance(case, dict), f"case {index} must be a mapping"
        case_id = _case_id(case, index)
        for field in (
            "expected_cited_rows",
            "related_rows_reviewed",
            "related_rows_reviewed_only",
        ):
            assert field in case, f"{case_id} missing {field}"
            value = case[field]
            assert isinstance(value, list), f"{case_id} {field} must be a list"
            for item in value:
                assert isinstance(item, str) and item.strip(), (
                    f"{case_id} {field} ids must be non-empty strings"
                )


def _row_ids(case: dict[str, object], field: str) -> set[str]:
    raw = case[field]
    assert isinstance(raw, list)
    return {str(item) for item in raw}


def test_reviewed_only_must_not_overlap_cited_rows() -> None:
    for index, case in enumerate(_cases()):
        assert isinstance(case, dict), f"case {index} must be a mapping"
        case_id = _case_id(case, index)
        cited = _row_ids(case, "expected_cited_rows")
        reviewed_only = _row_ids(case, "related_rows_reviewed_only")
        overlap = cited & reviewed_only
        assert not overlap, (
            f"{case_id} lists {sorted(overlap)} in both expected_cited_rows "
            "and related_rows_reviewed_only"
        )


def test_reviewed_only_is_subset_of_related_rows_reviewed() -> None:
    for index, case in enumerate(_cases()):
        assert isinstance(case, dict), f"case {index} must be a mapping"
        case_id = _case_id(case, index)
        reviewed = _row_ids(case, "related_rows_reviewed")
        reviewed_only = _row_ids(case, "related_rows_reviewed_only")
        extra = reviewed_only - reviewed
        assert not extra, (
            f"{case_id} related_rows_reviewed_only {sorted(extra)} not in "
            "related_rows_reviewed"
        )