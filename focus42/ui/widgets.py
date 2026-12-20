"""Custom Cairo widgets: ProgressRing, HoverProgressBar, WeekBar, and vector icons."""

import math
from typing import List, Optional, Tuple

import cairo
import gi

gi.require_version("Gtk", "3.0")
from gi.repository import Gtk

from focus42.models.colors import parse_hex_color
from focus42.models.timer import DaySummary
from focus42.ui.animations import FrameTicker, approach_exp

_RING_COLORS = {
    "focus": (0.220, 0.741, 0.973),       # #38BDF8 Cyan
    "break": (0.188, 0.820, 0.345),       # #30D158 Emerald
    "long_break": (0.655, 0.545, 0.980),  # #A78BFA Violet
    "paused": (1.000, 0.839, 0.039),      # #FFD60A Amber
    "alert": (1.000, 0.271, 0.227),       # #FF453A Red
    "alert_bright": (1.0, 1.0, 1.0),      # #FFFFFF
    "done": (0.188, 0.820, 0.345),        # #30D158 Emerald
}


def rounded_rect(ctx: cairo.Context, x: float, y: float, w: float, h: float, r: float) -> None:
    rr = max(0.0, min(r, w / 2.0, h / 2.0))
    ctx.new_sub_path()
    ctx.arc(x + w - rr, y + rr, rr, -math.pi / 2.0, 0.0)
    ctx.arc(x + w - rr, y + h - rr, rr, 0.0, math.pi / 2.0)
    ctx.arc(x + rr, y + h - rr, rr, math.pi / 2.0, math.pi)
    ctx.arc(x + rr, y + rr, rr, math.pi, 1.5 * math.pi)
    ctx.close_path()


class ProgressRing(Gtk.DrawingArea):
    """Animated Dynamic Island circular progress ring with breathing center dot."""

    def __init__(self, size: int = 16) -> None:
        super().__init__()
        self._fraction = 0.0
        self._display_fraction = 0.0
        self._state = "focus"
        self._running = False
        self._breath_phase = 0.0
        self._ticker = FrameTicker(self._on_frame, interval_ms=33)
        self.set_size_request(size, size)
        self.connect("draw", self._on_draw)
        self.connect("map", lambda *_: self._ensure_ticker())
        self.connect("unmap", lambda *_: self._ticker.stop())
        self.connect("destroy", lambda *_: self._ticker.stop())

    def _needs_anim(self) -> bool:
        return self.get_mapped() and (
            self._running or abs(self._display_fraction - self._fraction) > 0.002
        )

    def _ensure_ticker(self) -> None:
        if self._needs_anim():
            self._ticker.start()

    def set_state(self, fraction: float, state: str, running: bool = False) -> None:
        clamped = max(0.0, min(1.0, float(fraction)))
        norm = state if state in _RING_COLORS else "focus"
        changed = (
            abs(clamped - self._fraction) >= 0.003
            or norm != self._state
            or bool(running) != self._running
        )
        self._fraction = clamped
        self._state = norm
        self._running = bool(running)
        if not self.get_mapped():
            self._display_fraction = clamped
        if changed:
            self.queue_draw()
            self._ensure_ticker()

    def _on_frame(self, dt: float) -> bool:
        self._display_fraction = approach_exp(
            self._display_fraction, self._fraction, 9.0, dt
        )
        if abs(self._display_fraction - self._fraction) < 0.002:
            self._display_fraction = self._fraction
        if self._running:
            self._breath_phase = (self._breath_phase + dt * 2.4) % (2.0 * math.pi)
        self.queue_draw()
        return self._needs_anim()

    def _on_draw(self, _w, ctx: cairo.Context) -> bool:
        w = float(self.get_allocated_width())
        h = float(self.get_allocated_height())
        dim = min(w, h)
        if dim <= 2:
            return False
        cx, cy = w / 2.0, h / 2.0
        stroke_w = max(1.8, dim * 0.13)
        radius = (dim / 2.0) - stroke_w

        ctx.set_antialias(cairo.ANTIALIAS_BEST)
        track_alpha = 0.38 if self._state == "alert_bright" else 0.18
        ctx.set_source_rgba(1.0, 1.0, 1.0, track_alpha)
        ctx.set_line_width(stroke_w)
        ctx.arc(cx, cy, radius, 0, 2.0 * math.pi)
        ctx.stroke()

        r, g, b = _RING_COLORS.get(self._state, _RING_COLORS["focus"])
        arc_frac = max(0.03, self._display_fraction)
        start_a = -math.pi / 2.0
        ctx.set_source_rgb(r, g, b)
        ctx.set_line_width(stroke_w)
        ctx.set_line_cap(cairo.LINE_CAP_ROUND)
        ctx.arc(cx, cy, radius, start_a, start_a + arc_frac * 2.0 * math.pi)
        ctx.stroke()

        dot_r = max(1.8, dim * 0.14)
        if self._running:
            breath = 0.5 + 0.5 * math.sin(self._breath_phase)
            ctx.set_source_rgba(r, g, b, 0.14 + 0.25 * breath)
            ctx.arc(cx, cy, dot_r * (1.45 + 0.45 * breath), 0, 2.0 * math.pi)
            ctx.fill()
        ctx.set_source_rgb(r, g, b)
        ctx.arc(cx, cy, dot_r, 0, 2.0 * math.pi)
        ctx.fill()
        return False


class HoverProgressBar(Gtk.DrawingArea):
    """Slim rounded progress bar with gradient fill and glowing hover tip knob."""

    def __init__(self, height: int = 14) -> None:
        super().__init__()
        self._fraction = 0.0
        self._display_fraction = 0.0
        self._accent = "focus"
        self._hovered = False
        self._hover_anim = 0.0
        self._ticker = FrameTicker(self._on_frame, interval_ms=16)
        self.set_size_request(-1, height)
        self.connect("draw", self._on_draw)
        self.connect("map", lambda *_: self._ensure_ticker())
        self.connect("unmap", lambda *_: self._ticker.stop())
        self.connect("destroy", lambda *_: self._ticker.stop())

    def _needs_anim(self) -> bool:
        target = 1.0 if self._hovered else 0.0
        return self.get_mapped() and (
            abs(self._display_fraction - self._fraction) > 0.002
            or abs(self._hover_anim - target) > 0.01
        )

    def _ensure_ticker(self) -> None:
        if self._needs_anim():
            self._ticker.start()

    def animate_from_zero(self) -> None:
        if self._fraction > 0.02:
            self._display_fraction = self._fraction * 0.22
            self.queue_draw()
            self._ensure_ticker()

    def set_state(self, fraction: float, accent: str = "focus") -> None:
        clamped = max(0.0, min(1.0, float(fraction)))
        self._fraction = clamped
        self._accent = accent
        if not self.get_mapped():
            self._display_fraction = clamped
        self.queue_draw()
        self._ensure_ticker()

    def set_hovered(self, hovered: bool) -> None:
        self._hovered = bool(hovered)
        if not self.get_mapped():
            self._hover_anim = 1.0 if self._hovered else 0.0
        self.queue_draw()
        self._ensure_ticker()

    def _on_frame(self, dt: float) -> bool:
        self._display_fraction = approach_exp(
            self._display_fraction, self._fraction, 11.0, dt
        )
        if abs(self._display_fraction - self._fraction) < 0.002:
            self._display_fraction = self._fraction
        target = 1.0 if self._hovered else 0.0
        self._hover_anim = approach_exp(self._hover_anim, target, 15.0, dt)
        if abs(self._hover_anim - target) < 0.01:
            self._hover_anim = target
        self.queue_draw()
        return self._needs_anim()

    def _palette(self) -> Tuple[Tuple[float, float, float], Tuple[float, float, float]]:
        if self._accent in ("break", "done"):
            return ((0.133, 0.690, 0.302), (0.188, 0.820, 0.345))
        if self._accent == "long_break":
            return ((0.486, 0.227, 0.929), (0.655, 0.545, 0.980))
        if self._accent == "paused":
            return ((0.961, 0.620, 0.043), (1.000, 0.839, 0.039))
        if self._accent == "alert":
            return ((0.843, 0.000, 0.082), (1.000, 0.271, 0.227))
        return ((0.039, 0.518, 1.000), (0.220, 0.741, 0.973))

    def _on_draw(self, _w, ctx: cairo.Context) -> bool:
        w = float(self.get_allocated_width())
        h = float(self.get_allocated_height())
        if w <= 8 or h <= 4:
            return False
        ctx.set_antialias(cairo.ANTIALIAS_BEST)
        bar_h = 6.0
        y = (h - bar_h) / 2.0
        r = bar_h / 2.0

        ctx.set_source_rgba(1.0, 1.0, 1.0, 0.11)
        rounded_rect(ctx, 0.0, y, w, bar_h, r)
        ctx.fill()

        s_rgb, e_rgb = self._palette()
        frac = max(0.0, min(1.0, self._display_fraction))
        if frac > 0.0:
            fw = max(bar_h, min(w, w * frac))
            grad = cairo.LinearGradient(0.0, y, fw, y)
            grad.add_color_stop_rgb(0.0, *s_rgb)
            grad.add_color_stop_rgb(1.0, *e_rgb)
            ctx.set_source(grad)
            rounded_rect(ctx, 0.0, y, fw, bar_h, r)
            ctx.fill()

        if self._hover_anim > 0.01:
            kx = max(6.0, min(w - 6.0, w * frac))
            ky = h / 2.0
            ctx.set_source_rgba(*e_rgb, 0.30 * self._hover_anim)
            ctx.arc(kx, ky, 5.5 + 1.8 * self._hover_anim, 0, 2.0 * math.pi)
            ctx.fill()
            ctx.set_source_rgba(*e_rgb, self._hover_anim)
            ctx.arc(kx, ky, 4.0 + 1.0 * self._hover_anim, 0, 2.0 * math.pi)
            ctx.fill()
            ctx.set_source_rgba(1.0, 1.0, 1.0, 0.92 * self._hover_anim)
            ctx.arc(kx, ky, 2.1 + 0.6 * self._hover_anim, 0, 2.0 * math.pi)
            ctx.fill()
        return False


class WeekSegmentsBar(Gtk.DrawingArea):
    """7-segment weekly goal bar modeled directly on xattendo-widget's counted_days_bar."""

    _DAY_LABELS = ("M", "T", "W", "T", "F", "S", "S")

    def __init__(self) -> None:
        super().__init__()
        self._days: List[DaySummary] = []
        self._hovered = False
        self.set_size_request(-1, 22)
        self.connect("draw", self._on_draw)

    def set_days(self, days: List[DaySummary]) -> None:
        self._days = list(days[:7])
        self.queue_draw()

    def set_hovered(self, hovered: bool) -> None:
        if bool(hovered) != self._hovered:
            self._hovered = bool(hovered)
            self.queue_draw()

    def _on_draw(self, _w, ctx: cairo.Context) -> bool:
        w = float(self.get_allocated_width())
        h = float(self.get_allocated_height())
        if w <= 20:
            return False
        ctx.set_antialias(cairo.ANTIALIAS_BEST)
        gap = 5.0
        seg_w = (w - gap * 6.0) / 7.0
        bar_h = 6.0
        bar_y = 2.0 if self._hovered else (h - bar_h) / 2.0

        for i in range(7):
            x = i * (seg_w + gap)
            ds = self._days[i] if i < len(self._days) else None
            rounded_rect(ctx, x, bar_y, seg_w, bar_h, 3.0)
            if ds and ds.goal_reached:
                ctx.set_source_rgb(0.220, 0.741, 0.973)  # cyan filled
                ctx.fill()
            elif ds and ds.is_today:
                ctx.set_source_rgba(0.220, 0.741, 0.973, 0.12)
                ctx.fill_preserve()
                ctx.set_source_rgb(0.220, 0.741, 0.973)
                ctx.set_line_width(1.2)
                ctx.stroke()
            elif ds and ds.focus_seconds > 0:
                ctx.set_source_rgba(0.220, 0.741, 0.973, 0.42)
                ctx.fill()
            else:
                ctx.set_source_rgba(1.0, 1.0, 1.0, 0.12)
                ctx.fill()

            if self._hovered:
                lbl = self._DAY_LABELS[i]
                ctx.select_font_face("Sans", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
                ctx.set_font_size(9.0)
                ext = ctx.text_extents(lbl)
                tx = x + (seg_w - ext.width) / 2.0 - ext.x_bearing
                ty = bar_y + bar_h + 11.0
                if ds and ds.is_today:
                    ctx.set_source_rgb(0.220, 0.741, 0.973)
                else:
                    ctx.set_source_rgba(0.63, 0.63, 0.67, 0.92)
                ctx.move_to(tx, ty)
                ctx.show_text(lbl)
        return False


class ColorDot(Gtk.DrawingArea):
    """Small circular color swatch for overlay color selection."""

    def __init__(self, hex_color: str, size: int = 16) -> None:
        super().__init__()
        self._hex = hex_color
        self.set_size_request(size, size)
        self.connect("draw", self._on_draw)

    def _on_draw(self, _w, ctx: cairo.Context) -> bool:
        w = float(self.get_allocated_width())
        h = float(self.get_allocated_height())
        r = max(2.0, min(w, h) / 2.0 - 1.0)
        ctx.set_antialias(cairo.ANTIALIAS_BEST)
        ctx.set_source_rgb(*parse_hex_color(self._hex))
        ctx.arc(w / 2.0, h / 2.0, r, 0, 2.0 * math.pi)
        ctx.fill()
        return False


class HeaderVectorIcon(Gtk.DrawingArea):
    """Crisp vector header icons: 'pin', 'reset', 'history', 'settings'."""

    def __init__(self, kind: str, size: int = 15) -> None:
        super().__init__()
        self._kind = kind
        self._active = False
        self.set_size_request(size, size)
        self.connect("draw", self._on_draw)

    def set_active(self, active: bool) -> None:
        self._active = bool(active)
        self.queue_draw()

    def _on_draw(self, _w, ctx: cairo.Context) -> bool:
        w = float(self.get_allocated_width())
        h = float(self.get_allocated_height())
        cx, cy = w / 2.0, h / 2.0
        ctx.set_antialias(cairo.ANTIALIAS_BEST)
        if self._active:
            ctx.set_source_rgb(0.220, 0.741, 0.973)
        else:
            ctx.set_source_rgba(0.83, 0.83, 0.85, 0.95)
        ctx.set_line_width(1.45)
        ctx.set_line_cap(cairo.LINE_CAP_ROUND)
        ctx.set_line_join(cairo.LINE_JOIN_ROUND)

        if self._kind == "pin":
            ctx.move_to(cx - 3.5, cy - 4.5)
            ctx.line_to(cx + 3.5, cy - 4.5)
            ctx.line_to(cx + 2.5, cy + 0.5)
            ctx.line_to(cx + 4.5, cy + 2.0)
            ctx.line_to(cx - 4.5, cy + 2.0)
            ctx.line_to(cx - 2.5, cy + 0.5)
            ctx.close_path()
            if self._active:
                ctx.fill_preserve()
            ctx.stroke()
            ctx.move_to(cx, cy + 2.0)
            ctx.line_to(cx, cy + 5.8)
            ctx.stroke()
        elif self._kind == "reset":
            ctx.arc(cx, cy, 4.6, -math.pi * 0.15, math.pi * 1.45)
            ctx.stroke()
            ctx.move_to(cx + 2.0, cy - 5.2)
            ctx.line_to(cx + 4.8, cy - 3.0)
            ctx.line_to(cx + 1.8, cy - 1.6)
            ctx.stroke()
        elif self._kind == "history":
            ctx.arc(cx, cy, 5.2, 0, 2.0 * math.pi)
            ctx.stroke()
            ctx.move_to(cx, cy - 2.8)
            ctx.line_to(cx, cy + 0.4)
            ctx.line_to(cx + 2.4, cy + 2.0)
            ctx.stroke()
        return False


class MiniWeekChart(Gtk.DrawingArea):
    """7-day focus minutes vertical bar chart for the History window."""

    _DAY_NAMES = ("Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun")

    def __init__(self) -> None:
        super().__init__()
        self._days: List[DaySummary] = []
        self.set_size_request(-1, 118)
        self.connect("draw", self._on_draw)

    def set_days(self, days: List[DaySummary]) -> None:
        self._days = list(days[:7])
        self.queue_draw()

    def _on_draw(self, _w, ctx: cairo.Context) -> bool:
        w = float(self.get_allocated_width())
        h = float(self.get_allocated_height())
        if w <= 40 or h <= 40:
            return False
        ctx.set_antialias(cairo.ANTIALIAS_BEST)
        max_sec = max(
            [d.focus_seconds for d in self._days] + [d.target_seconds for d in self._days] + [3600]
        )
        top_pad = 16.0
        bottom_pad = 22.0
        chart_h = h - top_pad - bottom_pad
        slot_w = w / 7.0
        bar_w = min(28.0, slot_w * 0.56)

        for i in range(7):
            ds = self._days[i] if i < len(self._days) else None
            cx = slot_w * i + slot_w / 2.0
            bx = cx - bar_w / 2.0

            # Background track
            ctx.set_source_rgba(1.0, 1.0, 1.0, 0.08)
            rounded_rect(ctx, bx, top_pad, bar_w, chart_h, 6.0)
            ctx.fill()

            sec = ds.focus_seconds if ds else 0
            if sec > 0:
                bh = max(6.0, (sec / max_sec) * chart_h)
                by = top_pad + chart_h - bh
                if ds and ds.goal_reached:
                    ctx.set_source_rgb(0.188, 0.820, 0.345)
                elif ds and ds.is_today:
                    ctx.set_source_rgb(0.220, 0.741, 0.973)
                else:
                    ctx.set_source_rgba(0.220, 0.741, 0.973, 0.62)
                rounded_rect(ctx, bx, by, bar_w, bh, 6.0)
                ctx.fill()

                mins = sec // 60
                val_txt = f"{mins // 60}h" if mins >= 60 else f"{mins}m"
                ctx.select_font_face("Sans", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
                ctx.set_font_size(9.5)
                ext = ctx.text_extents(val_txt)
                ctx.set_source_rgba(0.96, 0.96, 0.97, 0.92)
                ctx.move_to(cx - ext.width / 2.0 - ext.x_bearing, max(10.0, by - 4.0))
                ctx.show_text(val_txt)

            lbl = self._DAY_NAMES[i]
            ctx.select_font_face("Sans", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_NORMAL)
            ctx.set_font_size(10.0)
            ext = ctx.text_extents(lbl)
            if ds and ds.is_today:
                ctx.set_source_rgb(0.220, 0.741, 0.973)
            else:
                ctx.set_source_rgba(0.56, 0.56, 0.58, 1.0)
            ctx.move_to(cx - ext.width / 2.0 - ext.x_bearing, h - 6.0)
            ctx.show_text(lbl)
        return False
