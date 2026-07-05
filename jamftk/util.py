"""Small shared helpers: date and version parsing used across reports."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Optional


def parse_jamf_datetime(value: Optional[str]) -> Optional[datetime]:
    """Parse a Jamf ISO-8601 timestamp into a timezone-aware datetime.

    Returns None for empty or unparseable values so callers can decide how to
    treat devices with no recorded check-in.
    """
    if not value:
        return None
    normalized = value.replace("Z", "+00:00")
    try:
        dt = datetime.fromisoformat(normalized)
    except ValueError:
        return None
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt


def version_tuple(version: str) -> tuple[int, ...]:
    """Turn a macOS version string ('14.5', '13.6.1') into a comparable tuple.

    Non-numeric fragments are ignored so a build suffix never raises.
    """
    parts: list[int] = []
    for fragment in str(version).split("."):
        try:
            parts.append(int(fragment))
        except ValueError:
            break
    return tuple(parts) if parts else (0,)


def meets_minimum_version(actual: str, minimum: str) -> bool:
    """True if ``actual`` is at least ``minimum`` (padded, left-to-right)."""
    a = version_tuple(actual)
    m = version_tuple(minimum)
    length = max(len(a), len(m))
    a += (0,) * (length - len(a))
    m += (0,) * (length - len(m))
    return a >= m
