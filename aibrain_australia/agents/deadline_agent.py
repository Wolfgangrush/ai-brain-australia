"""Australian limitation-period classifier and indicative deadline calculator.

The periods returned here are broad starting points only.  Australian
limitation law is state- and territory-based, and exceptions, extensions,
accrual rules, discoverability rules and long-stop periods can change the
answer in a particular matter.
"""

from __future__ import annotations

import re
from datetime import date
from typing import Optional

LIMITATION_NOTE = (
    "Australia has no single national statute governing limitation periods. "
    "Verify the applicable state or territory Act: Limitation Act 1969 (NSW); "
    "Limitation of Actions "
    "Act 1958 (Vic); Limitation of Actions Act 1974 (Qld); Limitation Act 2005 "
    "(WA); Limitation of Actions Act 1936 (SA); Limitation Act 1974 (Tas); "
    "Limitation Act 1985 (ACT); Limitation Act 1981 (NT)."
)

_RULES = (
    (
        re.compile(r"\b(?:defamation|libel|slander)\b", re.I),
        "Defamation",
        "1 year",
        "varies by state/territory; verify",
        1,
    ),
    (
        None,  # Personal injury has a small compound matching rule.
        "Personal injury",
        "3 years (from discoverability) + 12-year long-stop",
        ("e.g. Limitation Act 1969 (NSW) Div 6 Pt 2 — varies by state/territory; verify"),
        3,
    ),
    (
        re.compile(r"\b(?:land|immovable|possession)\b", re.I),
        "Recovery of land",
        "12 to 15 years",
        "varies by state/territory; verify the applicable Limitation Act",
        12,
    ),
    (
        re.compile(r"\b(?:deed|specialty)\b", re.I),
        "Deed",
        "12 years (6 years in Qld from 1 Aug 2025)",
        "varies by state/territory; verify",
        12,
    ),
    (
        re.compile(r"\b(?:contract|breach|debt|loan)\b", re.I),
        "Contract",
        "6 years (most states)",
        (
            "e.g. Limitation Act 1969 (NSW) / Limitation of Actions Act 1958 "
            "(Vic) — varies by state/territory; verify"
        ),
        6,
    ),
    (
        re.compile(r"\b(?:tort|negligence|nuisance|trespass|damage)\b", re.I),
        "Tort",
        "6 years (most states)",
        "varies by state/territory; verify",
        6,
    ),
)

_DEFAULT_RULE = (
    "General / residuary",
    "6 years (most states)",
    "varies by state/territory; verify",
    6,
)

_NUMERIC_DATE_PATTERNS = (
    (re.compile(r"(?<!\d)(\d{2})[-/](\d{2})[-/](\d{4})(?!\d)"), "dmy"),
    (re.compile(r"(?<!\d)(\d{4})-(\d{2})-(\d{2})(?!\d)"), "ymd"),
)

_MONTHS = {
    name.lower(): number
    for number, name in enumerate(
        (
            "January",
            "February",
            "March",
            "April",
            "May",
            "June",
            "July",
            "August",
            "September",
            "October",
            "November",
            "December",
        ),
        start=1,
    )
}
_MONTH_PATTERN = "|".join(month.title() for month in _MONTHS)
_TEXT_DATE_PATTERNS = (
    (
        re.compile(
            rf"\b(\d{{1,2}})\s+({_MONTH_PATTERN})\s+(\d{{4}})\b",
            re.I,
        ),
        "dmy_text",
    ),
    (
        re.compile(
            rf"\b({_MONTH_PATTERN})\s+(\d{{1,2}}),?\s+(\d{{4}})\b",
            re.I,
        ),
        "mdy_text",
    ),
)


def _classify(text: str) -> tuple[str, str, str, int]:
    """Return the first matching category rule."""
    for pattern, category, period, article, years in _RULES:
        if category == "Personal injury":
            personal_injury = re.search(r"\bpersonal\s+injur(?:y|ies)\b", text, re.I)
            accident = re.search(r"\baccident\b", text, re.I)
            negligence = re.search(r"\bnegligence\b", text, re.I)
            injury = re.search(r"\binjur(?:y|ies)\b", text, re.I)
            if personal_injury or accident or (negligence and injury):
                return category, period, article, years
        elif pattern is not None and pattern.search(text):
            return category, period, article, years
    return _DEFAULT_RULE


def _make_date(groups: tuple[str, ...], kind: str) -> Optional[date]:
    """Convert matched date components, rejecting impossible calendar dates."""
    try:
        if kind == "dmy":
            day, month, year = map(int, groups)
        elif kind == "ymd":
            year, month, day = map(int, groups)
        elif kind == "dmy_text":
            day = int(groups[0])
            month = _MONTHS[groups[1].lower()]
            year = int(groups[2])
        else:
            month = _MONTHS[groups[0].lower()]
            day = int(groups[1])
            year = int(groups[2])
        return date(year, month, day)
    except (KeyError, TypeError, ValueError):
        return None


def _extract_date(text: str) -> Optional[date]:
    """Extract the first valid supported date in textual order."""
    candidates: list[tuple[int, date]] = []
    for pattern, kind in (*_NUMERIC_DATE_PATTERNS, *_TEXT_DATE_PATTERNS):
        for match in pattern.finditer(text):
            parsed = _make_date(match.groups(), kind)
            if parsed is not None:
                candidates.append((match.start(), parsed))
    return min(candidates, key=lambda item: item[0])[1] if candidates else None


def _add_years(start: date, years: int) -> date:
    """Add exact calendar years, clamping Feb 29 to Feb 28 in non-leap years."""
    try:
        return start.replace(year=start.year + years)
    except ValueError:
        return date(start.year + years, 2, 28)


def _result(payload: str) -> dict:
    text = (payload or "").strip()
    category, period, article, years = _classify(text)
    start = _extract_date(text)
    deadline = _add_years(start, years) if start else None

    return {
        "agent": "deadline_agent",
        "status": "ok",
        "category": category,
        "period": period,
        "article": article,
        "start_date": start.isoformat() if start else None,
        "deadline": deadline.isoformat() if deadline else None,
        "days_remaining": (deadline - date.today()).days if deadline else None,
        "note": LIMITATION_NOTE,
    }


def handle(payload: str) -> dict:
    """Classify an Australian limitation query and calculate an indicative date."""
    return _result(payload)


def handle_deadline(query: str) -> dict:
    """Backward-compatible entry point retained for callers from v0.1."""
    result = _result(query)
    # These aliases preserve the v0.1 API while ``handle`` exposes the new API.
    result["status"] = "ok"
    result["limitation_note"] = LIMITATION_NOTE
    return result
