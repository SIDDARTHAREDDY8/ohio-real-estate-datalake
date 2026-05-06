"""Shared helper utilities."""

import re
from datetime import date


def normalize_city(raw: str) -> str:
    """'columbus oh' → 'Columbus, OH'"""
    raw = raw.strip().upper()
    raw = re.sub(r"\s+", " ", raw)
    if "," not in raw:
        # assume last token is state abbreviation
        parts = raw.rsplit(" ", 1)
        return f"{parts[0].title()}, {parts[1]}" if len(parts) == 2 else raw.title()
    city, state = [p.strip() for p in raw.split(",", 1)]
    return f"{city.title()}, {state.upper()}"


def safe_divide(numerator, denominator, default=None):
    """Return numerator/denominator, or default if denominator is 0/None."""
    try:
        if denominator and float(denominator) != 0:
            return round(float(numerator) / float(denominator), 2)
    except (TypeError, ValueError):
        pass
    return default


def today_str() -> str:
    return date.today().isoformat()
