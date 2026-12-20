"""Daily goals, 7-day rolling summaries, and focus streak calculations."""

import datetime
from typing import Dict, List, Optional

from focus42.models.config import UserConfig
from focus42.models.timer import DaySummary, FocusStats, SessionRecord


def compute_focus_stats(
    records: List[SessionRecord],
    config: UserConfig,
    today: Optional[datetime.date] = None,
    live_focus_elapsed_seconds: int = 0,
) -> FocusStats:
    """Compute today's progress, current week (Mon..Sun) bars, and daily streak."""
    ref_day = today or datetime.date.today()
    today_iso = ref_day.isoformat()

    seconds_by_date: Dict[str, int] = {}
    sessions_by_date: Dict[str, int] = {}
    today_records: List[SessionRecord] = []

    for rec in records:
        if rec.date == today_iso:
            today_records.append(rec)
        if rec.phase != "focus":
            continue
        seconds_by_date[rec.date] = seconds_by_date.get(rec.date, 0) + max(
            0, int(rec.duration_seconds)
        )
        if rec.completed:
            sessions_by_date[rec.date] = sessions_by_date.get(rec.date, 0) + 1

    today_seconds = seconds_by_date.get(today_iso, 0) + max(0, int(live_focus_elapsed_seconds))
    today_sessions = sessions_by_date.get(today_iso, 0)
    today_target_min = config.target_minutes_for_weekday(ref_day.weekday())
    today_is_off = config.is_off_weekday(ref_day.weekday()) or today_target_min == 0

    # Current week Mon..Sun
    monday = ref_day - datetime.timedelta(days=ref_day.weekday())
    week_days: List[DaySummary] = []
    week_seconds = 0
    week_sessions = 0
    week_days_hit = 0
    for i in range(7):
        d = monday + datetime.timedelta(days=i)
        d_iso = d.isoformat()
        day_sec = seconds_by_date.get(d_iso, 0)
        if d == ref_day:
            day_sec += max(0, int(live_focus_elapsed_seconds))
        day_sess = sessions_by_date.get(d_iso, 0)
        target_min = config.target_minutes_for_weekday(i)
        is_off = config.is_off_weekday(i) or target_min == 0
        ds = DaySummary(
            date=d_iso,
            weekday_idx=i,
            focus_seconds=day_sec,
            sessions_count=day_sess,
            target_minutes=target_min,
            is_off_day=is_off,
            is_today=(d == ref_day),
        )
        week_days.append(ds)
        week_seconds += day_sec
        week_sessions += day_sess
        if ds.goal_reached:
            week_days_hit += 1

    # Streak: consecutive days with >= 1 completed focus session (or today still in progress)
    streak = 0
    cursor = ref_day
    if sessions_by_date.get(today_iso, 0) == 0:
        cursor = ref_day - datetime.timedelta(days=1)
    while True:
        c_iso = cursor.isoformat()
        if sessions_by_date.get(c_iso, 0) > 0:
            streak += 1
            cursor -= datetime.timedelta(days=1)
        elif config.is_off_weekday(cursor.weekday()):
            cursor -= datetime.timedelta(days=1)
            if (ref_day - cursor).days > 365:
                break
        else:
            break

    today_records.sort(key=lambda r: r.ended_at, reverse=True)

    return FocusStats(
        today_focus_seconds=today_seconds,
        today_sessions=today_sessions,
        today_target_seconds=max(0, today_target_min * 60),
        today_session_target=int(config.daily_session_target),
        today_is_off_day=today_is_off,
        week_focus_seconds=week_seconds,
        week_sessions=week_sessions,
        week_days_hit=week_days_hit,
        streak_days=streak,
        week_days=week_days,
        today_records=today_records,
    )
