"""One row of the HIPAA access rule table.

Legal wording lives in these rows. Later code inserts a row's quote,
citation and link. The model never writes any of them. `requirement` is a
plain-words summary used to choose a row; `quote` is the exact source text.

`type` uses the labels in the PRD access-requirements table. `effective_date`
is the date the source text takes effect. `compliance_date` is the first day
a draft may cite the row. `citable_until` is the last day a draft may cite
the row, or omitted when the row stays in force. For the 2026 rule the
effective and compliance dates differ: effective January 19, 2027;
compliance July 19, 2027. A superseded row, such as the current 30-day
deadline, sets `citable_until` to the day before the successor's compliance
date.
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


class RuleRow(ImmutableModel):
    """A single clause the agent is allowed to cite."""

    id: Annotated[str, Field(pattern=r"^[A-Z][A-Z0-9]*(?:-[A-Z0-9]+)+$")]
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

    @model_validator(mode="after")
    def _dates_form_a_citable_window(self) -> Self:
        if self.compliance_date < self.effective_date:
            raise ValueError(
                "compliance_date must be on or after effective_date"
            )
        if (
            self.citable_until is not None
            and self.citable_until < self.compliance_date
        ):
            raise ValueError(
                "citable_until must be on or after compliance_date"
            )
        return self

    def may_be_cited_on(self, day: date) -> bool:
        """Return whether a draft on `day` may cite this row.

        Citability is the inclusive window from `compliance_date` through
        `citable_until`. A missing `citable_until` means the row stays
        citable after `compliance_date`. `effective_date` records when the
        source text took effect and does not decide this check.
        """

        if day < self.compliance_date:
            return False
        if self.citable_until is not None and day > self.citable_until:
            return False
        return True
