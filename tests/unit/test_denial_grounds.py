"""Denial grounds load, match the source, and are listed after the right rows."""

from __future__ import annotations

from datetime import date
from pathlib import Path

import pytest
from pydantic import ValidationError

from records_agent.exceptions import RuleTableError
from records_agent.rules.load import (
    load_denial_grounds,
    load_rule_tables,
)
from records_agent.rules.models import DenialGround, RuleRow
from records_agent.rules.wording import (
    cited_text,
    grounds_shown,
    rows_to_cite,
    rows_to_review,
    rules_shown,
)

_REPO = Path(__file__).parents[2]
_ACCESS = _REPO / "rules" / "hipaa_access.yaml"
_GROUNDS_PATH = _REPO / "rules" / "denial_grounds.yaml"
_CROSSREFS = _REPO / "rules" / "hipaa_rule_crossrefs.yaml"
_DAY = date(2026, 12, 19)
_ECFR = (
    "https://www.ecfr.gov/current/title-45/subtitle-A/subchapter-C/"
    "part-164/subpart-E/section-164.524"
)
_GROUND = {
    "id": "GRD-FIXTURE",
    "requirement": "Fixture ground",
    "short_requirement": "Fixture",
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
there. A practice may deny access only on these grounds, summarised here:

- Psychotherapy notes, or information gathered for actual or expected legal \
proceedings
- An inmate's request, where a copy would jeopardize health, safety, \
security, custody or rehabilitation
- Records from research still in progress, if the patient agreed to the pause
- Records the Privacy Act allows to be withheld
- Information from a confidential source who isn't a provider
- A licensed professional judges that access would endanger someone's life or \
safety
- Likely substantial harm to the other person named in the records, not the \
patient, and that person isn't a provider
- A personal representative's request, where access would likely cause \
substantial harm"""

_REVIEW_PROCESS_BULLETS = """\
- A licensed professional judges that access is likely to endanger the life \
or physical safety of the patient or someone else
- The records mention another person who is not a provider, and a licensed \
professional judges that access is likely to cause that other person \
substantial harm. The harm is to that person, not to the patient.
- A personal representative asked, and a licensed professional judges that \
access is likely to cause substantial harm to the patient or another person"""


def _grounds() -> tuple[DenialGround, ...]:
    return load_denial_grounds(_REPO / "rules" / "denial_grounds.yaml")


def _rows() -> dict[str, RuleRow]:
    rows, _ = load_rule_tables(_ACCESS, _GROUNDS_PATH, crossref_rows_path=_CROSSREFS)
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
        _ACCESS, _GROUNDS_PATH, crossref_rows_path=_CROSSREFS
    )

    assert len(rows) == 19
    assert len(grounds) == 8


def test_every_related_row_id_exists_in_merged_rule_table() -> None:
    rows, _ = load_rule_tables(
        _ACCESS, _GROUNDS_PATH, crossref_rows_path=_CROSSREFS
    )
    known = {row.id for row in rows}

    for row in rows:
        for related_id in row.related_rows:
            assert related_id in known, (
                f"{row.id} names unknown related row {related_id}"
            )


def test_unknown_ground_id_is_refused_at_load(tmp_path: Path) -> None:
    source = (_REPO / "rules" / "hipaa_access.yaml").read_text(encoding="utf-8")
    rows_path = tmp_path / "hipaa_access.yaml"
    rows_path.write_text(
        source.replace(
            "    - GRD-REPRESENTATIVE\n  related_rows:",
            "    - GRD-NOT-A-GROUND\n  related_rows:",
            1,
        ),
        encoding="utf-8",
    )

    with pytest.raises(RuleTableError, match="GRD-NOT-A-GROUND"):
        load_rule_tables(rows_path, _GROUNDS_PATH, crossref_rows_path=_CROSSREFS)


def test_acc_right_lists_every_ground_in_short_wording() -> None:
    right = _rows()["ACC-RIGHT"]

    assert right.grounds_listed_short == _ALL_IDS
    assert right.grounds_listed == ()


def test_review_process_lists_exactly_the_reviewable_grounds_in_full() -> None:
    reviewable = tuple(g.id for g in _grounds() if g.review_available)
    process = _rows()["ACC-REVIEW-PROCESS"]

    assert process.grounds_listed == reviewable
    assert process.grounds_listed_short == ()


def test_only_two_rows_list_grounds() -> None:
    listing = {
        row_id
        for row_id, row in _rows().items()
        if row.grounds_listed or row.grounds_listed_short
    }

    assert listing == {"ACC-RIGHT", "ACC-REVIEW-PROCESS"}


def test_acc_right_text_matches_the_approved_wording() -> None:
    assert cited_text(_rows()["ACC-RIGHT"], _grounds(), _DAY) == _ACC_RIGHT_TEXT


def test_review_process_text_lists_the_full_ground_wording() -> None:
    process = _rows()["ACC-REVIEW-PROCESS"]

    text = cited_text(process, _grounds(), _DAY)

    assert text == process.requirement + "\n\n" + _REVIEW_PROCESS_BULLETS


def test_unknown_short_ground_id_is_refused_at_load(tmp_path: Path) -> None:
    source = (_REPO / "rules" / "hipaa_access.yaml").read_text(encoding="utf-8")
    rows_path = tmp_path / "hipaa_access.yaml"
    rows_path.write_text(
        source.replace("    - GRD-PRIVACY-ACT\n", "    - GRD-NOT-A-GROUND\n", 1),
        encoding="utf-8",
    )

    with pytest.raises(RuleTableError, match="GRD-NOT-A-GROUND"):
        load_rule_tables(rows_path, _GROUNDS_PATH, crossref_rows_path=_CROSSREFS)


def test_row_rejects_filling_both_ground_lists() -> None:
    right = _rows()["ACC-RIGHT"]

    with pytest.raises(ValidationError, match="not both"):
        RuleRow.model_validate(
            {**right.model_dump(), "grounds_listed": ["GRD-INMATE"]}
        )


def test_ground_requires_a_short_requirement() -> None:
    raw = {key: value for key, value in _GROUND.items() if key != "short_requirement"}

    with pytest.raises(ValidationError, match="short_requirement"):
        DenialGround.model_validate(raw)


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


def test_acc_right_grounds_not_listable_on_2026_rule_compliance_day() -> None:
    right = _rows()["ACC-RIGHT"]
    switch_day = date(2027, 7, 19)

    with pytest.raises(RuleTableError, match="ACC-RIGHT"):
        cited_text(right, _grounds(), switch_day)


def test_review_right_names_review_process_as_related() -> None:
    assert _rows()["ACC-REVIEW-RIGHT"].related_rows == ("ACC-REVIEW-PROCESS",)


def test_deadline_names_scope_and_denial_for_paragraphs_c_and_d() -> None:
    assert _rows()["ACC-DEADLINE"].related_rows == (
        "ACC-EXTENSION",
        "ACC-ACCESS-SCOPE",
        "ACC-DENIAL-SCOPE",
    )


def test_access_scope_names_the_c_implementation_rows() -> None:
    assert _rows()["ACC-ACCESS-SCOPE"].related_rows == (
        "ACC-ACCESS-PRODUCE",
        "ACC-FORMAT",
        "ACC-FORMAT-ELECTRONIC",
        "ACC-SUMMARY",
        "ACC-MANNER",
        "ACC-FEES",
    )


def test_access_produce_is_c1_only_with_no_related_rows() -> None:
    assert _rows()["ACC-ACCESS-PRODUCE"].related_rows == ()


def test_denial_scope_names_the_d_implementation_rows() -> None:
    assert _rows()["ACC-DENIAL-SCOPE"].related_rows == (
        "ACC-DENIAL-PARTIAL",
        "ACC-DENIAL-LETTER",
        "ACC-WHERE",
        "ACC-REVIEW-PROCESS",
    )


def test_denial_letter_names_complaint_crossref_rows() -> None:
    assert _rows()["ACC-DENIAL-LETTER"].related_rows == (
        "ACC-DEADLINE",
        "ACC-EXTENSION",
        "ACC-REVIEW-RIGHT",
        "PRIV-COMPLAINT-PROCESS",
        "ENF-HHS-COMPLAINT",
    )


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


def test_rows_to_review_adds_related_rows_and_lists_each_row_once() -> None:
    rows = tuple(_rows().values())

    assert rows_to_review(["ACC-REVIEW-RIGHT"], rows) == (
        "ACC-REVIEW-RIGHT",
        "ACC-REVIEW-PROCESS",
    )
    assert rows_to_review(["ACC-REVIEW-RIGHT", "ACC-REVIEW-PROCESS"], rows) == (
        "ACC-REVIEW-RIGHT",
        "ACC-REVIEW-PROCESS",
    )


def test_rows_to_review_adds_only_the_rows_a_given_row_names() -> None:
    rows = tuple(_rows().values())

    assert rows_to_review(["ACC-DEADLINE"], rows) == (
        "ACC-DEADLINE",
        "ACC-EXTENSION",
        "ACC-ACCESS-SCOPE",
        "ACC-DENIAL-SCOPE",
    )
    assert rows_to_review(["ACC-FORMAT", "ACC-MANNER"], rows) == (
        "ACC-FORMAT",
        "ACC-MANNER",
        "ACC-FORMAT-ELECTRONIC",
        "ACC-DEADLINE",
        "ACC-EXTENSION",
    )


def test_rows_to_review_refuses_an_unknown_row() -> None:
    with pytest.raises(RuleTableError, match="ACC-NOT-A-ROW"):
        rows_to_review(["ACC-NOT-A-ROW"], tuple(_rows().values()))


def test_unknown_related_row_is_refused_at_load(tmp_path: Path) -> None:
    source = (_REPO / "rules" / "hipaa_access.yaml").read_text(encoding="utf-8")
    rows_path = tmp_path / "hipaa_access.yaml"
    rows_path.write_text(
        source.replace("    - ACC-REVIEW-PROCESS\n", "    - ACC-NOT-A-ROW\n", 1),
        encoding="utf-8",
    )

    with pytest.raises(RuleTableError, match="ACC-NOT-A-ROW"):
        load_rule_tables(rows_path, _GROUNDS_PATH, crossref_rows_path=_CROSSREFS)


def test_row_rejects_naming_itself_as_related() -> None:
    right = _rows()["ACC-REVIEW-RIGHT"]

    with pytest.raises(ValidationError, match="row itself"):
        RuleRow.model_validate(
            {**right.model_dump(), "related_rows": ["ACC-REVIEW-RIGHT"]}
        )


def test_row_rejects_a_repeated_ground_id() -> None:
    process = _rows()["ACC-REVIEW-PROCESS"]

    with pytest.raises(ValidationError, match="repeat"):
        RuleRow.model_validate(
            {**process.model_dump(), "grounds_listed": ["GRD-INMATE", "GRD-INMATE"]}
        )


def test_row_rejects_a_repeated_short_ground_id() -> None:
    right = _rows()["ACC-RIGHT"]

    with pytest.raises(ValidationError, match="repeat"):
        RuleRow.model_validate(
            {
                **right.model_dump(),
                "grounds_listed_short": ["GRD-INMATE", "GRD-INMATE"],
            }
        )


def test_definitions_reach_the_agent_and_stay_out_of_emails() -> None:
    rows, grounds = load_rule_tables(
        _ACCESS, _GROUNDS_PATH, crossref_rows_path=_CROSSREFS
    )
    shown_grounds = {item.id: item for item in grounds_shown(grounds, _DAY)}
    excepted = shown_grounds["GRD-EXCEPTED"]
    assert "Mental health records as a whole are not" in excepted.definition
    assert "Psychotherapy notes" not in next(
        ground.notes for ground in grounds if ground.id == "GRD-EXCEPTED"
    )
    assert shown_grounds["GRD-ENDANGER"].definition == ""

    right = next(row for row in rules_shown(rows, _DAY) if row.id == "ACC-RIGHT")
    assert "Designated record set" in right.definition
    email = cited_text(
        next(row for row in rows if row.id == "ACC-RIGHT"), grounds, _DAY
    )
    assert "Designated record set" not in email
    assert "counseling session" not in email


def test_ground_rejects_an_unofficial_source() -> None:
    raw = {**_GROUND, "source_url": "https://www.law.cornell.edu/cfr/text/45/164.524"}

    with pytest.raises(ValidationError, match="source_url"):
        DenialGround.model_validate(raw)
