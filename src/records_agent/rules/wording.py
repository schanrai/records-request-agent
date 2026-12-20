"""Build the legal text a draft carries for one cited rule row.

Pure functions: no file access. The caller loads the rows and grounds and
passes the day the draft is written, so only text citable that day is used.
"""

from __future__ import annotations

from collections.abc import Sequence
from datetime import date

from records_agent.exceptions import RuleTableError
from records_agent.rules.models import DenialGround, RuleRow


def check_ground_ids(
    rows: Sequence[RuleRow], grounds: Sequence[DenialGround]
) -> None:
    """Raise RuleTableError if a row lists a ground id that does not exist."""

    known = {ground.id for ground in grounds}
    for row in rows:
        unknown = [gid for gid in row.grounds_listed if gid not in known]
        if unknown:
            raise RuleTableError(
                f"{row.id} lists unknown denial grounds: {', '.join(unknown)}"
            )


def check_related_row_ids(rows: Sequence[RuleRow]) -> None:
    """Raise RuleTableError if a row names a related row that does not exist."""

    known = {row.id for row in rows}
    for row in rows:
        unknown = [rid for rid in row.related_rows if rid not in known]
        if unknown:
            raise RuleTableError(
                f"{row.id} names unknown related rows: {', '.join(unknown)}"
            )


def rows_to_cite(
    row_ids: Sequence[str], rows: Sequence[RuleRow]
) -> tuple[RuleRow, ...]:
    """Return the rows the model chose to cite, in the order it chose them.

    Related rows are not added: the model decides whether to cite them. A
    row named twice appears once, at its first position. Raises
    RuleTableError for an unknown id.
    """

    by_id = {row.id: row for row in rows}
    chosen: list[RuleRow] = []
    seen: set[str] = set()
    for row_id in row_ids:
        row = by_id.get(row_id)
        if row is None:
            raise RuleTableError(f"Unknown rule row {row_id}")
        if row.id not in seen:
            seen.add(row.id)
            chosen.append(row)
    return tuple(chosen)


def cited_text(
    row: RuleRow,
    grounds: Sequence[DenialGround],
    day: date,
) -> str:
    """Return the row's requirement, followed by its listed grounds as bullets.

    Raises RuleTableError if the row may not be cited on `day`, if a listed
    ground id does not exist, or if a listed ground may not be cited on `day`.
    """

    if not row.may_be_cited_on(day):
        raise RuleTableError(f"{row.id} may not be cited on {day.isoformat()}")
    if not row.grounds_listed:
        return row.requirement

    by_id = {ground.id: ground for ground in grounds}
    bullets: list[str] = []
    for ground_id in row.grounds_listed:
        ground = by_id.get(ground_id)
        if ground is None:
            raise RuleTableError(
                f"{row.id} lists unknown denial ground {ground_id}"
            )
        if not ground.may_be_cited_on(day):
            raise RuleTableError(
                f"{row.id} lists {ground_id}, which may not be cited on "
                f"{day.isoformat()}"
            )
        bullets.append(f"- {ground.requirement}")
    return row.requirement + "\n\n" + "\n".join(bullets)
