"""Application constants, defaults, presets, and filesystem paths."""

import os
import sys

APP_NAME = "Focus42"
APP_TAGLINE = "Dynamic Island Focus & Pomodoro Widget"
APP_VERSION = "1.0.0"
APP_ID = "focus42"

CONFIG_DIR = os.path.expanduser("~/.config/focus42")
CONFIG_FILE = os.path.join(CONFIG_DIR, "config.json")
HISTORY_FILE = os.path.join(CONFIG_DIR, "history.json")
DATA_DIR = os.path.expanduser("~/.local/share/focus42")

_MODULE_DIR = os.path.dirname(os.path.abspath(__file__))
_REPO_ROOT = os.path.dirname(_MODULE_DIR)
_ASSETS_DIR = os.path.join(_REPO_ROOT, "assets")
if not os.path.isdir(_ASSETS_DIR) and os.path.isdir(os.path.join(DATA_DIR, "assets")):
    _ASSETS_DIR = os.path.join(DATA_DIR, "assets")

ASSETS_DIR = _ASSETS_DIR
DEFAULT_ICON_PATH = os.path.join(ASSETS_DIR, "focus42.svg")
BREAK_ICON_PATH = os.path.join(ASSETS_DIR, "focus42_break.svg")
ALERT_ICON_PATH = os.path.join(ASSETS_DIR, "focus42_alert.svg")

# Default Pomodoro durations (in minutes)
DEFAULT_FOCUS_MINUTES = 25
DEFAULT_SHORT_BREAK_MINUTES = 5
DEFAULT_LONG_BREAK_MINUTES = 15
DEFAULT_ROUNDS_BEFORE_LONG_BREAK = 4

MIN_FOCUS_MINUTES = 1
MAX_FOCUS_MINUTES = 120
MIN_BREAK_MINUTES = 1
MAX_BREAK_MINUTES = 60
MIN_ROUNDS = 2
MAX_ROUNDS = 10

# Daily goals defaults
DEFAULT_DAILY_FOCUS_MINUTES = 180  # 3h
DEFAULT_DAILY_SESSION_TARGET = 6
MIN_DAILY_FOCUS_MINUTES = 15
MAX_DAILY_FOCUS_MINUTES = 720
MIN_DAILY_SESSIONS = 1
MAX_DAILY_SESSIONS = 24

# Built-in Pomodoro presets: id -> (label, focus_m, short_m, long_m, rounds)
TIMER_PRESETS = {
    "classic": ("Classic 25/5", 25, 5, 15, 4),
    "deep": ("Deep 50/10", 50, 10, 20, 3),
    "sprint": ("Sprint 15/3", 15, 3, 10, 4),
    "flow": ("Flow 45/15", 45, 15, 30, 3),
}

# Sound alert defaults
DEFAULT_SOUND_PRESET = "soft_chime"
SOUND_PRESETS = (
    ("soft_chime", "Soft Chime"),
    ("warm_bell", "Warm Bell"),
    ("double_beep", "Double Beep"),
    ("radar_ping", "Radar Ping"),
    ("goal", "Victory Chime"),
)
DEFAULT_SOUND_VOLUME = 65
MIN_SOUND_VOLUME = 0
MAX_SOUND_VOLUME = 100

# Pre-end warning flash defaults
DEFAULT_WARNING_SECONDS = 30
MIN_WARNING_SECONDS = 5
MAX_WARNING_SECONDS = 180

# Break / End-of-session overlay defaults
DEFAULT_OVERLAY_COLOR = "#30D158"
DEFAULT_WARNING_OVERLAY_COLOR = "#FF453A"
OVERLAY_COLOR_SWATCHES = (
    ("#30D158", "Emerald"),
    ("#38BDF8", "Cyan"),
    ("#A78BFA", "Violet"),
    ("#FFD60A", "Amber"),
    ("#FF453A", "Coral"),
)
DEFAULT_OVERLAY_OPACITY = 0.88
DEFAULT_OVERLAY_SIZE_PCT = 48
DEFAULT_OVERLAY_POS_X = 0.5
DEFAULT_OVERLAY_POS_Y = 0.14

WEEKDAY_KEYS = ("mon", "tue", "wed", "thu", "fri", "sat", "sun")
WEEKDAY_SHORT = ("Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun")
WEEKDAY_FULL = (
    "Monday",
    "Tuesday",
    "Wednesday",
    "Thursday",
    "Friday",
    "Saturday",
    "Sunday",
)


def is_bundled_run() -> bool:
    """Return True when executing from a packaged .pyz archive."""
    return bool(getattr(sys, "frozen", False)) or sys.argv[0].endswith(".pyz")
