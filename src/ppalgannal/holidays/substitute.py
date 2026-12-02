from datetime import date, timedelta
from typing import NamedTuple

from ppalgannal.holidays.constant import Holiday, SubstituteRule


class HolidayUnit(NamedTuple):
    """A single holiday rule: one date, or a three-day block."""

    dates: tuple[date, ...]
    name: str
    rule: SubstituteRule


def _triggers_substitute(unit: HolidayUnit) -> bool:
    if unit.rule == SubstituteRule.WEEKEND:
        return any(day.weekday() >= 5 for day in unit.dates)

    if unit.rule == SubstituteRule.SUNDAY:
        return any(day.weekday() == 6 for day in unit.dates)

    return False


def _add_substitute(holidays: dict[date, Holiday], anchor: date, name: str) -> None:
    candidate = anchor + timedelta(days=1)
    while candidate.weekday() in (5, 6) or candidate in holidays:
        candidate += timedelta(days=1)

    holidays[candidate] = Holiday(
        date=candidate,
        name=f"{name} 대체공휴일",
        is_substitute=True,
    )


def add_substitute_holidays(
    holidays: dict[date, Holiday],
    units: list[HolidayUnit],
) -> None:
    """Add substitute holidays required by Article 3 of the holiday regulation."""
    units_by_date: dict[date, list[HolidayUnit]] = {}
    for unit in units:
        for day in unit.dates:
            units_by_date.setdefault(day, []).append(unit)

    # Holidays overlapping on a weekday produce one substitute in total.
    claims: list[tuple[date, str]] = []
    for day, overlapping in units_by_date.items():
        if day.weekday() >= 5 or len(overlapping) < 2:
            continue

        # A holiday that already qualifies on its own keeps that separate substitute.
        candidates = [
            unit
            for unit in overlapping
            if unit.rule != SubstituteRule.NONE and not _triggers_substitute(unit)
        ]
        if not candidates:
            continue

        # Name the shared substitute after a single-day holiday when possible.
        named = next(
            (unit for unit in candidates if len(unit.dates) == 1),
            candidates[0],
        )
        anchor = max(max(unit.dates) for unit in overlapping)
        claims.append((anchor, named.name))

    # Every holiday that overlaps a weekend gets its own substitute.
    for unit in units:
        if _triggers_substitute(unit):
            claims.append((unit.dates[-1], unit.name))

    # Stable sort keeps overlap claims first when anchors are equal
    for anchor, name in sorted(claims, key=lambda claim: claim[0]):
        _add_substitute(holidays, anchor, name)
