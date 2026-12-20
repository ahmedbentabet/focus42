"""Always-on-top GNOME Top Bar & Floating Dynamic Island Pill Window for Focus42."""

import time
from typing import Callable, Optional, Tuple

import gi

gi.require_version("Gtk", "3.0")
gi.require_version("Gdk", "3.0")
from gi.repository import Gdk, GLib, Gtk

from focus42.constants import APP_NAME
from focus42.core.engine import PomodoroEngine
from focus42.core.formatting import format_clock_hm, format_countdown
from focus42.core.simulation import build_simulation
from focus42.core.stats import compute_focus_stats
from focus42.models.timer import FocusStats, TimerPhase, TimerSnapshot, TimerStatus
from focus42.services.config_service import ConfigService
from focus42.services.history_service import HistoryService
from focus42.services.sound_service import SoundService
from focus42.services.system_service import SystemService
from focus42.services.x11_topbar import (
    BUTTON1_MASK,
    BUTTON2_MASK,
    X11TopBarInputMonitor,
    is_x11_session,
)
from focus42.ui.break_overlay import BreakScreenOverlay
from focus42.ui.history_window import HistoryWindow
from focus42.ui.onboarding_window import OnboardingWindow
from focus42.ui.popup_window import PopupWindow
from focus42.ui.settings_panel import SettingsPanel
from focus42.ui.styles import enable_rgba
from focus42.ui.widgets import ProgressRing


class PillWindow(Gtk.Window):
    def __init__(
        self,
        config_service: ConfigService,
        history_service: HistoryService,
        system_service: SystemService,
        sound_service: SoundService,
        simulate: Optional[str] = None,
        on_top_bar_mode_changed: Optional[Callable[[bool], None]] = None,
        engine: Optional[PomodoroEngine] = None,
    ) -> None:
        self._top_bar_mode = bool(config_service.config.top_bar_mode) and is_x11_session()
        win_type = Gtk.WindowType.POPUP if self._top_bar_mode else Gtk.WindowType.TOPLEVEL
        super().__init__(type=win_type)

        self.config_service = config_service
        self.history_service = history_service
        self.system_service = system_service
        self.sound_service = sound_service
        self.simulate = simulate
        self._on_top_bar_mode_changed = on_top_bar_mode_changed
        self._cleaned_up = False
        self._hidden_by_env = False

        self.engine = engine or PomodoroEngine(
            config=config_service.config,
            on_session_recorded=self._on_session_recorded,
            on_phase_completed=self._on_phase_completed,
        )
        # Re-bind engine callbacks to this PillWindow instance
        self.engine._on_session_recorded = self._on_session_recorded
        self.engine._on_phase_completed = self._on_phase_completed
        stats0 = compute_focus_stats(self.history_service.records, self.config_service.config)
        self.engine.set_completed_focus_today(stats0.today_sessions)

        self._pos_x = 0
        self._pos_y = 0
        self._dragging = False
        self._drag_moved = False
        self._drag_start_x = 0.0
        self._drag_start_y = 0.0
        self._win_start_x = 0
        self._win_start_y = 0

        self._raw_dragging = False
        self._raw_drag_button = 0
        self._raw_drag_moved = False
        self._raw_drag_start_x = 0
        self._raw_drag_start_y = 0
        self._raw_win_start_x = 0
        self._raw_hovered = False

        self._flash_timer_id: Optional[int] = None
        self._flash_on = False
        self._tick_source_id: Optional[int] = None
        self._onboarding_timer_id: Optional[int] = None
        self._x11_monitor: Optional[X11TopBarInputMonitor] = None

        self._build_ui()
        self.config_service.subscribe(self._on_config_changed)

        self._x11_monitor = X11TopBarInputMonitor(
            on_button_press=self._on_raw_button_press,
            on_button_release=self._on_raw_button_release,
            on_motion=self._on_raw_motion,
            on_screensaver_changed=self._on_screensaver_changed,
            listen_pointer=self._top_bar_mode,
        )
        if not self._x11_monitor.start() and self._top_bar_mode:
            self._x11_monitor = None
            self.config_service.config.top_bar_mode = False
            self.config_service.save(notify=False)
            if self._on_top_bar_mode_changed:
                GLib.idle_add(self._on_top_bar_mode_changed, False)

        self.show_all()
        GLib.idle_add(self._apply_initial_position)

        self._on_tick()
        self._tick_source_id = GLib.timeout_add(500, self._on_tick)

        if not self.simulate and not self.config_service.config.onboarding_completed:
            self._onboarding_timer_id = GLib.timeout_add(500, self._maybe_show_guide)

    def _build_ui(self) -> None:
        self.get_style_context().add_class("focus42-transparent")
        self.set_title(APP_NAME)
        self.set_decorated(False)
        self.set_keep_above(True)
        self.set_skip_taskbar_hint(True)
        self.set_skip_pager_hint(True)
        self.set_accept_focus(False)
        self.set_resizable(False)
        self.stick()
        enable_rgba(self)

        eb = Gtk.EventBox()
        eb.set_visible_window(False)
        if not self._top_bar_mode:
            eb.add_events(
                Gdk.EventMask.BUTTON_PRESS_MASK
                | Gdk.EventMask.BUTTON_RELEASE_MASK
                | Gdk.EventMask.POINTER_MOTION_MASK
                | Gdk.EventMask.ENTER_NOTIFY_MASK
                | Gdk.EventMask.LEAVE_NOTIFY_MASK
            )
            eb.connect("button-press-event", self._on_button_press)
            eb.connect("button-release-event", self._on_button_release)
            eb.connect("motion-notify-event", self._on_motion)
            eb.connect("enter-notify-event", lambda *_: self._set_hover(True) or False)
            eb.connect("leave-notify-event", lambda *_: self._set_hover(False) or False)

        spacing = 6 if self._top_bar_mode else 8
        self.pill = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=spacing)
        self.pill.get_style_context().add_class("focus42-pill")
        if self._top_bar_mode:
            self.pill.get_style_context().add_class("top-bar-mode")
        eb.add(self.pill)
        self.add(eb)

        ring_size = 16 if self._top_bar_mode else 18
        self.ring = ProgressRing(size=ring_size)
        self.ring.set_valign(Gtk.Align.CENTER)
        self.pill.pack_start(self.ring, False, False, 0)

        self.phase_lbl = Gtk.Label(label="Focus")
        self.phase_lbl.get_style_context().add_class("focus42-pill-phase")
        self.phase_lbl.set_no_show_all(True)
        self.pill.pack_start(self.phase_lbl, False, False, 0)

        self.sep_lbl = Gtk.Label(label="|")
        self.sep_lbl.get_style_context().add_class("focus42-pill-sep")
        self.sep_lbl.set_no_show_all(True)
        self.pill.pack_start(self.sep_lbl, False, False, 0)

        self.time_lbl = Gtk.Label(label="25:00")
        self.time_lbl.get_style_context().add_class("focus42-pill-time")
        self.pill.pack_start(self.time_lbl, False, False, 0)

        self.eta_lbl = Gtk.Label(label="")
        self.eta_lbl.get_style_context().add_class("focus42-pill-eta")
        self.eta_lbl.set_no_show_all(True)
        self.pill.pack_start(self.eta_lbl, False, False, 0)

        # Child windows
        self.break_overlay = BreakScreenOverlay()
        self.history_win = HistoryWindow()
        self.onboarding_win = OnboardingWindow(self.config_service)
        self.settings_panel = SettingsPanel(
            config_service=self.config_service,
            on_close=lambda: self.popup_win.switch_page("overview"),
            on_reset_position=self.reset_position,
            on_top_bar_preset=self.apply_top_bar_preset,
            on_top_bar_mode_changed=self._handle_mode_changed,
            on_test_sound=lambda vol, preset: self.sound_service.play_preview(vol, kind=preset),
            on_preview_overlay=self._preview_overlay,
            on_open_guide=lambda: self.onboarding_win.open_guide(0),
            on_clear_history=self._clear_history,
            on_quit=Gtk.main_quit,
        )
        self.popup_win = PopupWindow(
            config_service=self.config_service,
            settings_panel=self.settings_panel,
            on_toggle_start=self._toggle_start,
            on_skip=self._skip_phase,
            on_reset=self._reset_timer,
            on_extend=self._extend_timer,
            on_switch_phase=self._switch_phase,
            on_task_changed=self._on_task_changed,
            on_open_history=self._open_history,
            on_pin_toggled=self._toggle_pin,
        )
        self.connect("size-allocate", self._on_size_allocate)

    def cleanup(self) -> None:
        self._cleaned_up = True
        self._stop_flash()
        for attr in ("_tick_source_id", "_onboarding_timer_id"):
            sid = getattr(self, attr, None)
            if sid is not None:
                try:
                    GLib.source_remove(sid)
                except Exception:
                    pass
                setattr(self, attr, None)
        if self._x11_monitor is not None:
            self._x11_monitor.stop()
            self._x11_monitor = None
        self.config_service.unsubscribe(self._on_config_changed)
        self.break_overlay.cleanup()
        self.onboarding_win.destroy()
        self.history_win.destroy()
        self.popup_win.destroy()
        self.destroy()

    def _maybe_show_guide(self) -> bool:
        self._onboarding_timer_id = None
        if not self.config_service.config.onboarding_completed:
            self.onboarding_win.open_guide(0)
        return False

    # ==================== Engine Actions ====================
    def _current_state(self) -> Tuple[TimerSnapshot, FocusStats]:
        if self.simulate:
            return build_simulation(self.simulate, self.config_service.config)
        snap = self.engine.snapshot()
        live_focus = (
            int(round(snap.elapsed_seconds))
            if (snap.phase == TimerPhase.FOCUS and not snap.is_idle)
            else 0
        )
        stats = compute_focus_stats(
            self.history_service.records,
            self.config_service.config,
            live_focus_elapsed_seconds=live_focus,
        )
        return (snap, stats)

    def _on_session_recorded(self, record) -> None:
        if self.simulate:
            return
        self.history_service.add(record)

    def _on_phase_completed(
        self, completed_phase: TimerPhase, next_phase: TimerPhase, auto_started: bool
    ) -> None:
        cfg = self.config_service.config
        if completed_phase == TimerPhase.FOCUS:
            title = "Focus round complete!"
            body = (
                f"Time for a {next_phase.label.lower()}."
                + (" Starting now." if auto_started else " Click to begin.")
            )
            ov_color = cfg.break_overlay_color
            snd = cfg.sound_preset
        else:
            title = f"{completed_phase.label} finished!"
            body = "Ready to lock in for another focus round?"
            ov_color = "#38BDF8"
            snd = "goal" if cfg.sound_preset == "goal" else cfg.sound_preset

        self.system_service.notify(title, body, enabled=cfg.notifications_enabled)
        self.sound_service.play_alert(cfg.sound_enabled, cfg.sound_volume, kind=snd)
        if cfg.break_overlay_enabled:
            self.break_overlay.show_banner(
                title=title,
                subtitle=body,
                color_hex=ov_color,
                opacity=cfg.break_overlay_opacity,
                size_pct=cfg.break_overlay_size_pct,
                pos_x=cfg.break_overlay_pos_x,
                pos_y=cfg.break_overlay_pos_y,
                duration_ms=4200,
            )

    def _toggle_start(self) -> None:
        if self.simulate:
            self.simulate = None
        self.engine.toggle_start_pause()
        self._on_tick()

    def _skip_phase(self) -> None:
        if self.simulate:
            self.simulate = None
        self.engine.skip()
        self._on_tick()

    def _reset_timer(self) -> None:
        if self.simulate:
            self.simulate = None
        self.engine.reset_current()
        self._on_tick()

    def _extend_timer(self, mins: int) -> None:
        if self.simulate:
            self.simulate = None
        self.engine.extend_minutes(mins)
        self._on_tick()

    def _switch_phase(self, phase: TimerPhase) -> None:
        if self.simulate:
            self.simulate = None
        self.engine.switch_phase(phase, auto_start=False)
        self._on_tick()

    def _on_task_changed(self, text: str) -> None:
        cleaned = text[:80]
        if cleaned != self.config_service.config.current_task:
            self.config_service.config.current_task = cleaned
            self.config_service.save(notify=False)

    def _open_history(self) -> None:
        _snap, stats = self._current_state()
        self.history_win.open_with_stats(stats)

    def _clear_history(self) -> None:
        self.history_service.clear()
        self.engine.set_completed_focus_today(0)
        self._on_tick()

    def _toggle_pin(self) -> None:
        self.config_service.config.position_locked = (
            not self.config_service.config.position_locked
        )
        self.config_service.save(notify=False)

    def _preview_overlay(
        self, color_hex: str, opacity: float, size_pct: int, pos_x: float, pos_y: float
    ) -> None:
        self.break_overlay.show_banner(
            title="Break time — Focus42",
            subtitle="Step away for 5 minutes and reset your eyes",
            color_hex=color_hex,
            opacity=opacity,
            size_pct=size_pct,
            pos_x=pos_x,
            pos_y=pos_y,
            duration_ms=2600,
        )

    def _on_config_changed(self, cfg) -> None:
        self.engine.apply_config(cfg)
        self._on_tick()

    def _handle_mode_changed(self, enabled: bool) -> None:
        if self._on_top_bar_mode_changed:
            GLib.idle_add(self._on_top_bar_mode_changed, enabled)

    # ==================== Hover / Flash / Tick ====================
    def _set_hover(self, hovered: bool) -> None:
        ctx = self.pill.get_style_context()
        ctx.add_class("pill-hover") if hovered else ctx.remove_class("pill-hover")

    def set_expanded(self, expanded: bool) -> None:
        ctx = self.pill.get_style_context()
        ctx.add_class("island-expanded") if expanded else ctx.remove_class("island-expanded")

    def _start_flash(self) -> None:
        if self._flash_timer_id is not None:
            return
        self._flash_on = True
        self._flash_timer_id = GLib.timeout_add(480, self._on_flash_step)

    def _stop_flash(self) -> None:
        if self._flash_timer_id is not None:
            try:
                GLib.source_remove(self._flash_timer_id)
            except Exception:
                pass
            self._flash_timer_id = None
        self._flash_on = False
        self.pill.get_style_context().remove_class("warning-flash-on")

    def _on_flash_step(self) -> bool:
        self._flash_on = not self._flash_on
        ctx = self.pill.get_style_context()
        ctx.add_class("warning-flash-on") if self._flash_on else ctx.remove_class("warning-flash-on")
        ring_state = "alert_bright" if self._flash_on else "alert"
        snap, _ = self._current_state()
        self.ring.set_state(snap.progress_fraction, ring_state, running=True)
        return True

    def _on_tick(self) -> bool:
        if self._cleaned_up:
            return False
        if not self.simulate:
            self.engine.tick()
        snap, stats = self._current_state()
        cfg = self.config_service.config

        # Pill CSS classes
        ctx = self.pill.get_style_context()
        for cls in ("phase-break", "phase-long", "state-paused", "warning-mode"):
            ctx.remove_class(cls)
        if snap.warning_active:
            ctx.add_class("warning-mode")
            self._start_flash()
        else:
            self._stop_flash()
            if snap.is_paused:
                ctx.add_class("state-paused")
            elif snap.phase == TimerPhase.SHORT_BREAK:
                ctx.add_class("phase-break")
            elif snap.phase == TimerPhase.LONG_BREAK:
                ctx.add_class("phase-long")

        # Ring & labels
        ring_st = "alert_bright" if (snap.warning_active and self._flash_on) else snap.ring_state
        self.ring.set_state(snap.progress_fraction, ring_st, running=snap.is_running)

        show_phase = cfg.show_phase_in_pill or snap.is_paused or snap.phase.is_break
        if show_phase:
            lbl = "Paused" if snap.is_paused else snap.phase.short_label
            self.phase_lbl.set_text(lbl)
            self.phase_lbl.show()
            self.sep_lbl.show()
        else:
            self.phase_lbl.hide()
            self.sep_lbl.hide()

        self.time_lbl.set_text(format_countdown(snap.remaining_seconds))

        if cfg.show_eta_in_pill and snap.is_running and snap.eta_epoch is not None:
            self.eta_lbl.set_text(f"→ {format_clock_hm(snap.eta_epoch)}")
            self.eta_lbl.show()
        else:
            self.eta_lbl.hide()

        if self.popup_win.get_visible():
            self.popup_win.update_content(snap, stats)

        self._update_env_visibility()
        return True

    # ==================== Positioning & Top-Bar Input ====================
    def _monitor_metrics(self) -> Tuple[Gdk.Rectangle, int]:
        display = Gdk.Display.get_default()
        monitor = display.get_primary_monitor() or display.get_monitor(0)
        geo = monitor.get_geometry()
        wa = monitor.get_workarea()
        raw_h = wa.y - geo.y
        panel_h = raw_h if 16 <= raw_h <= 64 else 28
        return (geo, panel_h)

    def _top_bar_y(self) -> int:
        geo, panel_h = self._monitor_metrics()
        _, h = self.get_size()
        return geo.y + max(0, (panel_h - h) // 2)

    def _move_to(self, x: int, y: int) -> None:
        self._pos_x = x
        self._pos_y = y
        self.move(x, y)

    def get_screen_rect(self) -> Tuple[int, int, int, int]:
        w, h = self.get_size()
        if self._top_bar_mode:
            return (self._pos_x, self._pos_y, w, h)
        px, py = self.get_position()
        return (px, py, w, h)

    def _clamp_position(self, x: int, y: int) -> Tuple[int, int]:
        geo, panel_h = self._monitor_metrics()
        w, h = self.get_size()
        min_x = geo.x + 4
        max_x = geo.x + geo.width - max(w, 100) - 4
        if self._top_bar_mode:
            return (max(min_x, min(x, max_x)), self._top_bar_y())
        min_y = geo.y + panel_h
        max_y = geo.y + geo.height - max(h, 28) - 4
        return (max(min_x, min(x, max_x)), max(min_y, min(y, max_y)))

    def _on_size_allocate(self, _w, _alloc) -> None:
        if not self._top_bar_mode or self._hidden_by_env:
            return
        nx, ny = self._clamp_position(self._pos_x, self._top_bar_y())
        if nx != self._pos_x or ny != self._pos_y:
            self._move_to(nx, ny)

    def _apply_initial_position(self) -> bool:
        if self._cleaned_up:
            return False
        cfg = self.config_service.config
        if self._top_bar_mode:
            if isinstance(cfg.top_bar_x, int):
                nx, ny = self._clamp_position(cfg.top_bar_x, self._top_bar_y())
                self._move_to(nx, ny)
            else:
                self.apply_top_bar_preset("right")
        else:
            if isinstance(cfg.widget_x, int) and isinstance(cfg.widget_y, int):
                nx, ny = self._clamp_position(cfg.widget_x, cfg.widget_y)
                self._move_to(nx, ny)
            else:
                self.reset_position()
        return False

    def apply_top_bar_preset(self, preset: str) -> None:
        geo, _ = self._monitor_metrics()
        if preset == "left":
            tx = geo.x + int(geo.width * 0.28)
        elif preset == "center_right":
            tx = geo.x + int(geo.width * 0.60)
        else:
            tx = geo.x + int(geo.width * 0.72)
        if self._top_bar_mode:
            nx, ny = self._clamp_position(tx, self._top_bar_y())
            self._move_to(nx, ny)
            self.config_service.config.top_bar_x = nx
        else:
            self.config_service.config.top_bar_x = tx
        self.config_service.save(notify=False)
        if self.popup_win.get_visible():
            GLib.idle_add(self.popup_win._reposition_near_anchor)

    def reset_position(self) -> None:
        if self._top_bar_mode:
            self.apply_top_bar_preset("right")
            return
        geo, panel_h = self._monitor_metrics()
        nx, ny = self._clamp_position(geo.x + geo.width - 170, geo.y + panel_h + 6)
        self._move_to(nx, ny)
        self.config_service.config.widget_x = nx
        self.config_service.config.widget_y = ny
        self.config_service.save(notify=False)

    # X11 Raw pointer handlers (for GNOME top bar)
    def _x11_to_logical(self, rx: int, ry: int) -> Tuple[int, int]:
        scale = max(1, self.get_scale_factor())
        return (rx // scale, ry // scale)

    def _hit_test(self, lx: int, ly: int) -> bool:
        if self._hidden_by_env or not self.get_visible():
            return False
        geo, panel_h = self._monitor_metrics()
        px, py, pw, ph = self.get_screen_rect()
        top_e = min(py, geo.y)
        bot_e = max(py + ph, geo.y + panel_h)
        return (px <= lx <= px + pw) and (top_e <= ly <= bot_e)

    def _on_raw_button_press(self, button: int, rx: int, ry: int) -> None:
        lx, ly = self._x11_to_logical(rx, ry)
        if self.popup_win.get_visible():
            if (
                self.popup_win.allows_outside_dismiss
                and (time.monotonic() - self.popup_win._opened_at) >= 0.20
                and not self.popup_win.contains_screen_point(lx, ly)
                and not self._hit_test(lx, ly)
            ):
                self.popup_win.animate_close()
                return
        if not self._hit_test(lx, ly):
            return
        if button in (1, 2):
            self._raw_dragging = True
            self._raw_drag_button = button
            self._raw_drag_moved = False
            self._raw_drag_start_x = lx
            self._raw_win_start_x = self._pos_x
        elif button == 3:
            snap, stats = self._current_state()
            self.popup_win.open_near(self, snap, stats, page="settings")

    def _on_raw_motion(self, rx: int, ry: int, mask: int) -> None:
        lx, ly = self._x11_to_logical(rx, ry)
        hover = self._hit_test(lx, ly)
        if hover != self._raw_hovered:
            self._raw_hovered = hover
            self._set_hover(hover)
        if not self._raw_dragging:
            return
        expected = BUTTON1_MASK if self._raw_drag_button == 1 else BUTTON2_MASK
        if (mask & expected) == 0:
            self._finish_raw_drag(self._raw_drag_button)
            return
        if self.config_service.config.position_locked:
            return
        dx = lx - self._raw_drag_start_x
        if abs(dx) > 6:
            self._raw_drag_moved = True
            if self.popup_win.get_visible():
                self.popup_win.hide()
            nx, ny = self._clamp_position(self._raw_win_start_x + dx, self._top_bar_y())
            self._move_to(nx, ny)

    def _on_raw_button_release(self, button: int, _rx: int, _ry: int) -> None:
        if self._raw_dragging and button == self._raw_drag_button:
            self._finish_raw_drag(button)

    def _finish_raw_drag(self, button: int) -> None:
        moved = self._raw_drag_moved
        self._raw_dragging = False
        self._raw_drag_button = 0
        self._raw_drag_moved = False
        if moved:
            self.config_service.config.top_bar_x = self._pos_x
            self.config_service.save(notify=False)
        elif button == 1:
            snap, stats = self._current_state()
            self.popup_win.toggle_near(self, snap, stats)

    # Floating GTK drag handlers
    def _on_button_press(self, _w, event) -> bool:
        if event.button == 1:
            self._dragging = True
            self._drag_moved = False
            self._drag_start_x = event.x_root
            self._drag_start_y = event.y_root
            self._win_start_x, self._win_start_y = self.get_position()
            return True
        if event.button == 3:
            snap, stats = self._current_state()
            self.popup_win.open_near(self, snap, stats, page="settings")
            return True
        return False

    def _on_motion(self, _w, event) -> bool:
        if not self._dragging or self.config_service.config.position_locked:
            return False
        dx = int(event.x_root - self._drag_start_x)
        dy = int(event.y_root - self._drag_start_y)
        if abs(dx) > 4 or abs(dy) > 4:
            self._drag_moved = True
            if self.popup_win.get_visible():
                self.popup_win.hide()
            nx, ny = self._clamp_position(self._win_start_x + dx, self._win_start_y + dy)
            self._move_to(nx, ny)
        return True

    def _on_button_release(self, _w, event) -> bool:
        if event.button == 1 and self._dragging:
            self._dragging = False
            if self._drag_moved:
                x, y = self.get_position()
                self.config_service.config.widget_x = x
                self.config_service.config.widget_y = y
                self.config_service.save(notify=False)
            else:
                snap, stats = self._current_state()
                self.popup_win.toggle_near(self, snap, stats)
            return True
        return False

    # Screen lock & fullscreen handling
    def _on_screensaver_changed(self, active: bool) -> None:
        if self.config_service.config.auto_pause_on_lock and not self.simulate:
            if active:
                GLib.idle_add(self._pause_for_lock)
            else:
                GLib.idle_add(self._resume_from_lock)
        GLib.idle_add(self._update_env_visibility)

    def _pause_for_lock(self) -> bool:
        if self.engine.snapshot().is_running:
            self.engine.pause(by_lock=True)
        return False

    def _resume_from_lock(self) -> bool:
        self.engine.resume_if_paused_by_lock()
        return False

    def _update_env_visibility(self) -> None:
        if not self._top_bar_mode or not self._x11_monitor:
            return
        should_hide = (
            self._x11_monitor.screensaver_active
            or self._x11_monitor.is_fullscreen_active()
        )
        if should_hide and not self._hidden_by_env:
            self._hidden_by_env = True
            self.popup_win.hide()
            self.hide()
        elif not should_hide and self._hidden_by_env:
            self._hidden_by_env = False
            self.show_all()
            nx, ny = self._clamp_position(self._pos_x, self._top_bar_y())
            self._move_to(nx, ny)
