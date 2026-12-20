"""Unified inline 4-tab Settings Panel (Timer | Goals | Alerts | General)."""

from typing import Callable, Dict, List, Optional, Tuple

import gi

gi.require_version("Gtk", "3.0")
from gi.repository import Gtk

from focus42.constants import (
    APP_NAME,
    APP_VERSION,
    OVERLAY_COLOR_SWATCHES,
    SOUND_PRESETS,
    TIMER_PRESETS,
    WEEKDAY_KEYS,
    WEEKDAY_SHORT,
)
from focus42.core.formatting import format_target_hm, format_target_tile
from focus42.models.config import UserConfig
from focus42.services.config_service import ConfigService
from focus42.ui.widgets import ColorDot


def _make_stepper(
    initial_text: str,
    on_dec: Callable[[], None],
    on_inc: Callable[[], None],
) -> Tuple[Gtk.Box, Gtk.Label]:
    box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=2)
    box.get_style_context().add_class("focus42-stepper")
    dec = Gtk.Button(label="−")
    dec.get_style_context().add_class("focus42-stepper-btn")
    dec.connect("clicked", lambda *_: on_dec())
    val = Gtk.Label(label=initial_text)
    val.get_style_context().add_class("focus42-stepper-val")
    val.set_size_request(48, -1)
    inc = Gtk.Button(label="+")
    inc.get_style_context().add_class("focus42-stepper-btn")
    inc.connect("clicked", lambda *_: on_inc())
    box.pack_start(dec, False, False, 0)
    box.pack_start(val, False, False, 0)
    box.pack_start(inc, False, False, 0)
    return (box, val)


def _switch_row(title: str, subtitle: str = "") -> Tuple[Gtk.Box, Gtk.Switch]:
    row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=10)
    col = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=1)
    lbl = Gtk.Label(label=title)
    lbl.get_style_context().add_class("focus42-field-label")
    lbl.set_xalign(0.0)
    col.pack_start(lbl, False, False, 0)
    if subtitle:
        sub = Gtk.Label(label=subtitle)
        sub.get_style_context().add_class("focus42-hint")
        sub.set_xalign(0.0)
        sub.set_line_wrap(True)
        col.pack_start(sub, False, False, 0)
    sw = Gtk.Switch()
    sw.set_valign(Gtk.Align.CENTER)
    row.pack_start(col, True, True, 0)
    row.pack_end(sw, False, False, 0)
    return (row, sw)


class SettingsPanel(Gtk.Box):
    """Inline 4-tab settings panel rendered inside the expanded Dynamic Island popup."""

    def __init__(
        self,
        config_service: ConfigService,
        on_close: Callable[[], None],
        on_reset_position: Callable[[], None],
        on_top_bar_preset: Callable[[str], None],
        on_top_bar_mode_changed: Callable[[bool], None],
        on_test_sound: Callable[[int, str], None],
        on_preview_overlay: Callable[[str, float, int, float, float], None],
        on_open_guide: Callable[[], None],
        on_clear_history: Callable[[], None],
        on_quit: Callable[[], None],
    ) -> None:
        super().__init__(orientation=Gtk.Orientation.VERTICAL, spacing=0)
        self.config_service = config_service
        self._on_close = on_close
        self._on_reset_position = on_reset_position
        self._on_top_bar_preset = on_top_bar_preset
        self._on_top_bar_mode_changed = on_top_bar_mode_changed
        self._on_test_sound = on_test_sound
        self._on_preview_overlay = on_preview_overlay
        self._on_open_guide = on_open_guide
        self._on_clear_history = on_clear_history
        self._on_quit = on_quit

        self._draft = UserConfig.from_dict(config_service.config.to_dict())
        self._active_tab = "timer"
        self._selected_day_idx = 0
        self._syncing_ui = False

        self._build_chrome()
        self._refresh_all_ui()

    def _build_chrome(self) -> None:
        # Settings header
        hdr = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=10)
        hdr.set_margin_start(15)
        hdr.set_margin_end(15)
        hdr.set_margin_top(14)
        hdr.set_margin_bottom(10)

        badge = Gtk.Label(label="F42")
        badge.get_style_context().add_class("focus42-badge")
        hdr.pack_start(badge, False, False, 0)

        col = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=1)
        t = Gtk.Label(label="Widget Settings")
        t.get_style_context().add_class("focus42-title")
        t.set_xalign(0.0)
        self._hdr_sub = Gtk.Label(label="Tune your Pomodoro cadence & alerts")
        self._hdr_sub.get_style_context().add_class("focus42-subtitle")
        self._hdr_sub.set_xalign(0.0)
        col.pack_start(t, False, False, 0)
        col.pack_start(self._hdr_sub, False, False, 0)
        hdr.pack_start(col, True, True, 0)
        self.pack_start(hdr, False, False, 0)

        # 4-Tab Bar
        tab_bar = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=2)
        tab_bar.set_homogeneous(True)
        tab_bar.get_style_context().add_class("focus42-settings-tabs")
        self._tab_btns: Dict[str, Gtk.Button] = {}
        for tab_id, label in (
            ("timer", "Timer"),
            ("goals", "Goals"),
            ("alerts", "Alerts"),
            ("general", "General"),
        ):
            btn = Gtk.Button(label=label)
            btn.get_style_context().add_class("focus42-settings-tab-btn")
            btn.connect("clicked", lambda _b, tid=tab_id: self._switch_tab(tid))
            tab_bar.pack_start(btn, True, True, 0)
            self._tab_btns[tab_id] = btn
        self.pack_start(tab_bar, False, False, 0)

        # Content stack
        self._stack = Gtk.Stack()
        self._stack.set_transition_type(Gtk.StackTransitionType.CROSSFADE)
        self._stack.set_transition_duration(150)
        self._stack.set_margin_start(14)
        self._stack.set_margin_end(14)
        self._stack.set_margin_top(12)
        self._stack.set_margin_bottom(12)

        self._stack.add_named(self._build_timer_tab(), "timer")
        self._stack.add_named(self._build_goals_tab(), "goals")
        self._stack.add_named(self._build_alerts_tab(), "alerts")
        self._stack.add_named(self._build_general_tab(), "general")
        self.pack_start(self._stack, True, True, 0)

        # Cancel / Save Footer
        footer = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        footer.get_style_context().add_class("focus42-settings-footer")
        cancel_btn = Gtk.Button(label="Cancel")
        cancel_btn.get_style_context().add_class("focus42-secondary-btn")
        cancel_btn.connect("clicked", lambda *_: self._on_cancel())
        save_btn = Gtk.Button(label="Save")
        save_btn.get_style_context().add_class("focus42-primary-btn")
        save_btn.connect("clicked", lambda *_: self._on_save())
        footer.pack_end(save_btn, False, False, 0)
        footer.pack_end(cancel_btn, False, False, 0)
        self.pack_start(footer, False, False, 0)

        self._switch_tab("timer")

    # ==================== TAB 1: TIMER ====================
    def _build_timer_tab(self) -> Gtk.Box:
        page = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10)

        # Presets
        preset_card = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        preset_card.get_style_context().add_class("focus42-section")
        h = Gtk.Label(label="PRESETS")
        h.get_style_context().add_class("focus42-section-title")
        h.set_xalign(0.0)
        preset_card.pack_start(h, False, False, 0)

        seg = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=2)
        seg.set_homogeneous(True)
        seg.get_style_context().add_class("focus42-segmented")
        self._preset_btns: Dict[str, Gtk.Button] = {}
        for pid, (plabel, *_vals) in TIMER_PRESETS.items():
            short = plabel.split()[0]
            btn = Gtk.Button(label=short)
            btn.set_tooltip_text(plabel)
            btn.get_style_context().add_class("focus42-seg-btn")
            btn.connect("clicked", lambda _b, k=pid: self._apply_preset(k))
            seg.pack_start(btn, True, True, 0)
            self._preset_btns[pid] = btn
        preset_card.pack_start(seg, False, False, 0)
        page.pack_start(preset_card, False, False, 0)

        # Durations
        dur_card = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=9)
        dur_card.get_style_context().add_class("focus42-section")
        dh = Gtk.Label(label="INTERVAL DURATIONS")
        dh.get_style_context().add_class("focus42-section-title")
        dh.set_xalign(0.0)
        dur_card.pack_start(dh, False, False, 0)

        self._focus_val = self._duration_row(
            dur_card, "Focus session", "Deep work block",
            lambda: self._step_field("focus_minutes", -5, 5, 120),
            lambda: self._step_field("focus_minutes", 5, 5, 120),
        )
        self._short_val = self._duration_row(
            dur_card, "Short break", "Quick reset between rounds",
            lambda: self._step_field("short_break_minutes", -1, 1, 30),
            lambda: self._step_field("short_break_minutes", 1, 1, 30),
        )
        self._long_val = self._duration_row(
            dur_card, "Long break", "Recharge after a full cycle",
            lambda: self._step_field("long_break_minutes", -5, 5, 60),
            lambda: self._step_field("long_break_minutes", 5, 5, 60),
        )
        self._rounds_val = self._duration_row(
            dur_card, "Rounds per cycle", "Before long break",
            lambda: self._step_field("rounds_before_long_break", -1, 2, 10),
            lambda: self._step_field("rounds_before_long_break", 1, 2, 10),
        )
        page.pack_start(dur_card, False, False, 0)

        # Flow toggles
        flow_card = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        flow_card.get_style_context().add_class("focus42-section")
        r1, self._auto_breaks_sw = _switch_row("Auto-start breaks")
        r2, self._auto_focus_sw = _switch_row("Auto-start next focus round")
        r3, self._lock_pause_sw = _switch_row("Auto-pause on screen lock (ft_lock)")
        self._auto_breaks_sw.connect("notify::active", lambda *_: self._sync_switches())
        self._auto_focus_sw.connect("notify::active", lambda *_: self._sync_switches())
        self._lock_pause_sw.connect("notify::active", lambda *_: self._sync_switches())
        flow_card.pack_start(r1, False, False, 0)
        flow_card.pack_start(r2, False, False, 0)
        flow_card.pack_start(r3, False, False, 0)
        page.pack_start(flow_card, False, False, 0)
        return page

    def _duration_row(
        self,
        parent: Gtk.Box,
        title: str,
        subtitle: str,
        on_dec: Callable[[], None],
        on_inc: Callable[[], None],
    ) -> Gtk.Label:
        row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        col = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=1)
        l = Gtk.Label(label=title)
        l.get_style_context().add_class("focus42-field-label")
        l.set_xalign(0.0)
        s = Gtk.Label(label=subtitle)
        s.get_style_context().add_class("focus42-hint")
        s.set_xalign(0.0)
        col.pack_start(l, False, False, 0)
        col.pack_start(s, False, False, 0)
        stepper, val = _make_stepper("00", on_dec, on_inc)
        row.pack_start(col, True, True, 0)
        row.pack_end(stepper, False, False, 0)
        parent.pack_start(row, False, False, 0)
        return val

    # ==================== TAB 2: GOALS ====================
    def _build_goals_tab(self) -> Gtk.Box:
        page = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10)

        daily_card = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10)
        daily_card.get_style_context().add_class("focus42-section")
        dh = Gtk.Label(label="DAILY TARGET")
        dh.get_style_context().add_class("focus42-section-title")
        dh.set_xalign(0.0)
        daily_card.pack_start(dh, False, False, 0)

        top_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        col = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=1)
        lbl = Gtk.Label(label="Default target")
        lbl.get_style_context().add_class("focus42-field-label")
        lbl.set_xalign(0.0)
        sub = Gtk.Label(label="Applies to every day without a custom value")
        sub.get_style_context().add_class("focus42-hint")
        sub.set_xalign(0.0)
        col.pack_start(lbl, False, False, 0)
        col.pack_start(sub, False, False, 0)
        stepper, self._daily_val = _make_stepper(
            "03:00",
            lambda: self._step_field("daily_focus_minutes", -15, 15, 720),
            lambda: self._step_field("daily_focus_minutes", 15, 15, 720),
        )
        top_row.pack_start(col, True, True, 0)
        top_row.pack_end(stepper, False, False, 0)
        daily_card.pack_start(top_row, False, False, 0)

        # Mon..Sun tiles
        tiles_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=5)
        tiles_row.set_homogeneous(True)
        self._day_tile_btns: List[Gtk.Button] = []
        self._day_tile_vals: List[Gtk.Label] = []
        for idx, short in enumerate(WEEKDAY_SHORT):
            btn = Gtk.Button()
            btn.get_style_context().add_class("focus42-day-tile")
            inner = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2)
            n = Gtk.Label(label=short)
            n.get_style_context().add_class("focus42-day-tile-name")
            v = Gtk.Label(label="3h 00")
            v.get_style_context().add_class("focus42-day-tile-val")
            inner.pack_start(n, False, False, 0)
            inner.pack_start(v, False, False, 0)
            btn.add(inner)
            btn.connect("clicked", lambda _b, i=idx: self._select_day(i))
            tiles_row.pack_start(btn, True, True, 0)
            self._day_tile_btns.append(btn)
            self._day_tile_vals.append(v)
        daily_card.pack_start(tiles_row, False, False, 0)

        # Selected day editor
        edit_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        edit_row.get_style_context().add_class("focus42-inset-row")
        self._edit_day_lbl = Gtk.Label(label="Mon custom")
        self._edit_day_lbl.get_style_context().add_class("focus42-field-label")
        self._edit_day_lbl.set_xalign(0.0)
        edit_stepper, self._edit_day_val = _make_stepper(
            "03:00",
            lambda: self._step_selected_day(-15),
            lambda: self._step_selected_day(15),
        )
        self._off_day_btn = Gtk.Button(label="Mark Off")
        self._off_day_btn.get_style_context().add_class("focus42-secondary-btn")
        self._off_day_btn.connect("clicked", lambda *_: self._toggle_selected_day_off())
        edit_row.pack_start(self._edit_day_lbl, True, True, 0)
        edit_row.pack_end(self._off_day_btn, False, False, 0)
        edit_row.pack_end(edit_stepper, False, False, 0)
        daily_card.pack_start(edit_row, False, False, 0)

        self._sessions_target_val = self._duration_row(
            daily_card, "Daily rounds goal", "Completed focus rounds target",
            lambda: self._step_field("daily_session_target", -1, 1, 24),
            lambda: self._step_field("daily_session_target", 1, 1, 24),
        )
        page.pack_start(daily_card, False, False, 0)

        # Summary strip
        self._goals_summary_lbl = Gtk.Label(label="7 working days · 21h / week")
        self._goals_summary_lbl.get_style_context().add_class("focus42-summary-strip")
        self._goals_summary_lbl.set_xalign(0.0)
        page.pack_start(self._goals_summary_lbl, False, False, 0)
        return page

    # ==================== TAB 3: ALERTS ====================
    def _build_alerts_tab(self) -> Gtk.Box:
        page = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10)

        notif_card = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        notif_card.get_style_context().add_class("focus42-section")
        h = Gtk.Label(label="NOTIFICATIONS & WARNING")
        h.get_style_context().add_class("focus42-section-title")
        h.set_xalign(0.0)
        notif_card.pack_start(h, False, False, 0)

        rn, self._notif_sw = _switch_row("Desktop notifications", "Alert when Focus or Break finishes")
        rw, self._warn_sw = _switch_row("Pre-end pill flash", "Pulse top-bar pill red before round ends")
        self._notif_sw.connect("notify::active", lambda *_: self._sync_switches())
        self._warn_sw.connect("notify::active", lambda *_: self._sync_switches())
        notif_card.pack_start(rn, False, False, 0)
        notif_card.pack_start(rw, False, False, 0)
        self._warn_sec_val = self._duration_row(
            notif_card, "Warning lead time", "Seconds before end to pulse",
            lambda: self._step_field("warning_flash_seconds", -10, 5, 180),
            lambda: self._step_field("warning_flash_seconds", 10, 5, 180),
        )
        page.pack_start(notif_card, False, False, 0)

        # Sound card
        sound_card = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        sound_card.get_style_context().add_class("focus42-section")
        rs, self._sound_sw = _switch_row("Alert chime sound")
        self._sound_sw.connect("notify::active", lambda *_: self._sync_switches())
        sound_card.pack_start(rs, False, False, 0)

        preset_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        self._sound_combo = Gtk.ComboBoxText()
        for sid, slabel in SOUND_PRESETS:
            self._sound_combo.append(sid, slabel)
        self._sound_combo.connect("changed", self._on_sound_preset_changed)
        test_btn = Gtk.Button(label="Test")
        test_btn.get_style_context().add_class("focus42-secondary-btn")
        test_btn.connect(
            "clicked",
            lambda *_: self._on_test_sound(self._draft.sound_volume, self._draft.sound_preset),
        )
        preset_row.pack_start(self._sound_combo, True, True, 0)
        preset_row.pack_end(test_btn, False, False, 0)
        sound_card.pack_start(preset_row, False, False, 0)

        self._vol_scale = Gtk.Scale.new_with_range(Gtk.Orientation.HORIZONTAL, 0, 100, 5)
        self._vol_scale.set_draw_value(True)
        self._vol_scale.set_value_pos(Gtk.PositionType.RIGHT)
        self._vol_scale.connect("value-changed", self._on_volume_changed)
        sound_card.pack_start(self._vol_scale, False, False, 0)
        page.pack_start(sound_card, False, False, 0)

        # Overlay card
        ov_card = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        ov_card.get_style_context().add_class("focus42-section")
        rov, self._overlay_sw = _switch_row("Break screen overlay", "Shown above fullscreen windows")
        self._overlay_sw.connect("notify::active", lambda *_: self._sync_switches())
        ov_card.pack_start(rov, False, False, 0)

        swatch_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        self._swatch_btns: Dict[str, Gtk.Button] = {}
        for hex_c, name in OVERLAY_COLOR_SWATCHES:
            b = Gtk.Button()
            b.set_tooltip_text(name)
            b.get_style_context().add_class("focus42-color-circle")
            b.add(ColorDot(hex_c, size=16))
            b.connect("clicked", lambda _b, c=hex_c: self._pick_overlay_color(c))
            swatch_row.pack_start(b, False, False, 0)
            self._swatch_btns[hex_c.lower()] = b

        prev_btn = Gtk.Button(label="Preview")
        prev_btn.get_style_context().add_class("focus42-secondary-btn")
        prev_btn.connect(
            "clicked",
            lambda *_: self._on_preview_overlay(
                self._draft.break_overlay_color,
                self._draft.break_overlay_opacity,
                self._draft.break_overlay_size_pct,
                self._draft.break_overlay_pos_x,
                self._draft.break_overlay_pos_y,
            ),
        )
        swatch_row.pack_end(prev_btn, False, False, 0)
        ov_card.pack_start(swatch_row, False, False, 0)
        page.pack_start(ov_card, False, False, 0)
        return page

    # ==================== TAB 4: GENERAL ====================
    def _build_general_tab(self) -> Gtk.Box:
        page = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10)

        disp_card = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        disp_card.get_style_context().add_class("focus42-section")
        h = Gtk.Label(label="TOP-BAR PILL & DISPLAY")
        h.get_style_context().add_class("focus42-section-title")
        h.set_xalign(0.0)
        disp_card.pack_start(h, False, False, 0)

        rm, self._topbar_sw = _switch_row("GNOME Top Bar Mode", "Disable for floating desktop pill")
        re, self._eta_sw = _switch_row("Show finish ETA in pill", "Displays → HH:MM while running")
        rp, self._phase_sw = _switch_row("Show phase label in pill", "Prefix Focus / Break before timer")
        self._topbar_sw.connect("notify::active", lambda *_: self._sync_switches())
        self._eta_sw.connect("notify::active", lambda *_: self._sync_switches())
        self._phase_sw.connect("notify::active", lambda *_: self._sync_switches())
        disp_card.pack_start(rm, False, False, 0)
        disp_card.pack_start(re, False, False, 0)
        disp_card.pack_start(rp, False, False, 0)

        pos_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        for pid, lbl in (("left", "Left"), ("center_right", "Center"), ("right", "Right")):
            b = Gtk.Button(label=lbl)
            b.get_style_context().add_class("focus42-secondary-btn")
            b.connect("clicked", lambda _b, p=pid: self._on_top_bar_preset(p))
            pos_row.pack_start(b, True, True, 0)
        reset_b = Gtk.Button(label="Reset")
        reset_b.get_style_context().add_class("focus42-secondary-btn")
        reset_b.connect("clicked", lambda *_: self._on_reset_position())
        pos_row.pack_start(reset_b, True, True, 0)
        disp_card.pack_start(pos_row, False, False, 0)
        page.pack_start(disp_card, False, False, 0)

        about_card = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        about_card.get_style_context().add_class("focus42-section")
        ah = Gtk.Label(label="ABOUT & ACTIONS")
        ah.get_style_context().add_class("focus42-section-title")
        ah.set_xalign(0.0)
        about_card.pack_start(ah, False, False, 0)

        info_lbl = Gtk.Label(label=f"{APP_NAME} v{APP_VERSION} · Standalone GTK3 Dynamic Island widget")
        info_lbl.get_style_context().add_class("focus42-hint")
        info_lbl.set_xalign(0.0)
        about_card.pack_start(info_lbl, False, False, 0)

        btn_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        guide_btn = Gtk.Button(label="Quick Guide")
        guide_btn.get_style_context().add_class("focus42-secondary-btn")
        guide_btn.connect("clicked", lambda *_: self._on_open_guide())
        clear_btn = Gtk.Button(label="Clear History")
        clear_btn.get_style_context().add_class("focus42-secondary-btn")
        clear_btn.connect("clicked", lambda *_: self._on_clear_history())
        quit_btn = Gtk.Button(label="Quit")
        quit_btn.get_style_context().add_class("focus42-danger-btn")
        quit_btn.connect("clicked", lambda *_: self._on_quit())
        btn_row.pack_start(guide_btn, True, True, 0)
        btn_row.pack_start(clear_btn, True, True, 0)
        btn_row.pack_start(quit_btn, False, False, 0)
        about_card.pack_start(btn_row, False, False, 0)
        page.pack_start(about_card, False, False, 0)
        return page

    # ==================== State Sync ====================
    def sync_from_config(self) -> None:
        self._draft = UserConfig.from_dict(self.config_service.config.to_dict())
        self._refresh_all_ui()

    def _switch_tab(self, tab_id: str) -> None:
        self._active_tab = tab_id
        for tid, btn in self._tab_btns.items():
            ctx = btn.get_style_context()
            if tid == tab_id:
                ctx.add_class("active")
            else:
                ctx.remove_class("active")
        subtitles = {
            "timer": "Tune your Pomodoro cadence & flow",
            "goals": "Pick a day only when you need to change it",
            "alerts": "Chimes, pre-end flash & break overlay",
            "general": "Top-bar placement & app actions",
        }
        self._hdr_sub.set_text(subtitles.get(tab_id, ""))
        self._stack.set_visible_child_name(tab_id)

    def _apply_preset(self, preset_id: str) -> None:
        _label, f_m, s_m, l_m, r_cnt = TIMER_PRESETS[preset_id]
        self._draft.preset = preset_id
        self._draft.focus_minutes = f_m
        self._draft.short_break_minutes = s_m
        self._draft.long_break_minutes = l_m
        self._draft.rounds_before_long_break = r_cnt
        self._refresh_all_ui()

    def _step_field(self, field: str, delta: int, lo: int, hi: int) -> None:
        cur = int(getattr(self._draft, field))
        setattr(self._draft, field, max(lo, min(hi, cur + delta)))
        if field in ("focus_minutes", "short_break_minutes", "long_break_minutes", "rounds_before_long_break"):
            self._draft.preset = "custom"
        self._refresh_all_ui()

    def _select_day(self, idx: int) -> None:
        self._selected_day_idx = idx % 7
        self._refresh_goals_ui()

    def _step_selected_day(self, delta: int) -> None:
        key = WEEKDAY_KEYS[self._selected_day_idx]
        if key in self._draft.off_weekdays:
            self._draft.off_weekdays.remove(key)
        cur = self._draft.custom_day_minutes.get(key, self._draft.daily_focus_minutes)
        self._draft.custom_day_minutes[key] = max(15, min(720, cur + delta))
        self._refresh_goals_ui()

    def _toggle_selected_day_off(self) -> None:
        key = WEEKDAY_KEYS[self._selected_day_idx]
        if key in self._draft.off_weekdays:
            self._draft.off_weekdays.remove(key)
        else:
            self._draft.off_weekdays.append(key)
        self._refresh_goals_ui()

    def _pick_overlay_color(self, hex_color: str) -> None:
        self._draft.break_overlay_color = hex_color.lower()
        self._refresh_all_ui()

    def _on_sound_preset_changed(self, combo: Gtk.ComboBoxText) -> None:
        if self._syncing_ui:
            return
        aid = combo.get_active_id()
        if aid:
            self._draft.sound_preset = aid

    def _on_volume_changed(self, scale: Gtk.Scale) -> None:
        if self._syncing_ui:
            return
        self._draft.sound_volume = int(round(scale.get_value()))

    def _sync_switches(self) -> None:
        if self._syncing_ui:
            return
        self._draft.auto_start_breaks = self._auto_breaks_sw.get_active()
        self._draft.auto_start_focus = self._auto_focus_sw.get_active()
        self._draft.auto_pause_on_lock = self._lock_pause_sw.get_active()
        self._draft.notifications_enabled = self._notif_sw.get_active()
        self._draft.warning_flash_enabled = self._warn_sw.get_active()
        self._draft.sound_enabled = self._sound_sw.get_active()
        self._draft.break_overlay_enabled = self._overlay_sw.get_active()
        self._draft.top_bar_mode = self._topbar_sw.get_active()
        self._draft.show_eta_in_pill = self._eta_sw.get_active()
        self._draft.show_phase_in_pill = self._phase_sw.get_active()

    def _refresh_all_ui(self) -> None:
        self._syncing_ui = True
        try:
            d = self._draft
            for pid, btn in self._preset_btns.items():
                ctx = btn.get_style_context()
                ctx.add_class("active") if d.preset == pid else ctx.remove_class("active")

            self._focus_val.set_text(f"{d.focus_minutes}m")
            self._short_val.set_text(f"{d.short_break_minutes}m")
            self._long_val.set_text(f"{d.long_break_minutes}m")
            self._rounds_val.set_text(f"{d.rounds_before_long_break}")
            self._auto_breaks_sw.set_active(d.auto_start_breaks)
            self._auto_focus_sw.set_active(d.auto_start_focus)
            self._lock_pause_sw.set_active(d.auto_pause_on_lock)

            self._notif_sw.set_active(d.notifications_enabled)
            self._warn_sw.set_active(d.warning_flash_enabled)
            self._warn_sec_val.set_text(f"{d.warning_flash_seconds}s")
            self._sound_sw.set_active(d.sound_enabled)
            self._sound_combo.set_active_id(d.sound_preset)
            self._vol_scale.set_value(d.sound_volume)
            self._overlay_sw.set_active(d.break_overlay_enabled)
            for hex_c, btn in self._swatch_btns.items():
                ctx = btn.get_style_context()
                ctx.add_class("active") if d.break_overlay_color.lower() == hex_c else ctx.remove_class("active")

            self._topbar_sw.set_active(d.top_bar_mode)
            self._eta_sw.set_active(d.show_eta_in_pill)
            self._phase_sw.set_active(d.show_phase_in_pill)
        finally:
            self._syncing_ui = False
        self._refresh_goals_ui()

    def _refresh_goals_ui(self) -> None:
        d = self._draft
        self._daily_val.set_text(format_target_hm(d.daily_focus_minutes))
        self._sessions_target_val.set_text(str(d.daily_session_target))

        working_days = 0
        weekly_min = 0
        for idx, btn in enumerate(self._day_tile_btns):
            key = WEEKDAY_KEYS[idx]
            is_off = key in d.off_weekdays
            mins = 0 if is_off else d.target_minutes_for_weekday(idx)
            if not is_off:
                working_days += 1
                weekly_min += mins
            self._day_tile_vals[idx].set_text(format_target_tile(mins))
            ctx = btn.get_style_context()
            ctx.add_class("selected") if idx == self._selected_day_idx else ctx.remove_class("selected")
            ctx.add_class("off") if is_off else ctx.remove_class("off")
            if key in d.custom_day_minutes and not is_off:
                ctx.add_class("custom")
            else:
                ctx.remove_class("custom")

        sel_key = WEEKDAY_KEYS[self._selected_day_idx]
        sel_off = sel_key in d.off_weekdays
        self._edit_day_lbl.set_text(f"{WEEKDAY_SHORT[self._selected_day_idx]} target")
        self._edit_day_val.set_text(
            "Off" if sel_off else format_target_hm(d.target_minutes_for_weekday(self._selected_day_idx))
        )
        self._off_day_btn.set_label("Work Day" if sel_off else "Mark Off")

        wh, wm = divmod(weekly_min, 60)
        tot_txt = f"{wh}h {wm:02d}m" if wm else f"{wh}h"
        self._goals_summary_lbl.set_text(f"{working_days} working days · {tot_txt} / week")

    def _on_cancel(self) -> None:
        self.sync_from_config()
        self._on_close()

    def _on_save(self) -> None:
        prev_top_bar = self.config_service.config.top_bar_mode
        new_cfg = UserConfig.from_dict(self._draft.to_dict())
        # Preserve live runtime state fields not edited in Settings
        new_cfg.top_bar_x = self.config_service.config.top_bar_x
        new_cfg.widget_x = self.config_service.config.widget_x
        new_cfg.widget_y = self.config_service.config.widget_y
        new_cfg.position_locked = self.config_service.config.position_locked
        new_cfg.current_task = self.config_service.config.current_task
        new_cfg.onboarding_completed = self.config_service.config.onboarding_completed
        self.config_service.config = new_cfg
        self.config_service.save(notify=True)
        self._on_close()
        if new_cfg.top_bar_mode != prev_top_bar:
            self._on_top_bar_mode_changed(new_cfg.top_bar_mode)
