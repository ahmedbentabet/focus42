"""Spring physics, easing curves, and GLib frame ticker for Dynamic Island motion."""

import math
import time
from typing import Callable, Optional

try:
    import gi

    gi.require_version("GLib", "2.0")
    from gi.repository import GLib
except Exception:  # pragma: no cover - headless fallback
    GLib = None


def clamp01(t: float) -> float:
    if t <= 0.0:
        return 0.0
    if t >= 1.0:
        return 1.0
    return float(t)


def lerp(a: float, b: float, t: float) -> float:
    return a + (b - a) * t


def ease_out_cubic(t: float) -> float:
    u = 1.0 - clamp01(t)
    return 1.0 - u * u * u


def ease_in_cubic(t: float) -> float:
    u = clamp01(t)
    return u * u * u


def ease_out_quint(t: float) -> float:
    u = 1.0 - clamp01(t)
    return 1.0 - (u * u * u * u * u)


def ease_out_back(t: float, overshoot: float = 1.25) -> float:
    u = clamp01(t)
    c3 = overshoot + 1.0
    v = u - 1.0
    return 1.0 + c3 * (v * v * v) + overshoot * (v * v)


def approach_exp(current: float, target: float, speed: float, dt: float) -> float:
    factor = 1.0 - math.exp(-max(0.1, speed) * max(0.0, min(0.1, dt)))
    return current + (target - current) * factor


class FrameTicker:
    """Lightweight GLib frame driver that runs only while animations are active."""

    def __init__(
        self,
        callback: Callable[[float], bool],
        interval_ms: int = 16,
    ) -> None:
        self._callback = callback
        self._interval_ms = max(10, int(interval_ms))
        self._source_id: Optional[int] = None
        self._last_mono: float = 0.0

    @property
    def running(self) -> bool:
        return self._source_id is not None

    def start(self) -> None:
        if self._source_id is not None or GLib is None:
            return
        self._last_mono = time.monotonic()
        self._source_id = GLib.timeout_add(self._interval_ms, self._on_frame)

    def stop(self) -> None:
        if self._source_id is not None and GLib is not None:
            try:
                GLib.source_remove(self._source_id)
            except Exception:
                pass
        self._source_id = None

    def _on_frame(self) -> bool:
        now = time.monotonic()
        dt = max(0.004, min(0.06, now - self._last_mono))
        self._last_mono = now
        keep_running = False
        try:
            keep_running = bool(self._callback(dt))
        except Exception:
            keep_running = False
        if not keep_running:
            self._source_id = None
            return False
        return True
