"""Time and duration formatting helpers for Focus42."""

import datetime
import math
from typing import Optional


def format_countdown(seconds: float) -> str:
    """Format remaining seconds as MM:SS (or H:MM:SS if >= 1h)."""
    total = max(0, int(math.ceil(seconds)))
    hours, rem = divmod(total, 3600)
    mins, secs = divmod(rem, 60)
    if hours > 0:
        return f"{hours}:{mins:02d}:{secs:02d}"
    return f"{mins:02d}:{secs:02d}"


def format_duration_short(seconds: float) -> str:
    """Format durations compactly like '2h 05m', '45m', '0m'."""
    total_min = max(0, int(seconds) // 60)
    hours, mins = divmod(total_min, 60)
    if hours > 0 and mins > 0:
        return f"{hours}h {mins:02d}m"
    if hours > 0:
        return f"{hours}h"
    return f"{mins}m"


def format_target_hm(minutes: int) -> str:
    """Format target minutes as '03:00' for steppers."""
    m = max(0, int(minutes))
    hours, rem = divmod(m, 60)
    return f"{hours:02d}:{rem:02d}"


def format_target_tile(minutes: int) -> str:
    """Format weekday tile value like '3h 00' or '45m'."""
    m = max(0, int(minutes))
    if m == 0:
        return "Off"
    hours, rem = divmod(m, 60)
    if hours > 0:
        return f"{hours}h {rem:02d}"
    return f"{rem}m"


def format_clock_hm(epoch: Optional[float]) -> str:
    """Format a POSIX epoch timestamp as local HH:MM."""
    if epoch is None:
        return "--:--"
    try:
        return datetime.datetime.fromtimestamp(epoch).strftime("%H:%M")
    except (OSError, OverflowError, ValueError):
        return "--:--"


def format_today_header(now: Optional[datetime.date] = None) -> str:
    """Format date header like 'Saturday, Dec 20'."""
    d = now or datetime.date.today()
    return d.strftime("%A, %b ") + str(d.day)
