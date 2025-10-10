from __future__ import annotations

from datetime import datetime, timedelta
from typing import Dict, Iterable, Tuple

DEFAULT_PERIODS = ["all", "5Y", "1Y", "6M", "3M", "1M"]


class PeriodResolutionError(ValueError):
    """Raised when an invalid period token is encountered."""


def resolve_periods(period_tokens: Iterable[str], available_start: datetime, end: datetime | None = None) -> Dict[str, Tuple[datetime | None, datetime]]:
    """Translate symbolic period definitions into concrete date ranges."""

    end = end or datetime.utcnow()
    resolved: Dict[str, Tuple[datetime | None, datetime]] = {}

    for token in period_tokens:
        token_upper = token.upper()
        if token_upper == "ALL":
            resolved[token] = (None, end)
            continue

        delta = _token_to_delta(token_upper)
        start = end - delta
        if start < available_start:
            start = available_start
        resolved[token] = (start, end)

    return resolved


def _token_to_delta(token: str) -> timedelta:
    if token.endswith("Y"):
        years = int(token[:-1])
        return timedelta(days=365 * years)
    if token.endswith("M"):
        months = int(token[:-1])
        return timedelta(days=30 * months)
    if token.endswith("W"):
        weeks = int(token[:-1])
        return timedelta(weeks=weeks)
    if token.endswith("D"):
        days = int(token[:-1])
        return timedelta(days=days)
    raise PeriodResolutionError(f"Unsupported period token: {token}")
