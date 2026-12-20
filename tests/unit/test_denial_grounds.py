"""Denial grounds load, match the source, and are listed after the right rows."""

from __future__ import annotations

from datetime import date
from pathlib import Path

import pytest
from pydantic import ValidationError

from records_agent.exceptions import RuleTableError
from records_agent.rules.load import (
    load_denial_grounds,
    load_rule_rows,
    load_rule_tables,
)
from records_agent.rules.models import DenialGround, RuleRow
from records_agent.rules.wording import cited_text, rows_to_cite

_REPO = Path(__file__).parents[2]
_DAY = date(2026, 12, 19)
_ECFR = (
    "https://www.ecfr.gov/current/title-45/subtitle-A/subchapter-C/"
    "part-164/subpart-E/section-164.524"
)
_GROUND = {
    "id": "GRD-FIXTURE",
    "requirement": "Fixture ground",
    "quote": "Fixture quote.",
    "source_citation": "164.524(a)(2)(ii)",
    "source_url": _ECFR,
    "review_available": False,
    "effective_date": date(2001, 4, 14),
    "compliance_date": date(2003, 4, 14),
    "last_checked": _DAY,
}
_ALL_IDS = (
    "GRD-EXCEPTED",
    "GRD-INMATE",
    "GRD-RESEARCH",
    "GRD-PRIVACY-ACT",
    "GRD-CONFIDENTIAL-SOURCE",
    "GRD-ENDANGER",
    "GRD-OTHER-PERSON",
    "GRD-REPRESENTATIVE",
)

_ACC_RIGHT_TEXT = """\
A patient has a right to inspect and get a copy of their records in a \
practice's designated record set, for as long as the practice keeps them \
there. A practice may deny access only in these circumstances:

- The records are psychotherapy notes, or information compiled for, or in \
reasonable anticipation of, a civil, criminal or administrative proceeding
- The patient is an inmate, and a copy would jeopardize health, safety, \
security, custody or rehabilitation
- The records were created in research that includes treatment, the research \
is still in progress, and the patient agreed
- The records are covered by the Privacy Act, and that law allows the denial
- The information came from someone other than a provider, under a promise of \
confidentiality, and access would likely reveal the source
- A licensed professional judges that access is likely to endanger the life \
or physical safety of the patient or someone else
- The records mention another person who is not a provider, and access is \
likely to cause that person substantial harm
- A personal representative asked, and access is likely to cause substantial \
harm"""


def _grounds() -> tuple[DenialGround, ...]:
    return load_denial_grounds(_REPO / "rules" / "denial_grounds.yaml")


def _rows() -> dict[str, RuleRow]:
    rows = load_rule_rows(_REPO / "rules" / "hipaa_access.yaml")
    return {row.id: row for row in rows}


def test_denial_grounds_load_in_regulation_order() -> None:
    assert tuple(ground.id for ground in _grounds()) == _ALL_IDS


def test_every_denial_ground_quote_is_verbatim_in_ecfr_excerpt() -> None:
    excerpt = (_REPO / "reports" / "ecfr_45_cfr_164.524.txt").read_text(
        encoding="utf-8"
    )
    _, source_text = excerpt.split("----- source text -----", maxsplit=1)

    for ground in _grounds():
        assert "..." not in ground.quote, f"{ground.id} quote has an ellipsis"
        assert "\u2026" not in ground.quote, f"{ground.id} quote has an ellipsis"
        assert ground.quote in source_text, (
            f"{ground.id} quote is missing from reports/ecfr_45_cfr_164.524.txt"
        )


def test_review_flag_follows_the_paragraph() -> None:
    for ground in _grounds():
        expected = ground.source_citation.startswith("164.524(a)(3)")
        assert ground.review_available is expected, ground.id


def test_tables_load_together_when_every_listed_ground_id_exists() -> None:
    rows, grounds = load_rule_tables(
        _REPO / "rules" / "hipaa_access.yaml",
        _REPO / "rules" / "denial_grounds.yaml",
    )

    assert len(rows) == 15
    assert len(grounds) == 8


def test_unknown_ground_id_is_refused_at_load(tmp_path: Path) -> None:
    source = (_REPO / "rules" / "hipaa_access.yaml").read_text(encoding="utf-8")
    rows_path = tmp_path / "hipaa_access.yaml"
    rows_path.write_text(
        source.replace("    - GRD-INMATE\n", "    - GRD-NOT-A-GROUND\n", 1),
        encoding="utf-8",
    )

    with pytest.raises(RuleTableError, match="GRD-NOT-A-GROUND"):
        load_rule_tables(rows_path, _REPO / "rules" / "denial_grounds.yaml")


def test_acc_right_lists_every_ground() -> None:
    assert _rows()["ACC-RIGHT"].grounds_listed == _ALL_IDS


def test_review_process_lists_exactly_the_reviewable_grounds() -> None:
    reviewable = tuple(g.id for g in _grounds() if g.review_available)

    assert _rows()["ACC-REVIEW-PROCESS"].grounds_listed == reviewable


def test_only_two_rows_list_grounds() -> None:
    listing = {
        row_id for row_id, row in _rows().items() if row.grounds_listed
    }

    assert listing == {"ACC-RIGHT", "ACC-REVIEW-PROCESS"}


def test_acc_right_text_matches_the_approved_wording() -> None:
    assert cited_text(_rows()["ACC-RIGHT"], _grounds(), _DAY) == _ACC_RIGHT_TEXT


def test_review_right_text_is_its_requirement_alone() -> None:
    review = _rows()["ACC-REVIEW-RIGHT"]

    text = cited_text(review, _grounds(), _DAY)

    assert text == review.requirement
    assert text.endswith("as that reviewer decides.")


def test_row_without_grounds_returns_its_requirement() -> None:
    deadline = _rows()["ACC-DEADLINE"]

    assert cited_text(deadline, _grounds(), _DAY) == deadline.requirement


def test_cited_text_refuses_a_row_not_citable_that_day() -> None:
    deadline = _rows()["ACC-DEADLINE"]

    with pytest.raises(RuleTableError, match="ACC-DEADLINE"):
        cited_text(deadline, _grounds(), date(2027, 7, 19))


def test_cited_text_refuses_a_ground_past_its_end_date() -> None:
    right = _rows()["ACC-RIGHT"]
    still_citable = RuleRow.model_validate(
        {**right.model_dump(), "citable_until": None}
    )

    with pytest.raises(RuleTableError, match="GRD-EXCEPTED"):
        cited_text(still_citable, _grounds(), date(2027, 7, 19))


def test_review_right_names_review_process_as_related() -> None:
    assert _rows()["ACC-REVIEW-RIGHT"].related_rows == ("ACC-REVIEW-PROCESS",)


def test_citing_review_right_does_not_add_its_related_row() -> None:
    rows = tuple(_rows().values())

    cited = rows_to_cite(["ACC-REVIEW-RIGHT"], rows)

    assert [row.id for row in cited] == ["ACC-REVIEW-RIGHT"]


def test_rows_to_cite_keeps_the_model_order_and_drops_repeats() -> None:
    rows = tuple(_rows().values())

    cited = rows_to_cite(
        ["ACC-REVIEW-RIGHT", "ACC-REVIEW-PROCESS", "ACC-REVIEW-RIGHT"], rows
    )

    assert [row.id for row in cited] == ["ACC-REVIEW-RIGHT", "ACC-REVIEW-PROCESS"]


def test_rows_to_cite_refuses_an_unknown_row() -> None:
    with pytest.raises(RuleTableError, match="ACC-NOT-A-ROW"):
        rows_to_cite(["ACC-NOT-A-ROW"], tuple(_rows().values()))


def test_unknown_related_row_is_refused_at_load(tmp_path: Path) -> None:
    source = (_REPO / "rules" / "hipaa_access.yaml").read_text(encoding="utf-8")
    rows_path = tmp_path / "hipaa_access.yaml"
    rows_path.write_text(
        source.replace("    - ACC-REVIEW-PROCESS\n", "    - ACC-NOT-A-ROW\n", 1),
        encoding="utf-8",
    )

    with pytest.raises(RuleTableError, match="ACC-NOT-A-ROW"):
        load_rule_tables(rows_path, _REPO / "rules" / "denial_grounds.yaml")


def test_row_rejects_naming_itself_as_related() -> None:
    right = _rows()["ACC-REVIEW-RIGHT"]

    with pytest.raises(ValidationError, match="row itself"):
        RuleRow.model_validate(
            {**right.model_dump(), "related_rows": ["ACC-REVIEW-RIGHT"]}
        )


def test_row_rejects_a_repeated_ground_id() -> None:
    right = _rows()["ACC-RIGHT"]

    with pytest.raises(ValidationError, match="repeat"):
        RuleRow.model_validate(
            {**right.model_dump(), "grounds_listed": ["GRD-INMATE", "GRD-INMATE"]}
        )


def test_ground_rejects_an_unofficial_source() -> None:
    raw = {**_GROUND, "source_url": "https://www.law.cornell.edu/cfr/text/45/164.524"}

    with pytest.raises(ValidationError, match="source_url"):
        DenialGround.model_validate(raw)
