"""Pure Pomodoro timer state machine with monotonic clock drift safety."""

import datetime
import time
from typing import Callable, Optional, Tuple

from focus42.models.config import UserConfig
from focus42.models.timer import (
    SessionRecord,
    TimerPhase,
    TimerSnapshot,
    TimerStatus,
)


class PomodoroEngine:
    """Manages Focus / Short Break / Long Break transitions without GTK dependencies."""

    def __init__(
        self,
        config: UserConfig,
        on_session_recorded: Optional[Callable[[SessionRecord], None]] = None,
        on_phase_completed: Optional[Callable[[TimerPhase, TimerPhase, bool], None]] = None,
        clock_mono: Callable[[], float] = time.monotonic,
        clock_wall: Callable[[], float] = time.time,
    ) -> None:
        self._config = config
        self._on_session_recorded = on_session_recorded
        self._on_phase_completed = on_phase_completed
        self._mono = clock_mono
        self._wall = clock_wall

        self._phase: TimerPhase = TimerPhase.FOCUS
        self._status: TimerStatus = TimerStatus.IDLE
        self._round_index: int = 1
        self._total_seconds: int = self._phase_duration_seconds(TimerPhase.FOCUS)
        self._remaining_seconds: float = float(self._total_seconds)
        self._end_mono: Optional[float] = None
        self._session_started_iso: Optional[str] = None
        self._session_elapsed_committed: float = 0.0
        self._session_run_started_mono: Optional[float] = None
        self._paused_by_lock: bool = False
        self._completed_focus_today: int = 0

    def _phase_duration_seconds(self, phase: TimerPhase) -> int:
        if phase == TimerPhase.FOCUS:
            return max(60, int(self._config.focus_minutes) * 60)
        if phase == TimerPhase.SHORT_BREAK:
            return max(60, int(self._config.short_break_minutes) * 60)
        return max(60, int(self._config.long_break_minutes) * 60)

    def _now_iso(self) -> str:
        return datetime.datetime.fromtimestamp(self._wall()).isoformat(timespec="seconds")

    def _today_str(self) -> str:
        return datetime.date.fromtimestamp(self._wall()).isoformat()

    def apply_config(self, config: UserConfig) -> None:
        """Update live config; resize current idle session to match new durations."""
        self._config = config
        if self._status == TimerStatus.IDLE:
            self._total_seconds = self._phase_duration_seconds(self._phase)
            self._remaining_seconds = float(self._total_seconds)
            if self._round_index > config.rounds_before_long_break:
                self._round_index = 1

    def set_completed_focus_today(self, count: int) -> None:
        self._completed_focus_today = max(0, int(count))

    def start(self) -> None:
        if self._status == TimerStatus.RUNNING:
            return
        now_m = self._mono()
        if self._status == TimerStatus.IDLE:
            self._session_started_iso = self._now_iso()
            self._session_elapsed_committed = 0.0
        self._status = TimerStatus.RUNNING
        self._paused_by_lock = False
        self._end_mono = now_m + max(1.0, self._remaining_seconds)
        self._session_run_started_mono = now_m

    def pause(self, by_lock: bool = False) -> None:
        if self._status != TimerStatus.RUNNING:
            return
        now_m = self._mono()
        if self._end_mono is not None:
            self._remaining_seconds = max(0.0, self._end_mono - now_m)
        if self._session_run_started_mono is not None:
            self._session_elapsed_committed += max(0.0, now_m - self._session_run_started_mono)
        self._end_mono = None
        self._session_run_started_mono = None
        self._status = TimerStatus.PAUSED
        self._paused_by_lock = bool(by_lock)

    def resume_if_paused_by_lock(self) -> bool:
        if self._status == TimerStatus.PAUSED and self._paused_by_lock:
            self.start()
            return True
        return False

    def toggle_start_pause(self) -> None:
        if self._status == TimerStatus.RUNNING:
            self.pause(by_lock=False)
        else:
            self.start()

    def reset_current(self) -> None:
        self._status = TimerStatus.IDLE
        self._paused_by_lock = False
        self._end_mono = None
        self._session_run_started_mono = None
        self._session_started_iso = None
        self._session_elapsed_committed = 0.0
        self._total_seconds = self._phase_duration_seconds(self._phase)
        self._remaining_seconds = float(self._total_seconds)

    def reset_cycle(self) -> None:
        self._phase = TimerPhase.FOCUS
        self._round_index = 1
        self.reset_current()

    def extend_minutes(self, minutes: int) -> None:
        delta = int(minutes) * 60
        if delta == 0:
            return
        if self._status == TimerStatus.RUNNING and self._end_mono is not None:
            now_m = self._mono()
            rem = max(0.0, self._end_mono - now_m)
            new_rem = max(60.0, rem + delta)
            self._end_mono = now_m + new_rem
            self._remaining_seconds = new_rem
            self._total_seconds = max(self._total_seconds + delta, int(round(new_rem)))
        else:
            self._remaining_seconds = max(60.0, self._remaining_seconds + delta)
            self._total_seconds = max(60, self._total_seconds + delta)

    def switch_phase(self, phase: TimerPhase, auto_start: bool = False) -> None:
        self._phase = phase
        self.reset_current()
        if auto_start:
            self.start()

    def _compute_next_phase(self) -> Tuple[TimerPhase, int]:
        if self._phase == TimerPhase.FOCUS:
            if self._round_index >= max(1, int(self._config.rounds_before_long_break)):
                return (TimerPhase.LONG_BREAK, self._round_index)
            return (TimerPhase.SHORT_BREAK, self._round_index)
        if self._phase == TimerPhase.LONG_BREAK:
            return (TimerPhase.FOCUS, 1)
        next_round = self._round_index + 1
        if next_round > max(1, int(self._config.rounds_before_long_break)):
            next_round = 1
        return (TimerPhase.FOCUS, next_round)

    def _record_session(self, completed: bool, elapsed_seconds: int) -> None:
        if elapsed_seconds < 10 and not completed:
            return
        started = self._session_started_iso or self._now_iso()
        record = SessionRecord(
            phase=self._phase.value,
            duration_seconds=max(0, int(elapsed_seconds)),
            started_at=started,
            ended_at=self._now_iso(),
            date=self._today_str(),
            task=self._config.current_task.strip(),
            completed=completed,
        )
        if self._phase == TimerPhase.FOCUS and completed:
            self._completed_focus_today += 1
        if self._on_session_recorded is not None:
            self._on_session_recorded(record)

    def skip(self) -> Tuple[TimerPhase, TimerPhase]:
        """Skip the current phase immediately, recording partial focus if >= 10s."""
        prev_phase = self._phase
        elapsed = self._current_elapsed_seconds()
        if elapsed >= 60 and prev_phase == TimerPhase.FOCUS:
            self._record_session(completed=False, elapsed_seconds=int(round(elapsed)))
        next_phase, next_round = self._compute_next_phase()
        self._phase = next_phase
        self._round_index = next_round
        self.reset_current()
        return (prev_phase, next_phase)

    def _current_elapsed_seconds(self) -> float:
        now_m = self._mono()
        elapsed = self._session_elapsed_committed
        if self._status == TimerStatus.RUNNING and self._session_run_started_mono is not None:
            elapsed += max(0.0, now_m - self._session_run_started_mono)
        return elapsed

    def tick(self) -> Optional[Tuple[TimerPhase, TimerPhase]]:
        """Advance timer state; returns (completed_phase, next_phase) when a phase finishes."""
        if self._status != TimerStatus.RUNNING or self._end_mono is None:
            return None
        now_m = self._mono()
        rem = self._end_mono - now_m
        if rem > 0.0:
            self._remaining_seconds = rem
            return None

        # Phase finished!
        completed_phase = self._phase
        duration = max(self._total_seconds, int(round(self._current_elapsed_seconds())))
        self._record_session(completed=True, elapsed_seconds=duration)

        next_phase, next_round = self._compute_next_phase()
        self._phase = next_phase
        self._round_index = next_round
        self.reset_current()

        should_auto_start = (
            bool(self._config.auto_start_breaks)
            if next_phase.is_break
            else bool(self._config.auto_start_focus)
        )
        if should_auto_start:
            self.start()

        if self._on_phase_completed is not None:
            self._on_phase_completed(completed_phase, next_phase, should_auto_start)
        return (completed_phase, next_phase)

    def snapshot(self) -> TimerSnapshot:
        now_m = self._mono()
        rem = self._remaining_seconds
        eta_epoch: Optional[float] = None
        if self._status == TimerStatus.RUNNING and self._end_mono is not None:
            rem = max(0.0, self._end_mono - now_m)
            eta_epoch = self._wall() + rem

        warning_active = (
            self._status == TimerStatus.RUNNING
            and self._config.warning_flash_enabled
            and 0.0 < rem <= float(self._config.warning_flash_seconds)
        )
        return TimerSnapshot(
            phase=self._phase,
            status=self._status,
            remaining_seconds=rem,
            total_seconds=self._total_seconds,
            round_index=self._round_index,
            rounds_before_long_break=int(self._config.rounds_before_long_break),
            completed_focus_today=self._completed_focus_today,
            task=self._config.current_task.strip(),
            paused_by_lock=self._paused_by_lock,
            warning_active=warning_active,
            eta_epoch=eta_epoch,
        )
