"""One row of the HIPAA access rule table.

Legal wording lives in these rows. Later code inserts a row's requirement
and citation. The model never writes either.

`type` uses the labels in the PRD access-requirements table. `effective_date`
is the date the row takes effect. The 2026 rule also has a later compliance
date (July 19, 2027); that distinction is not a separate field yet.
"""

from __future__ import annotations

import re
from datetime import date
from enum import StrEnum
from typing import Annotated
from urllib.parse import urlsplit

from pydantic import AfterValidator, Field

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
    source_citation: Citation
    source_url: OfficialSourceUrl
    effective_date: date
    last_checked: date
    notes: str = ""
