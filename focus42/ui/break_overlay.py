"""Movable, translucent Dynamic Island screen overlay for Break & Ending-Soon alerts."""

import math
from typing import Optional

import cairo
import gi

gi.require_version("Gtk", "3.0")
gi.require_version("Gdk", "3.0")
from gi.repository import Gdk, GLib, Gtk

from focus42.constants import (
    DEFAULT_OVERLAY_COLOR,
    DEFAULT_OVERLAY_OPACITY,
    DEFAULT_OVERLAY_POS_X,
    DEFAULT_OVERLAY_POS_Y,
    DEFAULT_OVERLAY_SIZE_PCT,
)
from focus42.models.colors import parse_hex_color
from focus42.ui.styles import enable_rgba
from focus42.ui.widgets import rounded_rect


class BreakScreenOverlay(Gtk.Window):
    """Non-intrusive floating pill banner visible even over fullscreen windows."""

    def __init__(self) -> None:
        super().__init__(type=Gtk.WindowType.POPUP)
        self._color_hex = DEFAULT_OVERLAY_COLOR
        self._opacity = DEFAULT_OVERLAY_OPACITY
        self._size_pct = DEFAULT_OVERLAY_SIZE_PCT
        self._pos_x = DEFAULT_OVERLAY_POS_X
        self._pos_y = DEFAULT_OVERLAY_POS_Y
        self._title = "Time for a break"
        self._subtitle = "Step back, stretch, and hydrate"
        self._hide_timer_id: Optional[int] = None

        self.get_style_context().add_class("focus42-transparent")
        self.set_decorated(False)
        self.set_keep_above(True)
        self.set_skip_taskbar_hint(True)
        self.set_skip_pager_hint(True)
        self.set_accept_focus(False)
        self.set_resizable(False)
        self.stick()
        enable_rgba(self)

        self._area = Gtk.DrawingArea()
        self._area.connect("draw", self._on_draw)
        self.add(self._area)
        self.connect("realize", self._make_click_through)

    def _make_click_through(self, _widget) -> None:
        gdk_win = self.get_window()
        if gdk_win is not None:
            try:
                gdk_win.input_shape_combine_region(cairo.Region(), 0, 0)
            except Exception:
                pass

    def _compute_geometry(self):
        display = Gdk.Display.get_default()
        monitor = display.get_primary_monitor() or display.get_monitor(0)
        geo = monitor.get_geometry()
        scale = max(0.28, min(0.92, self._size_pct / 100.0))
        w = max(240, int(geo.width * 0.42 * scale) + 120)
        h = max(62, int(52 + 34 * scale))
        cx = geo.x + int(geo.width * max(0.05, min(0.95, self._pos_x)))
        cy = geo.y + int(geo.height * max(0.05, min(0.90, self._pos_y)))
        x = max(geo.x + 8, min(cx - w // 2, geo.x + geo.width - w - 8))
        y = max(geo.y + 8, min(cy - h // 2, geo.y + geo.height - h - 8))
        return (x, y, w, h)

    def show_banner(
        self,
        title: str,
        subtitle: str,
        color_hex: str = DEFAULT_OVERLAY_COLOR,
        opacity: float = DEFAULT_OVERLAY_OPACITY,
        size_pct: int = DEFAULT_OVERLAY_SIZE_PCT,
        pos_x: float = DEFAULT_OVERLAY_POS_X,
        pos_y: float = DEFAULT_OVERLAY_POS_Y,
        duration_ms: int = 3800,
    ) -> None:
        self._cancel_timer()
        self._title = title
        self._subtitle = subtitle
        self._color_hex = color_hex
        self._opacity = max(0.25, min(0.98, float(opacity)))
        self._size_pct = int(size_pct)
        self._pos_x = float(pos_x)
        self._pos_y = float(pos_y)

        x, y, w, h = self._compute_geometry()
        self._area.set_size_request(w, h)
        self.resize(w, h)
        self.move(x, y)
        self.show_all()
        self._area.queue_draw()

        if duration_ms > 0:
            self._hide_timer_id = GLib.timeout_add(duration_ms, self._on_auto_hide)

    def _on_auto_hide(self) -> bool:
        self._hide_timer_id = None
        self.hide()
        return False

    def _cancel_timer(self) -> None:
        if self._hide_timer_id is not None:
            try:
                GLib.source_remove(self._hide_timer_id)
            except Exception:
                pass
            self._hide_timer_id = None

    def cleanup(self) -> None:
        self._cancel_timer()
        self.destroy()

    def _on_draw(self, _w, ctx: cairo.Context) -> bool:
        w = float(self.get_allocated_width())
        h = float(self.get_allocated_height())
        if w <= 10 or h <= 10:
            return False
        ctx.set_antialias(cairo.ANTIALIAS_BEST)
        r, g, b = parse_hex_color(self._color_hex)

        # Obsidian pill shell with glowing accent border
        rounded_rect(ctx, 2.0, 2.0, w - 4.0, h - 4.0, (h - 4.0) / 2.0)
        ctx.set_source_rgba(0.03, 0.035, 0.05, self._opacity)
        ctx.fill_preserve()
        ctx.set_source_rgba(r, g, b, min(1.0, self._opacity + 0.08))
        ctx.set_line_width(2.0)
        ctx.stroke()

        # Left accent status dot
        dot_x = 28.0
        dot_y = h / 2.0
        ctx.set_source_rgba(r, g, b, 0.25)
        ctx.arc(dot_x, dot_y, 12.0, 0, 2.0 * math.pi)
        ctx.fill()
        ctx.set_source_rgba(r, g, b, 1.0)
        ctx.arc(dot_x, dot_y, 6.0, 0, 2.0 * math.pi)
        ctx.fill()

        # Title & subtitle
        ctx.select_font_face("Sans", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
        ctx.set_font_size(max(13.0, min(18.0, h * 0.23)))
        ctx.set_source_rgba(0.96, 0.96, 0.97, 1.0)
        ctx.move_to(52.0, h * 0.46)
        ctx.show_text(self._title)

        ctx.select_font_face("Sans", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_NORMAL)
        ctx.set_font_size(max(10.5, min(13.5, h * 0.17)))
        ctx.set_source_rgba(0.72, 0.72, 0.76, 0.95)
        ctx.move_to(52.0, h * 0.74)
        ctx.show_text(self._subtitle)
        return False
