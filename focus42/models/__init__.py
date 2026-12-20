"""Public model exports for Focus42."""

from focus42.models.colors import normalize_hex_color, parse_hex_color
from focus42.models.config import UserConfig
from focus42.models.timer import (
    DaySummary,
    FocusStats,
    SessionRecord,
    TimerPhase,
    TimerSnapshot,
    TimerStatus,
)

__all__ = [
    "DaySummary",
    "FocusStats",
    "SessionRecord",
    "TimerPhase",
    "TimerSnapshot",
    "TimerStatus",
    "UserConfig",
    "normalize_hex_color",
    "parse_hex_color",
]
