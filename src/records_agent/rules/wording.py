"""Build the legal text a draft carries for one cited rule row.

Pure functions: no file access. The caller loads the rows and grounds and
passes the day the draft is written, so only text citable that day is used.
"""

from __future__ import annotations

from collections.abc import Sequence
from datetime import date

from records_agent.exceptions import RuleTableError
from records_agent.models._base import ImmutableModel
from records_agent.rules.models import DenialGround, RuleRow


def check_ground_ids(
    rows: Sequence[RuleRow], grounds: Sequence[DenialGround]
) -> None:
    """Raise RuleTableError if a row lists a ground id that does not exist."""

    known = {ground.id for ground in grounds}
    for row in rows:
        listed = row.grounds_listed + row.grounds_listed_short
        unknown = [gid for gid in listed if gid not in known]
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


def rows_to_review(
    row_ids: Sequence[str], rows: Sequence[RuleRow]
) -> tuple[str, ...]:
    """Return the given row ids, then the rows each one names in `related_rows`.

    One level only: a related row's own related rows are not added, so the
    rows to review are exactly what the given rows list. Order is the given
    ids, then each one's related rows in turn; each id appears once. Raises
    RuleTableError for an unknown id.
    """

    by_id = {row.id: row for row in rows}
    given: list[RuleRow] = []
    for row_id in row_ids:
        row = by_id.get(row_id)
        if row is None:
            raise RuleTableError(f"Unknown rule row {row_id}")
        given.append(row)

    reached: list[str] = []
    for row_id in [row.id for row in given] + [
        related for row in given for related in row.related_rows
    ]:
        if row_id not in reached:
            reached.append(row_id)
    return tuple(reached)


def cited_text(
    row: RuleRow,
    grounds: Sequence[DenialGround],
    day: date,
) -> str:
    """Return the row's requirement, followed by its listed grounds as bullets.

    Grounds in `grounds_listed` use their full `requirement`; grounds in
    `grounds_listed_short` use their `short_requirement`.

    Raises RuleTableError if the row may not be cited on `day`, if a listed
    ground id does not exist, or if a listed ground may not be cited on `day`.
    """

    if not row.may_be_cited_on(day):
        raise RuleTableError(f"{row.id} may not be cited on {day.isoformat()}")
    short = bool(row.grounds_listed_short)
    ground_ids = row.grounds_listed_short if short else row.grounds_listed
    if not ground_ids:
        return row.requirement

    by_id = {ground.id: ground for ground in grounds}
    bullets: list[str] = []
    for ground_id in ground_ids:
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
        wording = ground.short_requirement if short else ground.requirement
        bullets.append(f"- {wording}")
    return row.requirement + "\n\n" + "\n".join(bullets)


class ShownRule(ImmutableModel):
    """One rule row as the agent sees it. `notes` and `quote` stay out."""

    id: str
    requirement: str
    definition: str
    related_rows: tuple[str, ...]


class ShownGround(ImmutableModel):
    """One denial ground as the patient and the agent see it. `notes` stay out."""

    id: str
    requirement: str
    short_requirement: str
    review_available: bool
    definition: str


def rules_shown(rows: Sequence[RuleRow], day: date) -> tuple[ShownRule, ...]:
    """Return the rows a draft may cite on `day`, as the agent sees them.

    `definition` is included even when empty, so a caller cannot drop it.
    """

    return tuple(
        ShownRule(
            id=row.id,
            requirement=row.requirement,
            definition=row.definition,
            related_rows=row.related_rows,
        )
        for row in rows
        if row.may_be_cited_on(day)
    )


def grounds_shown(
    grounds: Sequence[DenialGround], day: date
) -> tuple[ShownGround, ...]:
    """Return the grounds citable on `day`, as the patient and the agent see them.

    `definition` is included even when empty, so a caller cannot drop it.
    """

    return tuple(
        ShownGround(
            id=ground.id,
            requirement=ground.requirement,
            short_requirement=ground.short_requirement,
            review_available=ground.review_available,
            definition=ground.definition,
        )
        for ground in grounds
        if ground.may_be_cited_on(day)
    )
