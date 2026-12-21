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
    "quote": "Fixture quote text.",
    "source_citation": "164.524(c)(2)(i)",
    "source_url": _ECFR,
    "effective_date": date(2020, 1, 1),
    "compliance_date": date(2020, 1, 1),
    "last_checked": date(2026, 12, 15),
    "notes": "",
}


def test_rule_row_accepts_an_ecfr_source() -> None:
    row = RuleRow.model_validate(_ROW)

    assert row.id == "ACC-FORMAT"
    assert row.type is RuleType.REGULATION
    assert row.source_citation == "164.524(c)(2)(i)"
    assert row.compliance_date == date(2020, 1, 1)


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


@pytest.mark.parametrize("quote", [None, "", "   "])
def test_rule_row_requires_a_quote(quote: str | None) -> None:
    raw = {key: value for key, value in _ROW.items() if key != "quote"}
    if quote is not None:
        raw["quote"] = quote

    with pytest.raises(ValidationError, match="quote"):
        RuleRow.model_validate(raw)


def test_rule_row_requires_a_compliance_date() -> None:
    raw = {key: value for key, value in _ROW.items() if key != "compliance_date"}

    with pytest.raises(ValidationError, match="compliance_date"):
        RuleRow.model_validate(raw)


def test_rule_row_rejects_compliance_before_effective() -> None:
    raw = {
        **_ROW,
        "effective_date": date(2027, 1, 19),
        "compliance_date": date(2027, 1, 18),
    }

    with pytest.raises(ValidationError, match="compliance_date"):
        RuleRow.model_validate(raw)


def test_row_is_citable_from_the_compliance_date() -> None:
    row = RuleRow.model_validate(
        {
            **_ROW,
            "id": "ACC-DEADLINE-2026",
            "type": RuleType.REGULATION_2026.value,
            "effective_date": date(2027, 1, 19),
            "compliance_date": date(2027, 7, 19),
        }
    )

    assert row.may_be_cited_on(date(2027, 2, 1)) is False
    assert row.may_be_cited_on(date(2027, 7, 18)) is False
    assert row.may_be_cited_on(date(2027, 7, 19)) is True


def test_superseded_row_stops_being_citable_after_citable_until() -> None:
    row = RuleRow.model_validate(
        {
            **_ROW,
            "id": "ACC-DEADLINE-CURRENT",
            "citable_until": date(2027, 7, 18),
        }
    )

    assert row.may_be_cited_on(date(2027, 2, 1)) is True
    assert row.may_be_cited_on(date(2027, 7, 18)) is True
    assert row.may_be_cited_on(date(2027, 7, 19)) is False


def test_row_without_citable_until_stays_citable() -> None:
    row = RuleRow.model_validate(_ROW)

    assert row.citable_until is None
    assert row.may_be_cited_on(date(2027, 7, 19)) is True


def test_rule_row_rejects_citable_until_before_compliance() -> None:
    raw = {
        **_ROW,
        "compliance_date": date(2027, 7, 19),
        "effective_date": date(2027, 1, 19),
        "citable_until": date(2027, 7, 18),
    }

    with pytest.raises(ValidationError, match="citable_until"):
        RuleRow.model_validate(raw)


def test_rule_row_rejects_a_citation_with_no_section() -> None:
    raw = {**_ROW, "source_citation": "HIPAA right of access"}

    with pytest.raises(ValidationError, match="CFR section"):
        RuleRow.model_validate(raw)


def test_rule_row_cannot_skip_validation() -> None:
    with pytest.raises(TypeError, match="model_construct"):
        RuleRow.model_construct(None)  # type: ignore[call-arg]


def test_empty_rule_file_loads_no_rows(tmp_path: Path) -> None:
    path = tmp_path / "empty.yaml"
    path.write_text("# empty\n[]\n", encoding="utf-8")

    assert load_rule_rows(path) == ()


def test_hipaa_access_table_loads_all_current_clauses() -> None:
    repo = Path(__file__).parents[2]
    rows = load_rule_rows(repo / "rules" / "hipaa_access.yaml")
    ids = [row.id for row in rows]

    expected = [
        "ACC-RIGHT",
        "ACC-REVIEW-RIGHT",
        "ACC-REQUEST-WRITTEN",
        "ACC-DEADLINE",
        "ACC-EXTENSION",
        "ACC-ACCESS-SCOPE",
        "ACC-ACCESS-PRODUCE",
        "ACC-FORMAT",
        "ACC-FORMAT-ELECTRONIC",
        "ACC-SUMMARY",
        "ACC-MANNER",
        "ACC-FEES",
        "ACC-DENIAL-SCOPE",
        "ACC-DENIAL-PARTIAL",
        "ACC-DENIAL-LETTER",
        "ACC-WHERE",
        "ACC-REVIEW-PROCESS",
    ]
    assert ids == expected
    assert len(set(ids)) == len(ids)


def test_every_hipaa_access_quote_is_verbatim_in_ecfr_excerpt() -> None:
    repo = Path(__file__).parents[2]
    rows = load_rule_rows(repo / "rules" / "hipaa_access.yaml")
    excerpt = (repo / "reports" / "ecfr_45_cfr_164.524.txt").read_text(
        encoding="utf-8"
    )
    _, source_text = excerpt.split("----- source text -----", maxsplit=1)

    assert rows, "rule table must not be empty"
    for row in rows:
        assert "..." not in row.quote, f"{row.id} quote contains an ellipsis"
        assert "\u2026" not in row.quote, f"{row.id} quote contains an ellipsis"
        assert row.quote in source_text, (
            f"{row.id} quote is missing from reports/ecfr_45_cfr_164.524.txt"
        )


def test_current_deadline_row_stops_being_citable_on_2026_compliance_date() -> None:
    repo = Path(__file__).parents[2]
    rows = {row.id: row for row in load_rule_rows(repo / "rules" / "hipaa_access.yaml")}
    deadline = rows["ACC-DEADLINE"]

    assert deadline.may_be_cited_on(date(2027, 2, 1)) is True
    assert deadline.may_be_cited_on(date(2027, 7, 18)) is True
    assert deadline.may_be_cited_on(date(2027, 7, 19)) is False


def test_crossref_rule_quotes_are_verbatim_in_ecfr_excerpts() -> None:
    repo = Path(__file__).parents[2]
    rows = load_rule_rows(repo / "rules" / "hipaa_rule_crossrefs.yaml")
    sources = {
        "PRIV-COMPLAINT-PROCESS": repo / "reports" / "ecfr_45_cfr_164.530.txt",
        "ENF-HHS-COMPLAINT": repo / "reports" / "ecfr_45_cfr_160.306.txt",
    }

    for row in rows:
        path = sources[row.id]
        excerpt = path.read_text(encoding="utf-8")
        _, source_text = excerpt.split("----- source text -----", maxsplit=1)
        assert "..." not in row.quote, f"{row.id} quote contains an ellipsis"
        assert "\u2026" not in row.quote, f"{row.id} quote contains an ellipsis"
        assert row.quote in source_text, (
            f"{row.id} quote is missing from {path.name}"
        )


def test_invalid_row_in_a_file_names_the_index(tmp_path: Path) -> None:
    path = tmp_path / "rules.yaml"
    path.write_text("- requirement: only this\n", encoding="utf-8")

    with pytest.raises(RuleTableError, match="row 0"):
        load_rule_rows(path)
