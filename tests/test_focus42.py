"""Unit tests for Focus42 Pomodoro engine, stats, formatting, config, and audio."""

import datetime
import os
import tempfile
import unittest

from focus42.core.engine import PomodoroEngine
from focus42.core.formatting import (
    format_countdown,
    format_duration_short,
    format_target_hm,
    format_target_tile,
)
from focus42.core.simulation import build_simulation
from focus42.core.stats import compute_focus_stats
from focus42.models.config import UserConfig
from focus42.models.timer import SessionRecord, TimerPhase, TimerStatus
from focus42.services.config_service import ConfigService
from focus42.services.history_service import HistoryService
from focus42.services.sound_service import build_alert_wav_bytes, clamp_sound_volume


class FakeClock:
    def __init__(self, mono: float = 1000.0, wall: float = 1766250000.0) -> None:
        self.mono = mono
        self.wall = wall

    def advance(self, seconds: float) -> None:
        self.mono += seconds
        self.wall += seconds


class TestPomodoroEngine(unittest.TestCase):
    def test_full_cycle_transitions_to_long_break(self) -> None:
        cfg = UserConfig(
            focus_minutes=25,
            short_break_minutes=5,
            long_break_minutes=15,
            rounds_before_long_break=2,
        )
        clk = FakeClock()
        recorded = []
        completed = []
        engine = PomodoroEngine(
            config=cfg,
            on_session_recorded=recorded.append,
            on_phase_completed=lambda a, b, auto: completed.append((a, b, auto)),
            clock_mono=lambda: clk.mono,
            clock_wall=lambda: clk.wall,
        )

        # Round 1 focus
        engine.start()
        clk.advance(25 * 60)
        res = engine.tick()
        self.assertEqual(res, (TimerPhase.FOCUS, TimerPhase.SHORT_BREAK))
        self.assertEqual(engine.snapshot().phase, TimerPhase.SHORT_BREAK)
        self.assertEqual(engine.snapshot().round_index, 1)
        self.assertEqual(engine.snapshot().completed_focus_today, 1)

        # Short break -> Round 2 focus
        engine.start()
        clk.advance(5 * 60)
        res = engine.tick()
        self.assertEqual(res, (TimerPhase.SHORT_BREAK, TimerPhase.FOCUS))
        self.assertEqual(engine.snapshot().round_index, 2)

        # Round 2 focus -> Long break
        engine.start()
        clk.advance(25 * 60)
        res = engine.tick()
        self.assertEqual(res, (TimerPhase.FOCUS, TimerPhase.LONG_BREAK))
        self.assertEqual(engine.snapshot().completed_focus_today, 2)

        # Long break -> resets to Round 1 focus
        engine.start()
        clk.advance(15 * 60)
        res = engine.tick()
        self.assertEqual(res, (TimerPhase.LONG_BREAK, TimerPhase.FOCUS))
        self.assertEqual(engine.snapshot().round_index, 1)
        self.assertEqual(len(recorded), 4)
        self.assertEqual(len(completed), 4)

    def test_pause_resume_and_lock_resume(self) -> None:
        cfg = UserConfig(focus_minutes=10)
        clk = FakeClock()
        engine = PomodoroEngine(
            config=cfg,
            clock_mono=lambda: clk.mono,
            clock_wall=lambda: clk.wall,
        )
        engine.start()
        clk.advance(120)
        engine.pause(by_lock=True)
        snap = engine.snapshot()
        self.assertEqual(snap.status, TimerStatus.PAUSED)
        self.assertTrue(snap.paused_by_lock)
        self.assertAlmostEqual(snap.remaining_seconds, 480.0, delta=0.1)

        # Time passes while locked
        clk.advance(300)
        self.assertAlmostEqual(engine.snapshot().remaining_seconds, 480.0, delta=0.1)

        # Unlock resumes
        self.assertTrue(engine.resume_if_paused_by_lock())
        self.assertEqual(engine.snapshot().status, TimerStatus.RUNNING)

        # Manual pause should NOT auto-resume on unlock
        engine.pause(by_lock=False)
        self.assertFalse(engine.resume_if_paused_by_lock())

    def test_warning_flag_and_extend_minutes(self) -> None:
        cfg = UserConfig(focus_minutes=2, warning_flash_enabled=True, warning_flash_seconds=30)
        clk = FakeClock()
        engine = PomodoroEngine(
            config=cfg,
            clock_mono=lambda: clk.mono,
            clock_wall=lambda: clk.wall,
        )
        engine.start()
        clk.advance(95)
        snap = engine.snapshot()
        self.assertTrue(snap.warning_active)
        self.assertAlmostEqual(snap.remaining_seconds, 25.0, delta=0.1)

        engine.extend_minutes(5)
        snap2 = engine.snapshot()
        self.assertFalse(snap2.warning_active)
        self.assertAlmostEqual(snap2.remaining_seconds, 325.0, delta=0.1)

    def test_auto_start_breaks(self) -> None:
        cfg = UserConfig(focus_minutes=1, short_break_minutes=2, auto_start_breaks=True)
        clk = FakeClock()
        engine = PomodoroEngine(
            config=cfg,
            clock_mono=lambda: clk.mono,
            clock_wall=lambda: clk.wall,
        )
        engine.start()
        clk.advance(60)
        engine.tick()
        snap = engine.snapshot()
        self.assertEqual(snap.phase, TimerPhase.SHORT_BREAK)
        self.assertEqual(snap.status, TimerStatus.RUNNING)


class TestStatsAndFormatting(unittest.TestCase):
    def test_stats_week_and_streak(self) -> None:
        today = datetime.date(2026, 12, 20)
        yday = today - datetime.timedelta(days=1)
        cfg = UserConfig(daily_focus_minutes=60, daily_session_target=2)
        records = [
            SessionRecord(
                phase="focus", duration_seconds=1800,
                started_at=f"{yday}T10:00:00", ended_at=f"{yday}T10:30:00",
                date=yday.isoformat(), completed=True,
            ),
            SessionRecord(
                phase="focus", duration_seconds=1800,
                started_at=f"{today}T09:00:00", ended_at=f"{today}T09:30:00",
                date=today.isoformat(), completed=True,
            ),
            SessionRecord(
                phase="focus", duration_seconds=1800,
                started_at=f"{today}T10:00:00", ended_at=f"{today}T10:30:00",
                date=today.isoformat(), completed=True,
            ),
            SessionRecord(
                phase="short_break", duration_seconds=300,
                started_at=f"{today}T09:30:00", ended_at=f"{today}T09:35:00",
                date=today.isoformat(), completed=True,
            ),
        ]
        stats = compute_focus_stats(records, cfg, today=today)
        self.assertEqual(stats.today_focus_seconds, 3600)
        self.assertEqual(stats.today_sessions, 2)
        self.assertTrue(stats.daily_goal_reached)
        self.assertEqual(stats.streak_days, 2)
        self.assertEqual(len(stats.week_days), 7)

    def test_formatting_helpers(self) -> None:
        self.assertEqual(format_countdown(1500), "25:00")
        self.assertEqual(format_countdown(65), "01:05")
        self.assertEqual(format_countdown(3661), "1:01:01")
        self.assertEqual(format_duration_short(0), "0m")
        self.assertEqual(format_duration_short(1500), "25m")
        self.assertEqual(format_duration_short(3600), "1h")
        self.assertEqual(format_duration_short(7500), "2h 05m")
        self.assertEqual(format_target_hm(180), "03:00")
        self.assertEqual(format_target_tile(0), "Off")
        self.assertEqual(format_target_tile(45), "45m")
        self.assertEqual(format_target_tile(195), "3h 15")

    def test_simulations(self) -> None:
        cfg = UserConfig()
        for mode in ("focus", "break", "long_break", "paused", "warning", "done"):
            snap, stats = build_simulation(mode, cfg)
            self.assertEqual(len(stats.week_days), 7)
            self.assertGreater(snap.total_seconds, 0)


class TestPersistenceAndSound(unittest.TestCase):
    def test_config_roundtrip(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "config.json")
            svc = ConfigService(path=path)
            svc.config.focus_minutes = 50
            svc.config.off_weekdays = ["sun"]
            svc.config.custom_day_minutes = {"fri": 120}
            svc.config.break_overlay_color = "#A78BFA"
            svc.save(notify=False)

            reloaded = ConfigService(path=path)
            self.assertEqual(reloaded.config.focus_minutes, 50)
            self.assertEqual(reloaded.config.off_weekdays, ["sun"])
            self.assertEqual(reloaded.config.custom_day_minutes["fri"], 120)
            self.assertEqual(reloaded.config.break_overlay_color, "#a78bfa")
            self.assertTrue(reloaded.config.is_off_weekday(6))
            self.assertEqual(reloaded.config.target_minutes_for_weekday(4), 120)

    def test_history_roundtrip(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "history.json")
            svc = HistoryService(path=path)
            svc.add(
                SessionRecord(
                    phase="focus",
                    duration_seconds=1500,
                    started_at="2026-12-20T10:00:00",
                    ended_at="2026-12-20T10:25:00",
                    date="2026-12-20",
                    task="push_swap",
                    completed=True,
                )
            )
            reloaded = HistoryService(path=path)
            self.assertEqual(len(reloaded.records), 1)
            self.assertEqual(reloaded.records[0].task, "push_swap")

    def test_sound_wav_synthesis(self) -> None:
        self.assertEqual(clamp_sound_volume(150), 100)
        self.assertEqual(clamp_sound_volume(-10), 0)
        self.assertEqual(build_alert_wav_bytes(0), b"")
        wav = build_alert_wav_bytes(70, kind="soft_chime")
        self.assertTrue(wav.startswith(b"RIFF"))
        self.assertGreater(len(wav), 1000)


if __name__ == "__main__":
    unittest.main()
