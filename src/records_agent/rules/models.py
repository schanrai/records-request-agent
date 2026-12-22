"""One row of the HIPAA access rule table.

Legal wording lives in these rows. Later code inserts a row's requirement,
citation and link into a draft. The model never writes any of them.
`requirement` is the plain-words statement an email carries, with every limit
the clause sets; `quote` is the exact source text it is checked against and
is not emailed.

`type` uses the labels in the PRD access-requirements table. `effective_date`
is the date the source text takes effect. `compliance_date` is the first day
a draft may cite the row. `citable_until` is the last day a draft may cite
the row, or omitted when the row stays in force. For the 2026 rule the
effective and compliance dates differ: effective January 19, 2027;
compliance July 19, 2027. A superseded row, such as the current 30-day
deadline, sets `citable_until` to the day before the successor's compliance
date.

`grounds_listed` holds the ids of the denial grounds code lists, as bullets
in that order, after the row's requirement, each in its full `requirement`
wording. `grounds_listed_short` does the same with each ground's
`short_requirement`. A row fills at most one of them; empty means none.

`related_rows` holds the ids of rule rows this row's clause refers to. The
model is shown them alongside this row and decides whether a draft cites
them too; code does not add them.

`definition` is the plain-words meaning of a legal term the row or ground
uses. The patient sees it beside the ground, and the agent is given it with
the row or ground. Emails do not carry it. Empty means the wording already
says the whole thing. `notes` is for us only and is not shown.

`DenialGround` is one permitted ground for denying access, from
`rules/denial_grounds.yaml`. Its `requirement` is the full plain-words
bullet; `short_requirement` is the summarised bullet for rows that list every
ground; `quote` is the source text.
"""

from __future__ import annotations

import re
from datetime import date
from enum import StrEnum
from typing import Annotated, Self
from urllib.parse import urlsplit

from pydantic import AfterValidator, Field, model_validator

from records_agent.models._base import ImmutableModel, NonBlankStr

_SECTION = re.compile(r"\d+\.\d+")

_ECFR_HOSTS = frozenset({"ecfr.gov", "www.ecfr.gov"})
_FEDERAL_REGISTER_HOSTS = frozenset(
    {"federalregister.gov", "www.federalregister.gov"}
)
_GOVINFO_HOSTS = frozenset({"govinfo.gov", "www.govinfo.gov"})


class RuleType(StrEnum):
    """Kind of access rule. Values match the PRD table."""

    REGULATION = "Regulation"
    REGULATION_2026 = "Regulation, 2026 rule (from July 19, 2027)"


def _require_cfr_section(value: str) -> str:
    if not value.strip():
        raise ValueError("must not be empty or whitespace")
    if _SECTION.search(value) is None:
        raise ValueError("must name a CFR section, for example 164.524(c)(2)(i)")
    return value


def _official_source(value: str) -> str:
    parsed = urlsplit(value)
    host = (parsed.hostname or "").lower()
    official = host in _ECFR_HOSTS or host in _FEDERAL_REGISTER_HOSTS
    federal_register_pdf = host in _GOVINFO_HOSTS and parsed.path.startswith(
        "/content/pkg/FR-"
    )
    if (
        parsed.scheme != "https"
        or parsed.username is not None
        or parsed.port not in (None, 443)
        or not (official or federal_register_pdf)
    ):
        raise ValueError(
            "source_url must be an https eCFR page, a Federal Register page, "
            "or a govinfo.gov Federal Register document. HHS guidance is not a source."
        )
    return value


Citation = Annotated[str, AfterValidator(_require_cfr_section)]
OfficialSourceUrl = Annotated[str, AfterValidator(_official_source)]
GroundId = Annotated[str, Field(pattern=r"^GRD-[A-Z0-9]+(?:-[A-Z0-9]+)*$")]
RuleId = Annotated[str, Field(pattern=r"^[A-Z][A-Z0-9]*(?:-[A-Z0-9]+)+$")]


class RuleRow(ImmutableModel):
    """A single clause the agent is allowed to cite."""

    id: RuleId
    type: RuleType
    requirement: NonBlankStr
    quote: NonBlankStr
    source_citation: Citation
    source_url: OfficialSourceUrl
    effective_date: date
    compliance_date: date
    citable_until: date | None = None
    last_checked: date
    notes: str = ""
    definition: str = ""
    grounds_listed: tuple[GroundId, ...] = ()
    grounds_listed_short: tuple[GroundId, ...] = ()
    related_rows: tuple[RuleId, ...] = ()

    @model_validator(mode="after")
    def _row_is_consistent(self) -> Self:
        _check_citable_window(
            self.effective_date, self.compliance_date, self.citable_until
        )
        if self.grounds_listed and self.grounds_listed_short:
            raise ValueError(
                "a row fills grounds_listed or grounds_listed_short, not both"
            )
        if len(set(self.grounds_listed)) != len(self.grounds_listed):
            raise ValueError("grounds_listed must not repeat a ground id")
        if len(set(self.grounds_listed_short)) != len(self.grounds_listed_short):
            raise ValueError("grounds_listed_short must not repeat a ground id")
        if len(set(self.related_rows)) != len(self.related_rows):
            raise ValueError("related_rows must not repeat a row id")
        if self.id in self.related_rows:
            raise ValueError("related_rows must not name the row itself")
        return self

    def may_be_cited_on(self, day: date) -> bool:
        """Return whether a draft on `day` may cite this row.

        Citability is the inclusive window from `compliance_date` through
        `citable_until`. A missing `citable_until` means the row stays
        citable after `compliance_date`. `effective_date` records when the
        source text took effect and does not decide this check.
        """

        return _within_window(day, self.compliance_date, self.citable_until)


class DenialGround(ImmutableModel):
    """One ground on which a practice may deny access."""

    id: GroundId
    requirement: NonBlankStr
    short_requirement: NonBlankStr
    quote: NonBlankStr
    source_citation: Citation
    source_url: OfficialSourceUrl
    review_available: bool
    effective_date: date
    compliance_date: date
    citable_until: date | None = None
    last_checked: date
    notes: str = ""
    definition: str = ""

    @model_validator(mode="after")
    def _dates_form_a_citable_window(self) -> Self:
        _check_citable_window(
            self.effective_date, self.compliance_date, self.citable_until
        )
        return self

    def may_be_cited_on(self, day: date) -> bool:
        """Return whether a draft on `day` may list this ground."""

        return _within_window(day, self.compliance_date, self.citable_until)


def _check_citable_window(
    effective_date: date, compliance_date: date, citable_until: date | None
) -> None:
    if compliance_date < effective_date:
        raise ValueError("compliance_date must be on or after effective_date")
    if citable_until is not None and citable_until < compliance_date:
        raise ValueError("citable_until must be on or after compliance_date")


def _within_window(
    day: date, compliance_date: date, citable_until: date | None
) -> bool:
    if day < compliance_date:
        return False
    return citable_until is None or day <= citable_until
