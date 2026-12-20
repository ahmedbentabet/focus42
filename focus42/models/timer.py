"""Data models for Pomodoro phases, live snapshots, session records, and stats."""

from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Dict, List, Optional


class TimerPhase(str, Enum):
    FOCUS = "focus"
    SHORT_BREAK = "short_break"
    LONG_BREAK = "long_break"

    @property
    def label(self) -> str:
        if self == TimerPhase.FOCUS:
            return "Focus"
        if self == TimerPhase.SHORT_BREAK:
            return "Short Break"
        return "Long Break"

    @property
    def short_label(self) -> str:
        if self == TimerPhase.FOCUS:
            return "Focus"
        if self == TimerPhase.SHORT_BREAK:
            return "Break"
        return "Long"

    @property
    def is_break(self) -> bool:
        return self in (TimerPhase.SHORT_BREAK, TimerPhase.LONG_BREAK)


class TimerStatus(str, Enum):
    IDLE = "idle"
    RUNNING = "running"
    PAUSED = "paused"


@dataclass
class SessionRecord:
    phase: str  # "focus" | "short_break" | "long_break"
    duration_seconds: int
    started_at: str  # ISO timestamp (local)
    ended_at: str  # ISO timestamp (local)
    date: str  # YYYY-MM-DD (local)
    task: str = ""
    completed: bool = True

    def to_dict(self) -> Dict[str, Any]:
        return {
            "phase": self.phase,
            "durationSeconds": self.duration_seconds,
            "startedAt": self.started_at,
            "endedAt": self.ended_at,
            "date": self.date,
            "task": self.task,
            "completed": self.completed,
        }

    @classmethod
    def from_dict(cls, raw: Dict[str, Any]) -> "SessionRecord":
        return cls(
            phase=str(raw.get("phase", "focus")),
            duration_seconds=max(0, int(raw.get("durationSeconds", 0))),
            started_at=str(raw.get("startedAt", "")),
            ended_at=str(raw.get("endedAt", "")),
            date=str(raw.get("date", "")),
            task=str(raw.get("task", "")),
            completed=bool(raw.get("completed", True)),
        )


@dataclass
class DaySummary:
    date: str  # YYYY-MM-DD
    weekday_idx: int  # 0=Mon..6=Sun
    focus_seconds: int = 0
    sessions_count: int = 0
    target_minutes: int = 180
    is_off_day: bool = False
    is_today: bool = False

    @property
    def target_seconds(self) -> int:
        return max(0, self.target_minutes * 60)

    @property
    def fraction(self) -> float:
        if self.target_seconds <= 0:
            return 1.0 if self.focus_seconds > 0 else 0.0
        return max(0.0, min(1.0, self.focus_seconds / self.target_seconds))

    @property
    def goal_reached(self) -> bool:
        if self.is_off_day:
            return False
        return self.target_seconds > 0 and self.focus_seconds >= self.target_seconds


@dataclass
class FocusStats:
    today_focus_seconds: int = 0
    today_sessions: int = 0
    today_target_seconds: int = 180 * 60
    today_session_target: int = 6
    today_is_off_day: bool = False
    week_focus_seconds: int = 0
    week_sessions: int = 0
    week_days_hit: int = 0
    streak_days: int = 0
    week_days: List[DaySummary] = field(default_factory=list)
    today_records: List[SessionRecord] = field(default_factory=list)

    @property
    def today_fraction(self) -> float:
        if self.today_target_seconds <= 0:
            return 1.0 if self.today_focus_seconds > 0 else 0.0
        return max(0.0, min(1.0, self.today_focus_seconds / self.today_target_seconds))

    @property
    def today_remaining_seconds(self) -> int:
        return max(0, self.today_target_seconds - self.today_focus_seconds)

    @property
    def daily_goal_reached(self) -> bool:
        return (
            not self.today_is_off_day
            and self.today_target_seconds > 0
            and self.today_focus_seconds >= self.today_target_seconds
        )


@dataclass
class TimerSnapshot:
    phase: TimerPhase
    status: TimerStatus
    remaining_seconds: float
    total_seconds: int
    round_index: int  # 1..rounds_before_long_break
    rounds_before_long_break: int
    completed_focus_today: int
    task: str = ""
    paused_by_lock: bool = False
    warning_active: bool = False
    eta_epoch: Optional[float] = None

    @property
    def elapsed_seconds(self) -> float:
        return max(0.0, float(self.total_seconds) - max(0.0, self.remaining_seconds))

    @property
    def progress_fraction(self) -> float:
        if self.total_seconds <= 0:
            return 0.0
        return max(0.0, min(1.0, self.elapsed_seconds / float(self.total_seconds)))

    @property
    def is_running(self) -> bool:
        return self.status == TimerStatus.RUNNING

    @property
    def is_paused(self) -> bool:
        return self.status == TimerStatus.PAUSED

    @property
    def is_idle(self) -> bool:
        return self.status == TimerStatus.IDLE

    @property
    def ring_state(self) -> str:
        if self.warning_active:
            return "alert"
        if self.status == TimerStatus.PAUSED:
            return "paused"
        if self.phase == TimerPhase.SHORT_BREAK:
            return "break"
        if self.phase == TimerPhase.LONG_BREAK:
            return "long_break"
        return "focus"
