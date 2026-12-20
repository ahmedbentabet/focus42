"""Persistent user configuration dataclass with safe JSON serialization."""

from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional

from focus42.constants import (
    DEFAULT_DAILY_FOCUS_MINUTES,
    DEFAULT_DAILY_SESSION_TARGET,
    DEFAULT_FOCUS_MINUTES,
    DEFAULT_LONG_BREAK_MINUTES,
    DEFAULT_OVERLAY_COLOR,
    DEFAULT_OVERLAY_OPACITY,
    DEFAULT_OVERLAY_POS_X,
    DEFAULT_OVERLAY_POS_Y,
    DEFAULT_OVERLAY_SIZE_PCT,
    DEFAULT_ROUNDS_BEFORE_LONG_BREAK,
    DEFAULT_SHORT_BREAK_MINUTES,
    DEFAULT_SOUND_PRESET,
    DEFAULT_SOUND_VOLUME,
    DEFAULT_WARNING_SECONDS,
    MAX_BREAK_MINUTES,
    MAX_DAILY_FOCUS_MINUTES,
    MAX_DAILY_SESSIONS,
    MAX_FOCUS_MINUTES,
    MAX_ROUNDS,
    MAX_SOUND_VOLUME,
    MAX_WARNING_SECONDS,
    MIN_BREAK_MINUTES,
    MIN_DAILY_FOCUS_MINUTES,
    MIN_DAILY_SESSIONS,
    MIN_FOCUS_MINUTES,
    MIN_ROUNDS,
    MIN_SOUND_VOLUME,
    MIN_WARNING_SECONDS,
    SOUND_PRESETS,
    WEEKDAY_KEYS,
)
from focus42.models.colors import normalize_hex_color


def _clamp_int(val: Any, default: int, lo: int, hi: int) -> int:
    try:
        if isinstance(val, bool):
            return default
        num = int(round(float(val)))
    except (TypeError, ValueError):
        return default
    return max(lo, min(hi, num))


def _clamp_float(val: Any, default: float, lo: float, hi: float) -> float:
    try:
        if isinstance(val, bool):
            return default
        num = float(val)
    except (TypeError, ValueError):
        return default
    return max(lo, min(hi, num))


@dataclass
class UserConfig:
    # Timer durations & behavior
    preset: str = "classic"
    focus_minutes: int = DEFAULT_FOCUS_MINUTES
    short_break_minutes: int = DEFAULT_SHORT_BREAK_MINUTES
    long_break_minutes: int = DEFAULT_LONG_BREAK_MINUTES
    rounds_before_long_break: int = DEFAULT_ROUNDS_BEFORE_LONG_BREAK
    auto_start_breaks: bool = False
    auto_start_focus: bool = False
    auto_pause_on_lock: bool = True
    current_task: str = ""

    # Daily goals
    daily_focus_minutes: int = DEFAULT_DAILY_FOCUS_MINUTES
    daily_session_target: int = DEFAULT_DAILY_SESSION_TARGET
    # weekday key ('mon'..'sun') -> custom target minutes (0 means off day)
    custom_day_minutes: Dict[str, int] = field(default_factory=dict)
    off_weekdays: List[str] = field(default_factory=list)

    # Pill & display settings
    top_bar_mode: bool = True
    top_bar_x: Optional[int] = None
    widget_x: Optional[int] = None
    widget_y: Optional[int] = None
    position_locked: bool = False
    show_eta_in_pill: bool = True
    show_phase_in_pill: bool = False

    # Alerts & overlays
    notifications_enabled: bool = True
    sound_enabled: bool = True
    sound_preset: str = DEFAULT_SOUND_PRESET
    sound_volume: int = DEFAULT_SOUND_VOLUME
    warning_flash_enabled: bool = True
    warning_flash_seconds: int = DEFAULT_WARNING_SECONDS
    break_overlay_enabled: bool = True
    break_overlay_color: str = DEFAULT_OVERLAY_COLOR
    break_overlay_opacity: float = DEFAULT_OVERLAY_OPACITY
    break_overlay_size_pct: int = DEFAULT_OVERLAY_SIZE_PCT
    break_overlay_pos_x: float = DEFAULT_OVERLAY_POS_X
    break_overlay_pos_y: float = DEFAULT_OVERLAY_POS_Y

    # Onboarding
    onboarding_completed: bool = False

    def target_minutes_for_weekday(self, weekday_idx: int) -> int:
        """Return target focus minutes for weekday index (0=Mon..6=Sun). 0 = off day."""
        key = WEEKDAY_KEYS[weekday_idx % 7]
        if key in self.off_weekdays:
            return 0
        if key in self.custom_day_minutes:
            return max(0, int(self.custom_day_minutes[key]))
        return self.daily_focus_minutes

    def is_off_weekday(self, weekday_idx: int) -> bool:
        key = WEEKDAY_KEYS[weekday_idx % 7]
        return key in self.off_weekdays

    def to_dict(self) -> Dict[str, Any]:
        return {
            "preset": self.preset,
            "focusMinutes": self.focus_minutes,
            "shortBreakMinutes": self.short_break_minutes,
            "longBreakMinutes": self.long_break_minutes,
            "roundsBeforeLongBreak": self.rounds_before_long_break,
            "autoStartBreaks": self.auto_start_breaks,
            "autoStartFocus": self.auto_start_focus,
            "autoPauseOnLock": self.auto_pause_on_lock,
            "currentTask": self.current_task,
            "dailyFocusMinutes": self.daily_focus_minutes,
            "dailySessionTarget": self.daily_session_target,
            "customDayMinutes": dict(self.custom_day_minutes),
            "offWeekdays": list(self.off_weekdays),
            "topBarMode": self.top_bar_mode,
            "topBarX": self.top_bar_x,
            "widgetX": self.widget_x,
            "widgetY": self.widget_y,
            "positionLocked": self.position_locked,
            "showEtaInPill": self.show_eta_in_pill,
            "showPhaseInPill": self.show_phase_in_pill,
            "notificationsEnabled": self.notifications_enabled,
            "soundEnabled": self.sound_enabled,
            "soundPreset": self.sound_preset,
            "soundVolume": self.sound_volume,
            "warningFlashEnabled": self.warning_flash_enabled,
            "warningFlashSeconds": self.warning_flash_seconds,
            "breakOverlayEnabled": self.break_overlay_enabled,
            "breakOverlayColor": self.break_overlay_color,
            "breakOverlayOpacity": self.break_overlay_opacity,
            "breakOverlaySizePct": self.break_overlay_size_pct,
            "breakOverlayPosX": self.break_overlay_pos_x,
            "breakOverlayPosY": self.break_overlay_pos_y,
            "onboardingCompleted": self.onboarding_completed,
        }

    @classmethod
    def from_dict(cls, raw: Dict[str, Any]) -> "UserConfig":
        valid_sounds = {k for k, _ in SOUND_PRESETS}
        sound_preset = str(raw.get("soundPreset", DEFAULT_SOUND_PRESET)).strip().lower()
        if sound_preset not in valid_sounds:
            sound_preset = DEFAULT_SOUND_PRESET

        custom_raw = raw.get("customDayMinutes", {})
        custom_clean: Dict[str, int] = {}
        if isinstance(custom_raw, dict):
            for k, v in custom_raw.items():
                if k in WEEKDAY_KEYS:
                    custom_clean[k] = _clamp_int(
                        v, DEFAULT_DAILY_FOCUS_MINUTES, 0, MAX_DAILY_FOCUS_MINUTES
                    )

        off_raw = raw.get("offWeekdays", [])
        off_clean = [k for k in off_raw if isinstance(k, str) and k in WEEKDAY_KEYS] if isinstance(off_raw, list) else []

        def _opt_int(key: str) -> Optional[int]:
            v = raw.get(key)
            if isinstance(v, int) and not isinstance(v, bool):
                return v
            return None

        return cls(
            preset=str(raw.get("preset", "classic")),
            focus_minutes=_clamp_int(
                raw.get("focusMinutes"), DEFAULT_FOCUS_MINUTES, MIN_FOCUS_MINUTES, MAX_FOCUS_MINUTES
            ),
            short_break_minutes=_clamp_int(
                raw.get("shortBreakMinutes"),
                DEFAULT_SHORT_BREAK_MINUTES,
                MIN_BREAK_MINUTES,
                MAX_BREAK_MINUTES,
            ),
            long_break_minutes=_clamp_int(
                raw.get("longBreakMinutes"),
                DEFAULT_LONG_BREAK_MINUTES,
                MIN_BREAK_MINUTES,
                MAX_BREAK_MINUTES,
            ),
            rounds_before_long_break=_clamp_int(
                raw.get("roundsBeforeLongBreak"),
                DEFAULT_ROUNDS_BEFORE_LONG_BREAK,
                MIN_ROUNDS,
                MAX_ROUNDS,
            ),
            auto_start_breaks=bool(raw.get("autoStartBreaks", False)),
            auto_start_focus=bool(raw.get("autoStartFocus", False)),
            auto_pause_on_lock=bool(raw.get("autoPauseOnLock", True)),
            current_task=str(raw.get("currentTask", ""))[:80],
            daily_focus_minutes=_clamp_int(
                raw.get("dailyFocusMinutes"),
                DEFAULT_DAILY_FOCUS_MINUTES,
                MIN_DAILY_FOCUS_MINUTES,
                MAX_DAILY_FOCUS_MINUTES,
            ),
            daily_session_target=_clamp_int(
                raw.get("dailySessionTarget"),
                DEFAULT_DAILY_SESSION_TARGET,
                MIN_DAILY_SESSIONS,
                MAX_DAILY_SESSIONS,
            ),
            custom_day_minutes=custom_clean,
            off_weekdays=off_clean,
            top_bar_mode=bool(raw.get("topBarMode", True)),
            top_bar_x=_opt_int("topBarX"),
            widget_x=_opt_int("widgetX"),
            widget_y=_opt_int("widgetY"),
            position_locked=bool(raw.get("positionLocked", False)),
            show_eta_in_pill=bool(raw.get("showEtaInPill", True)),
            show_phase_in_pill=bool(raw.get("showPhaseInPill", False)),
            notifications_enabled=bool(raw.get("notificationsEnabled", True)),
            sound_enabled=bool(raw.get("soundEnabled", True)),
            sound_preset=sound_preset,
            sound_volume=_clamp_int(
                raw.get("soundVolume"), DEFAULT_SOUND_VOLUME, MIN_SOUND_VOLUME, MAX_SOUND_VOLUME
            ),
            warning_flash_enabled=bool(raw.get("warningFlashEnabled", True)),
            warning_flash_seconds=_clamp_int(
                raw.get("warningFlashSeconds"),
                DEFAULT_WARNING_SECONDS,
                MIN_WARNING_SECONDS,
                MAX_WARNING_SECONDS,
            ),
            break_overlay_enabled=bool(raw.get("breakOverlayEnabled", True)),
            break_overlay_color=normalize_hex_color(
                raw.get("breakOverlayColor"), DEFAULT_OVERLAY_COLOR
            ),
            break_overlay_opacity=_clamp_float(
                raw.get("breakOverlayOpacity"), DEFAULT_OVERLAY_OPACITY, 0.25, 0.98
            ),
            break_overlay_size_pct=_clamp_int(
                raw.get("breakOverlaySizePct"), DEFAULT_OVERLAY_SIZE_PCT, 28, 92
            ),
            break_overlay_pos_x=_clamp_float(
                raw.get("breakOverlayPosX"), DEFAULT_OVERLAY_POS_X, 0.05, 0.95
            ),
            break_overlay_pos_y=_clamp_float(
                raw.get("breakOverlayPosY"), DEFAULT_OVERLAY_POS_Y, 0.05, 0.90
            ),
            onboarding_completed=bool(raw.get("onboardingCompleted", False)),
        )
