"""Simulated snapshots and stats for visual testing (--simulate <mode>)."""

import datetime
import time
from typing import Tuple

from focus42.models.config import UserConfig
from focus42.models.timer import (
    DaySummary,
    FocusStats,
    SessionRecord,
    TimerPhase,
    TimerSnapshot,
    TimerStatus,
)


def build_simulation(mode: str, config: UserConfig) -> Tuple[TimerSnapshot, FocusStats]:
    now = time.time()
    today = datetime.date.today()
    monday = today - datetime.timedelta(days=today.weekday())

    phase = TimerPhase.FOCUS
    status = TimerStatus.RUNNING
    total = 25 * 60
    rem = 16 * 60 + 42
    warning = False
    round_idx = 2
    task = config.current_task or "minishell — executor"

    if mode == "break":
        phase = TimerPhase.SHORT_BREAK
        total = 5 * 60
        rem = 3 * 60 + 18
        task = "Stretch & hydrate"
    elif mode == "long_break":
        phase = TimerPhase.LONG_BREAK
        total = 15 * 60
        rem = 11 * 60 + 5
        round_idx = 4
        task = "Long break — recharge"
    elif mode == "paused":
        status = TimerStatus.PAUSED
        rem = 12 * 60 + 8
        task = "libft — bonus review"
    elif mode == "warning":
        warning = True
        rem = 14
    elif mode == "done":
        status = TimerStatus.IDLE
        rem = total
        round_idx = 1

    snap = TimerSnapshot(
        phase=phase,
        status=status,
        remaining_seconds=float(rem),
        total_seconds=total,
        round_index=round_idx,
        rounds_before_long_break=config.rounds_before_long_break,
        completed_focus_today=6 if mode == "done" else 4,
        task=task,
        warning_active=warning,
        eta_epoch=(now + rem) if status == TimerStatus.RUNNING else None,
    )

    week_days = []
    sample_minutes = [190, 210, 150, 100, 0, 0, 0]
    for i in range(7):
        d = monday + datetime.timedelta(days=i)
        is_today = d == today
        mins = 195 if (mode == "done" and is_today) else sample_minutes[i]
        week_days.append(
            DaySummary(
                date=d.isoformat(),
                weekday_idx=i,
                focus_seconds=mins * 60,
                sessions_count=max(0, mins // 25),
                target_minutes=config.target_minutes_for_weekday(i),
                is_off_day=config.is_off_weekday(i),
                is_today=is_today,
            )
        )

    today_sec = (195 if mode == "done" else 108) * 60
    records = [
        SessionRecord(
            phase="focus",
            duration_seconds=25 * 60,
            started_at=f"{today.isoformat()}T11:30:00",
            ended_at=f"{today.isoformat()}T11:55:00",
            date=today.isoformat(),
            task="minishell — parser",
            completed=True,
        ),
        SessionRecord(
            phase="focus",
            duration_seconds=25 * 60,
            started_at=f"{today.isoformat()}T10:55:00",
            ended_at=f"{today.isoformat()}T11:20:00",
            date=today.isoformat(),
            task="minishell — lexer",
            completed=True,
        ),
        SessionRecord(
            phase="focus",
            duration_seconds=25 * 60,
            started_at=f"{today.isoformat()}T10:15:00",
            ended_at=f"{today.isoformat()}T10:40:00",
            date=today.isoformat(),
            task="Review PR comments",
            completed=True,
        ),
    ]

    stats = FocusStats(
        today_focus_seconds=today_sec,
        today_sessions=6 if mode == "done" else 4,
        today_target_seconds=config.target_minutes_for_weekday(today.weekday()) * 60,
        today_session_target=config.daily_session_target,
        today_is_off_day=False,
        week_focus_seconds=sum(d.focus_seconds for d in week_days),
        week_sessions=sum(d.sessions_count for d in week_days),
        week_days_hit=sum(1 for d in week_days if d.goal_reached),
        streak_days=5,
        week_days=week_days,
        today_records=records,
    )
    return (snap, stats)
