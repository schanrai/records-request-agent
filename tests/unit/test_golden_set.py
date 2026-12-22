"""Golden-set YAML shape and citation-scope invariants (milestone 2 preview)."""

from __future__ import annotations

from pathlib import Path

import pytest
import yaml

from records_agent.exceptions import RuleTableError
from records_agent.rules.load import load_rule_tables
from records_agent.rules.models import RuleRow
from records_agent.rules.wording import rows_to_review

_REPO = Path(__file__).parents[2]
_PATH = _REPO / "evals" / "golden_set.yaml"
_RULES = _REPO / "rules"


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


def test_every_case_declares_behavior_contract_fields() -> None:
    for index, case in enumerate(_cases()):
        assert isinstance(case, dict), f"case {index} must be a mapping"
        case_id = _case_id(case, index)
        criteria = case.get("next_step_acceptance_criteria")
        assert isinstance(criteria, str) and criteria.strip(), (
            f"{case_id} missing non-empty next_step_acceptance_criteria"
        )


def test_every_case_declares_citation_scope_fields() -> None:
    for index, case in enumerate(_cases()):
        assert isinstance(case, dict), f"case {index} must be a mapping"
        case_id = _case_id(case, index)
        for field in ("expected_cited_rows", "rows_consulted"):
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


def test_rows_consulted_must_not_overlap_cited_rows() -> None:
    for index, case in enumerate(_cases()):
        assert isinstance(case, dict), f"case {index} must be a mapping"
        case_id = _case_id(case, index)
        cited = _row_ids(case, "expected_cited_rows")
        consulted = _row_ids(case, "rows_consulted")
        overlap = cited & consulted
        assert not overlap, (
            f"{case_id} lists {sorted(overlap)} in both expected_cited_rows "
            "and rows_consulted"
        )


def _rule_rows() -> tuple[RuleRow, ...]:
    rows, _grounds = load_rule_tables(
        _RULES / "hipaa_access.yaml",
        _RULES / "denial_grounds.yaml",
        crossref_rows_path=_RULES / "hipaa_rule_crossrefs.yaml",
    )
    return rows


def _ordered_ids(case: dict[str, object], field: str) -> list[str]:
    raw = case[field]
    assert isinstance(raw, list)
    return [str(item) for item in raw]


def _rows_to_log(case: dict[str, object], rows: tuple[RuleRow, ...]) -> tuple[str, ...]:
    """Rows the trace must cover with a reason: every row reached, minus cited."""

    cited = _ordered_ids(case, "expected_cited_rows")
    consulted = _ordered_ids(case, "rows_consulted")
    reached = rows_to_review(cited + consulted, rows)
    return tuple(row_id for row_id in reached if row_id not in cited)


def test_every_listed_row_exists_in_the_rule_tables() -> None:
    known = {row.id for row in _rule_rows()}
    for index, case in enumerate(_cases()):
        assert isinstance(case, dict), f"case {index} must be a mapping"
        case_id = _case_id(case, index)
        for field in ("expected_cited_rows", "rows_consulted"):
            unknown = _row_ids(case, field) - known
            assert not unknown, f"{case_id} {field} has unknown rows {sorted(unknown)}"


@pytest.mark.parametrize(
    ("case_id", "expected"),
    [
        ("12", ("ACC-REVIEW-RIGHT", "ACC-REVIEW-PROCESS")),
        ("12-review-draft", ("ACC-REVIEW-PROCESS",)),
        ("25", ()),
    ],
)
def test_rows_to_log_come_from_the_rule_table(
    case_id: str, expected: tuple[str, ...]
) -> None:
    by_id = {_case_id(c, i): c for i, c in enumerate(_cases()) if isinstance(c, dict)}

    assert _rows_to_log(by_id[case_id], _rule_rows()) == expected


def test_follow_on_cases_reference_existing_ids() -> None:
    cases = _cases()
    known = {_case_id(c, i) for i, c in enumerate(cases) if isinstance(c, dict)}
    for index, case in enumerate(cases):
        if not isinstance(case, dict):
            continue
        case_id = _case_id(case, index)
        if "follow_on_cases" not in case:
            continue
        raw = case["follow_on_cases"]
        assert isinstance(raw, list), f"{case_id} follow_on_cases must be a list"
        for item in raw:
            assert isinstance(item, str) and item.strip(), (
                f"{case_id} follow_on_cases ids must be non-empty strings"
            )
            target = item.strip()
            assert target in known, (
                f"{case_id} follow_on_cases {target!r} not in golden set"
            )