"""Rule rows accept an official source and reject anything else.

The dates and requirement text below are fixtures for the schema. They are
not a checked statement of the regulation.
"""

from __future__ import annotations

from datetime import date
from pathlib import Path

import pytest
from pydantic import ValidationError

from records_agent.exceptions import RuleTableError
from records_agent.rules.load import load_rule_rows
from records_agent.rules.models import RuleRow, RuleType

_ECFR = (
    "https://www.ecfr.gov/current/title-45/subtitle-A/subchapter-C/"
    "part-164/subpart-E/section-164.524"
)
_ROW = {
    "id": "ACC-FORMAT",
    "type": RuleType.REGULATION.value,
    "requirement": "Fixture requirement text.",
    "source_citation": "164.524(c)(2)(i)",
    "source_url": _ECFR,
    "effective_date": date(2020, 1, 1),
    "last_checked": date(2026, 12, 15),
    "notes": "",
}


def test_rule_row_accepts_an_ecfr_source() -> None:
    row = RuleRow.model_validate(_ROW)

    assert row.id == "ACC-FORMAT"
    assert row.type is RuleType.REGULATION
    assert row.source_citation == "164.524(c)(2)(i)"


@pytest.mark.parametrize(
    "source_url",
    [
        "https://www.hhs.gov/hipaa/for-professionals/faq/2065/index.html",
        "https://www.law.cornell.edu/cfr/text/45/164.524",
        "http://www.ecfr.gov/current/title-45/section-164.524",
        "https://www.govinfo.gov/content/pkg/CFR-2024-title45-vol1/pdf/CFR.pdf",
        "https://user@www.ecfr.gov/current/title-45/section-164.524",
    ],
)
def test_rule_row_rejects_unofficial_or_unsafe_sources(source_url: str) -> None:
    raw = {**_ROW, "source_url": source_url}

    with pytest.raises(ValidationError, match="source_url"):
        RuleRow.model_validate(raw)


def test_rule_row_accepts_federal_register_urls() -> None:
    register = (
        "https://www.federalregister.gov/documents/2026/11/19/2026-23429/"
        "hipaa-privacy-rule-changes"
    )
    govinfo = "https://www.govinfo.gov/content/pkg/FR-2026-11-19/pdf/2026-23429.pdf"

    RuleRow.model_validate({**_ROW, "source_url": register})
    RuleRow.model_validate({**_ROW, "source_url": govinfo})


def test_rule_row_rejects_a_citation_with_no_section() -> None:
    raw = {**_ROW, "source_citation": "HIPAA right of access"}

    with pytest.raises(ValidationError, match="CFR section"):
        RuleRow.model_validate(raw)


def test_rule_row_cannot_skip_validation() -> None:
    with pytest.raises(TypeError, match="model_construct"):
        RuleRow.model_construct(None)  # type: ignore[call-arg]


def test_empty_rule_file_loads_no_rows() -> None:
    path = Path(__file__).parents[2] / "rules" / "hipaa_access.yaml"

    assert load_rule_rows(path) == ()


def test_invalid_row_in_a_file_names_the_index(tmp_path: Path) -> None:
    path = tmp_path / "rules.yaml"
    path.write_text("- requirement: only this\n", encoding="utf-8")

    with pytest.raises(RuleTableError, match="row 0"):
        load_rule_rows(path)
