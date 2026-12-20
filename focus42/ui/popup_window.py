"""Dynamic Island popup with hover-interactive Focus cards & inline Settings."""

import time
from typing import Callable, Dict, Optional, Tuple

import gi

gi.require_version("Gtk", "3.0")
gi.require_version("Gdk", "3.0")
from gi.repository import Gdk, GLib, Gtk

from focus42.constants import APP_NAME, APP_VERSION
from focus42.core.formatting import (
    format_clock_hm,
    format_countdown,
    format_duration_short,
    format_today_header,
)
from focus42.models.timer import FocusStats, TimerPhase, TimerSnapshot, TimerStatus
from focus42.services.config_service import ConfigService
from focus42.ui.animations import (
    FrameTicker,
    clamp01,
    ease_in_cubic,
    ease_out_back,
    ease_out_cubic,
    ease_out_quint,
    lerp,
)
from focus42.ui.settings_panel import SettingsPanel
from focus42.ui.styles import enable_rgba
from focus42.ui.widgets import HeaderVectorIcon, HoverProgressBar, WeekSegmentsBar


class PopupWindow(Gtk.Window):
    def __init__(
        self,
        config_service: ConfigService,
        settings_panel: SettingsPanel,
        on_toggle_start: Callable[[], None],
        on_skip: Callable[[], None],
        on_reset: Callable[[], None],
        on_extend: Callable[[int], None],
        on_switch_phase: Callable[[TimerPhase], None],
        on_task_changed: Callable[[str], None],
        on_open_history: Callable[[], None],
        on_pin_toggled: Callable[[], None],
    ) -> None:
        super().__init__(type=Gtk.WindowType.TOPLEVEL)
        self.config_service = config_service
        self.settings_panel = settings_panel
        self._on_toggle_start = on_toggle_start
        self._on_skip = on_skip
        self._on_reset = on_reset
        self._on_extend = on_extend
        self._on_switch_phase = on_switch_phase
        self._on_task_changed = on_task_changed
        self._on_open_history = on_open_history
        self._on_pin_toggled = on_pin_toggled

        self._anchor_window: Optional[Gtk.Window] = None
        self._active_page = "overview"
        self._opened_at = 0.0
        self._last_snap: Optional[TimerSnapshot] = None
        self._last_stats: Optional[FocusStats] = None
        self._card_hovered: Dict[str, bool] = {"session": False, "today": False, "week": False}
        self._card_boxes: Dict[str, Gtk.Box] = {}
        self._task_editing = False

        # Spring animator state
        self._anim_mode: Optional[str] = None
        self._anim_start = 0.0
        self._target_x = 0
        self._target_y = 0
        self._start_y = 0
        self._opening_below = True
        self._start_w = 360
        self._target_w = 360
        self._ticker = FrameTicker(self._on_anim_frame, interval_ms=16)

        self.get_style_context().add_class("focus42-transparent")
        self.set_decorated(False)
        self.set_keep_above(True)
        self.set_skip_taskbar_hint(True)
        self.set_skip_pager_hint(True)
        self.set_resizable(False)
        self.stick()
        enable_rgba(self)

        self.connect("key-press-event", self._on_key_press)
        self.connect("focus-out-event", self._on_focus_out)
        self.connect("destroy", lambda *_: self._ticker.stop())

        self._build_chrome()
        self._update_nav_buttons()
        self._update_pin_visual()

    @property
    def is_closing(self) -> bool:
        return self._anim_mode == "close"

    @property
    def allows_outside_dismiss(self) -> bool:
        return self._active_page != "settings"

    def _build_chrome(self) -> None:
        self.card = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=0)
        self.card.get_style_context().add_class("focus42-card")
        self.card.set_size_request(360, -1)
        self.add(self.card)

        self._stack = Gtk.Stack()
        self._stack.set_transition_type(Gtk.StackTransitionType.CROSSFADE)
        self._stack.set_transition_duration(140)
        self._stack.set_homogeneous(False)
        self._stack.add_named(self._build_overview_page(), "overview")
        self._stack.add_named(self.settings_panel, "settings")
        self.card.pack_start(self._stack, True, True, 0)

        # Bottom nav bar: Overview | Settings
        nav = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=4)
        nav.set_homogeneous(True)
        nav.get_style_context().add_class("focus42-bottom-nav")
        self._nav_overview_btn = Gtk.Button(label="Overview")
        self._nav_overview_btn.get_style_context().add_class("focus42-nav-btn")
        self._nav_overview_btn.connect("clicked", lambda *_: self.switch_page("overview"))
        self._nav_settings_btn = Gtk.Button(label="Settings")
        self._nav_settings_btn.get_style_context().add_class("focus42-nav-btn")
        self._nav_settings_btn.connect("clicked", lambda *_: self.switch_page("settings"))
        nav.pack_start(self._nav_overview_btn, True, True, 0)
        nav.pack_start(self._nav_settings_btn, True, True, 0)
        self.card.pack_end(nav, False, False, 0)

    def _build_overview_page(self) -> Gtk.Box:
        body = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10)
        body.get_style_context().add_class("focus42-card-body")

        # Header
        hdr = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=9)
        badge = Gtk.Label(label="F42")
        badge.get_style_context().add_class("focus42-badge")
        badge.set_valign(Gtk.Align.CENTER)
        hdr.pack_start(badge, False, False, 0)

        tcol = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=1)
        trow = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        title = Gtk.Label(label=APP_NAME)
        title.get_style_context().add_class("focus42-title")
        ver = Gtk.Label(label=f"v{APP_VERSION}")
        ver.get_style_context().add_class("focus42-version-tag")
        trow.pack_start(title, False, False, 0)
        trow.pack_start(ver, False, False, 0)
        self._hdr_sub = Gtk.Label(label="Pomodoro timer")
        self._hdr_sub.get_style_context().add_class("focus42-subtitle")
        self._hdr_sub.set_xalign(0.0)
        self._hdr_sub.set_ellipsize(3)
        tcol.pack_start(trow, False, False, 0)
        tcol.pack_start(self._hdr_sub, False, False, 0)
        hdr.pack_start(tcol, True, True, 0)

        self._status_pill = Gtk.Label(label="○ Ready")
        self._status_pill.get_style_context().add_class("focus42-status-pill")
        self._status_pill.set_valign(Gtk.Align.CENTER)
        hdr.pack_start(self._status_pill, False, False, 0)

        self._hist_btn = Gtk.Button()
        self._hist_btn.set_tooltip_text("History & Weekly Chart")
        self._hist_btn.get_style_context().add_class("focus42-header-icon-btn")
        self._hist_btn.add(HeaderVectorIcon("history", size=14))
        self._hist_btn.connect("clicked", lambda *_: (self.hide(), self._on_open_history()))
        self._hist_btn.set_valign(Gtk.Align.CENTER)
        hdr.pack_start(self._hist_btn, False, False, 0)

        self._pin_btn = Gtk.Button()
        self._pin_btn.get_style_context().add_class("focus42-header-icon-btn")
        self._pin_icon = HeaderVectorIcon("pin", size=14)
        self._pin_btn.add(self._pin_icon)
        self._pin_btn.connect("clicked", lambda *_: self._handle_pin_click())
        self._pin_btn.set_valign(Gtk.Align.CENTER)
        hdr.pack_start(self._pin_btn, False, False, 0)

        self._reset_btn = Gtk.Button()
        self._reset_btn.set_tooltip_text("Reset current timer")
        self._reset_btn.get_style_context().add_class("focus42-header-icon-btn")
        self._reset_btn.add(HeaderVectorIcon("reset", size=14))
        self._reset_btn.connect("clicked", lambda *_: self._on_reset())
        self._reset_btn.set_valign(Gtk.Align.CENTER)
        hdr.pack_start(self._reset_btn, False, False, 0)
        body.pack_start(hdr, False, False, 0)

        # Date & round strip
        strip = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        self._date_lbl = Gtk.Label(label=f"● {format_today_header()}")
        self._date_lbl.get_style_context().add_class("focus42-field-label")
        self._date_lbl.set_xalign(0.0)
        self._round_lbl = Gtk.Label(label="Round 1 of 4")
        self._round_lbl.get_style_context().add_class("focus42-round-pill")
        strip.pack_start(self._date_lbl, True, True, 0)
        strip.pack_end(self._round_lbl, False, False, 0)
        body.pack_start(strip, False, False, 0)

        # Card 1: Current Session Hero (hover-interactive)
        hero = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=9)
        hero.get_style_context().add_class("focus42-hero-card")
        hero.get_style_context().add_class("focus42-hover-card")
        self._card_boxes["session"] = hero

        # Mode switcher pills
        seg = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=2)
        seg.set_homogeneous(True)
        seg.get_style_context().add_class("focus42-segmented")
        self._phase_btns: Dict[TimerPhase, Gtk.Button] = {}
        for ph, label in (
            (TimerPhase.FOCUS, "Focus"),
            (TimerPhase.SHORT_BREAK, "Short Break"),
            (TimerPhase.LONG_BREAK, "Long Break"),
        ):
            b = Gtk.Button(label=label)
            b.get_style_context().add_class("focus42-seg-btn")
            b.connect("clicked", lambda _b, p=ph: self._on_switch_phase(p))
            seg.pack_start(b, True, True, 0)
            self._phase_btns[ph] = b
        hero.pack_start(seg, False, False, 0)

        # Clock & ETA row
        clock_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        self._clock_lbl = Gtk.Label(label="25:00")
        self._clock_lbl.get_style_context().add_class("focus42-hero-clock")
        self._clock_lbl.set_xalign(0.0)
        self._session_right_lbl = Gtk.Label(label="0%")
        self._session_right_lbl.get_style_context().add_class("focus42-card-meta")
        self._session_right_lbl.get_style_context().add_class("accent")
        self._session_right_lbl.set_valign(Gtk.Align.CENTER)
        clock_row.pack_start(self._clock_lbl, True, True, 0)
        clock_row.pack_end(self._session_right_lbl, False, False, 0)
        hero.pack_start(clock_row, False, False, 0)

        self._session_bar = HoverProgressBar(height=12)
        hero.pack_start(self._session_bar, False, False, 0)

        # Controls row
        ctrl_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        self._start_btn = Gtk.Button(label="Start")
        self._start_btn.get_style_context().add_class("focus42-primary-btn")
        self._start_btn.connect("clicked", lambda *_: self._on_toggle_start())
        self._plus_btn = Gtk.Button(label="+5m")
        self._plus_btn.get_style_context().add_class("focus42-secondary-btn")
        self._plus_btn.connect("clicked", lambda *_: self._on_extend(5))
        self._skip_btn = Gtk.Button(label="Skip")
        self._skip_btn.get_style_context().add_class("focus42-secondary-btn")
        self._skip_btn.connect("clicked", lambda *_: self._on_skip())
        ctrl_row.pack_start(self._start_btn, True, True, 0)
        ctrl_row.pack_start(self._plus_btn, False, False, 0)
        ctrl_row.pack_start(self._skip_btn, False, False, 0)
        hero.pack_start(ctrl_row, False, False, 0)

        # Inline task input
        self._task_entry = Gtk.Entry()
        self._task_entry.set_placeholder_text("What are you focusing on?")
        self._task_entry.get_style_context().add_class("focus42-task-entry")
        self._task_entry.set_text(self.config_service.config.current_task)
        self._task_entry.connect("changed", self._on_entry_changed)
        self._task_entry.connect("focus-in-event", lambda *_: setattr(self, "_task_editing", True) or False)
        self._task_entry.connect("focus-out-event", lambda *_: setattr(self, "_task_editing", False) or False)
        hero.pack_start(self._task_entry, False, False, 0)

        body.pack_start(self._wrap_hover("session", hero), False, False, 0)

        # Card 2: Today's Focus Goal (hover-interactive)
        today_card = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=7)
        today_card.get_style_context().add_class("focus42-hover-card")
        self._card_boxes["today"] = today_card

        today_top = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        self._today_title = Gtk.Label(label="Today's focus time")
        self._today_title.get_style_context().add_class("focus42-panel-label")
        self._today_title.set_xalign(0.0)
        self._today_pct = Gtk.Label(label="0%")
        self._today_pct.get_style_context().add_class("focus42-card-meta")
        self._today_pct.get_style_context().add_class("accent")
        today_top.pack_start(self._today_title, True, True, 0)
        today_top.pack_end(self._today_pct, False, False, 0)
        today_card.pack_start(today_top, False, False, 0)

        self._today_bar = HoverProgressBar(height=12)
        today_card.pack_start(self._today_bar, False, False, 0)

        today_bot = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        self._today_primary = Gtk.Label()
        self._today_primary.get_style_context().add_class("focus42-card-primary")
        self._today_primary.set_xalign(0.0)
        self._today_badge = Gtk.Label(label="")
        self._today_badge.set_no_show_all(True)
        today_bot.pack_start(self._today_primary, True, True, 0)
        today_bot.pack_end(self._today_badge, False, False, 0)
        today_card.pack_start(today_bot, False, False, 0)
        body.pack_start(self._wrap_hover("today", today_card), False, False, 0)

        # Card 3: Weekly Focus Streak Bar (hover-interactive)
        week_card = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
        week_card.get_style_context().add_class("focus42-hover-card")
        self._card_boxes["week"] = week_card

        week_top = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        self._week_title = Gtk.Label(label="Focus42 · this week")
        self._week_title.get_style_context().add_class("focus42-panel-label")
        self._week_title.set_xalign(0.0)
        self._week_right = Gtk.Label(label="0 of 7 days")
        self._week_right.get_style_context().add_class("focus42-card-meta")
        week_top.pack_start(self._week_title, True, True, 0)
        week_top.pack_end(self._week_right, False, False, 0)
        week_card.pack_start(week_top, False, False, 0)

        week_mid = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        self._week_big = Gtk.Label(label="0m")
        self._week_big.get_style_context().add_class("focus42-big-metric")
        self._week_big.set_xalign(0.0)
        self._week_badge = Gtk.Label(label="")
        self._week_badge.set_no_show_all(True)
        self._week_badge.set_valign(Gtk.Align.CENTER)
        week_mid.pack_start(self._week_big, True, True, 0)
        week_mid.pack_end(self._week_badge, False, False, 0)
        week_card.pack_start(week_mid, False, False, 0)

        self._week_bar = WeekSegmentsBar()
        week_card.pack_start(self._week_bar, False, False, 0)
        body.pack_start(self._wrap_hover("week", week_card), False, False, 0)
        return body

    def _wrap_hover(self, name: str, child: Gtk.Box) -> Gtk.EventBox:
        eb = Gtk.EventBox()
        eb.set_visible_window(False)
        eb.add_events(Gdk.EventMask.ENTER_NOTIFY_MASK | Gdk.EventMask.LEAVE_NOTIFY_MASK)
        eb.add(child)
        eb.connect("enter-notify-event", lambda *_: self._set_hovered(name, True) or False)
        eb.connect("leave-notify-event", self._on_card_leave, name)
        return eb

    def _on_card_leave(self, eb: Gtk.EventBox, event: Gdk.EventCrossing, name: str) -> bool:
        if event.detail == Gdk.NotifyType.INFERIOR:
            return False
        self._set_hovered(name, False)
        return False

    def _set_hovered(self, name: str, hovered: bool) -> None:
        if self._card_hovered.get(name) == hovered:
            return
        self._card_hovered[name] = hovered
        ctx = self._card_boxes[name].get_style_context()
        ctx.add_class("hovered") if hovered else ctx.remove_class("hovered")
        if name == "session":
            self._session_bar.set_hovered(hovered)
        elif name == "today":
            self._today_bar.set_hovered(hovered)
        elif name == "week":
            self._week_bar.set_hovered(hovered)
        self._render_cards()

    def _on_entry_changed(self, entry: Gtk.Entry) -> None:
        self._on_task_changed(entry.get_text())

    def _handle_pin_click(self) -> None:
        self._on_pin_toggled()
        self._update_pin_visual()

    def _update_pin_visual(self) -> None:
        pinned = self.config_service.config.position_locked
        self._pin_icon.set_active(pinned)
        self._pin_btn.set_tooltip_text("Unlock pill position" if pinned else "Pin pill position")
        ctx = self._pin_btn.get_style_context()
        ctx.add_class("pinned") if pinned else ctx.remove_class("pinned")

    def _update_nav_buttons(self) -> None:
        o_ctx = self._nav_overview_btn.get_style_context()
        s_ctx = self._nav_settings_btn.get_style_context()
        if self._active_page == "settings":
            o_ctx.remove_class("active")
            s_ctx.add_class("active")
        else:
            s_ctx.remove_class("active")
            o_ctx.add_class("active")

    def switch_page(self, page: str) -> None:
        if page == self._active_page and self.get_visible():
            return
        prev_w = 460 if self._active_page == "settings" else 360
        target_w = 460 if page == "settings" else 360
        self._active_page = page
        if page == "settings":
            self.settings_panel.sync_from_config()
            self._stack.set_visible_child_name("settings")
        else:
            self._stack.set_visible_child_name("overview")
            self._render_cards()
        self._update_nav_buttons()
        if self.get_visible() and prev_w != target_w:
            self._animate_width_morph(prev_w, target_w)
        else:
            self.card.set_size_request(target_w, -1)
            self.resize(1, 1)
            if self.get_visible() and self._anchor_window is not None:
                GLib.idle_add(self._reposition_near_anchor)

    def update_content(self, snap: TimerSnapshot, stats: FocusStats) -> None:
        self._last_snap = snap
        self._last_stats = stats
        if not self._task_editing and self._task_entry.get_text() != self.config_service.config.current_task:
            self._task_entry.set_text(self.config_service.config.current_task)
        if self._active_page == "overview":
            self._render_cards()

    def _render_cards(self) -> None:
        snap = self._last_snap
        stats = self._last_stats
        if snap is None or stats is None:
            return

        # Header subtitle & status pill
        sub = snap.task if snap.task else f"{self.config_service.config.focus_minutes}/{self.config_service.config.short_break_minutes} · {snap.completed_focus_today} rounds today"
        self._hdr_sub.set_text(sub)

        s_ctx = self._status_pill.get_style_context()
        for cls in ("status-focus", "status-break", "status-long", "status-paused"):
            s_ctx.remove_class(cls)
        if snap.status == TimerStatus.PAUSED:
            self._status_pill.set_text("● Paused")
            s_ctx.add_class("status-paused")
        elif snap.status == TimerStatus.RUNNING:
            if snap.phase == TimerPhase.SHORT_BREAK:
                self._status_pill.set_text("● Break")
                s_ctx.add_class("status-break")
            elif snap.phase == TimerPhase.LONG_BREAK:
                self._status_pill.set_text("● Long Break")
                s_ctx.add_class("status-long")
            else:
                self._status_pill.set_text("● Focus")
                s_ctx.add_class("status-focus")
        else:
            self._status_pill.set_text("○ Ready")

        # Date & round badge
        self._date_lbl.set_text(f"● {format_today_header()}")
        self._round_lbl.set_text(f"Round {snap.round_index} of {snap.rounds_before_long_break}")

        # Hero styling
        h_ctx = self._card_boxes["session"].get_style_context()
        for cls in ("phase-break", "phase-long", "state-paused", "warning-mode"):
            h_ctx.remove_class(cls)
        if snap.warning_active:
            h_ctx.add_class("warning-mode")
        elif snap.is_paused:
            h_ctx.add_class("state-paused")
        elif snap.phase == TimerPhase.SHORT_BREAK:
            h_ctx.add_class("phase-break")
        elif snap.phase == TimerPhase.LONG_BREAK:
            h_ctx.add_class("phase-long")

        for ph, btn in self._phase_btns.items():
            bctx = btn.get_style_context()
            bctx.add_class("active") if snap.phase == ph else bctx.remove_class("active")

        self._clock_lbl.set_text(format_countdown(snap.remaining_seconds))
        self._session_bar.set_state(snap.progress_fraction, accent=snap.ring_state)

        # Hover reveals ETA pill
        if self._card_hovered["session"] and snap.is_running and snap.eta_epoch:
            self._session_right_lbl.set_text(f"Done at {format_clock_hm(snap.eta_epoch)}")
        elif snap.is_running:
            self._session_right_lbl.set_text(f"● {int(snap.progress_fraction * 100)}%")
        elif snap.is_paused:
            self._session_right_lbl.set_text("Paused")
        else:
            self._session_right_lbl.set_text(snap.phase.label)

        # Start / Pause button
        sb_ctx = self._start_btn.get_style_context()
        for cls in ("running", "phase-break", "phase-long"):
            sb_ctx.remove_class(cls)
        if snap.is_running:
            self._start_btn.set_label("Pause")
            sb_ctx.add_class("running")
        else:
            self._start_btn.set_label("Resume" if snap.is_paused else f"Start {snap.phase.short_label}")
            if snap.phase == TimerPhase.SHORT_BREAK:
                sb_ctx.add_class("phase-break")
            elif snap.phase == TimerPhase.LONG_BREAK:
                sb_ctx.add_class("phase-long")

        # Card 2: Today's focus goal
        pct = int(round(stats.today_fraction * 100))
        done_today = stats.daily_goal_reached
        self._today_bar.set_state(stats.today_fraction, accent=("done" if done_today else "focus"))
        if self._card_hovered["today"]:
            rem_s = stats.today_remaining_seconds
            self._today_pct.set_text(f"● {stats.today_sessions} / {stats.today_session_target} rounds")
            if done_today:
                self._today_primary.set_markup(f"<b>Goal reached</b> · +{format_duration_short(stats.today_focus_seconds - stats.today_target_seconds)}")
                self._set_badge(self._today_badge, "Done ✓", "focus42-hover-badge-green")
            elif stats.today_is_off_day:
                self._today_primary.set_markup("<b>Rest day</b>")
                self._set_badge(self._today_badge, "Off Day", "focus42-hover-badge-amber")
            else:
                self._today_primary.set_markup(f"<b>{format_duration_short(rem_s)}</b> left today")
                if snap.is_running and snap.phase == TimerPhase.FOCUS:
                    eta = time.time() + rem_s
                    self._set_badge(self._today_badge, f"Done at {format_clock_hm(eta)}", "focus42-hover-badge-green")
                else:
                    self._set_badge(self._today_badge, f"{stats.streak_days}d streak", "focus42-hover-badge-blue")
        else:
            self._today_pct.set_text(f"{pct}%")
            if stats.today_is_off_day:
                self._today_primary.set_markup(f"<b>{format_duration_short(stats.today_focus_seconds)}</b> · off day")
            else:
                self._today_primary.set_markup(
                    f"<b>{format_duration_short(stats.today_focus_seconds)}</b> of {format_duration_short(stats.today_target_seconds)}"
                )
            self._today_badge.hide()

        # Card 3: Weekly focus summary
        self._week_bar.set_days(stats.week_days)
        self._week_big.set_text(format_duration_short(stats.week_focus_seconds))
        self._week_right.set_text(f"{stats.week_days_hit} of 7 days")
        if self._card_hovered["week"]:
            self._set_badge(
                self._week_badge,
                f"{stats.week_sessions} rounds · {stats.streak_days}d streak",
                "focus42-hover-badge-blue",
            )
        else:
            self._week_badge.hide()

    @staticmethod
    def _set_badge(lbl: Gtk.Label, text: str, css_class: str) -> None:
        ctx = lbl.get_style_context()
        for c in (
            "focus42-hover-badge-green",
            "focus42-hover-badge-blue",
            "focus42-hover-badge-violet",
            "focus42-hover-badge-amber",
        ):
            ctx.remove_class(c)
        ctx.add_class(css_class)
        lbl.set_text(text)
        lbl.show()

    # ==================== Positioning & Spring Animations ====================
    def contains_screen_point(self, lx: int, ly: int) -> bool:
        if not self.get_visible():
            return False
        gdk_win = self.get_window()
        if gdk_win is not None:
            rect = gdk_win.get_frame_extents()
            return (rect.x <= lx <= rect.x + rect.width) and (rect.y <= ly <= rect.y + rect.height)
        px, py = self.get_position()
        pw, ph = self.get_size()
        return (px <= lx <= px + pw) and (py <= ly <= py + ph)

    def position_near(self, anchor_window: Gtk.Window) -> Tuple[int, int, bool]:
        display = Gdk.Display.get_default()
        monitor = display.get_primary_monitor() or display.get_monitor(0)
        geo = monitor.get_geometry()
        wa = monitor.get_workarea()
        panel_bottom = wa.y if wa.y > geo.y else geo.y + 28
        if hasattr(anchor_window, "get_screen_rect"):
            px, py, pw, ph = anchor_window.get_screen_rect()
        else:
            px, py = anchor_window.get_position()
            pw, ph = anchor_window.get_size()
        _min, nat = self.get_preferred_size()
        cur_w, cur_h = self.get_size()
        mw = max(cur_w, nat.width) if self._active_page == "settings" else max(360, nat.width)
        mh = max(cur_h, nat.height)

        tx = max(geo.x + 8, min(px + (pw - mw) // 2, geo.x + geo.width - mw - 8))
        ty = max(panel_bottom + 2, py + ph + 2)
        below = True
        if ty + mh > geo.y + geo.height - 8:
            ty = max(panel_bottom + 2, py - mh - 2)
            below = False
        self.move(tx, ty)
        return (tx, ty, below)

    def _reposition_near_anchor(self) -> bool:
        if self.get_visible() and self._anchor_window is not None:
            self.position_near(self._anchor_window)
        return False

    def _set_opacity(self, val: float) -> None:
        try:
            Gtk.Widget.set_opacity(self, max(0.0, min(1.0, float(val))))
        except Exception:
            pass

    def _animate_open(self, tx: int, ty: int, below: bool) -> None:
        self._ticker.stop()
        self._anim_mode = "open"
        self._anim_start = time.monotonic()
        self._target_x, self._target_y = int(tx), int(ty)
        self._opening_below = bool(below)
        self._start_y = self._target_y + (-14 if below else 14)
        self.move(self._target_x, self._start_y)
        self._set_opacity(0.08)
        self._ticker.start()

    def animate_close(self) -> None:
        if not self.get_visible() or self._anim_mode == "close":
            return
        self._ticker.stop()
        self._anim_mode = "close"
        self._anim_start = time.monotonic()
        cx, cy = self.get_position()
        self._target_x = int(cx)
        self._start_y = int(cy)
        self._target_y = self._start_y + (-10 if self._opening_below else 10)
        if self._anchor_window and hasattr(self._anchor_window, "set_expanded"):
            self._anchor_window.set_expanded(False)
        self._ticker.start()

    def _animate_width_morph(self, start_w: int, target_w: int) -> None:
        self._ticker.stop()
        self._anim_mode = "morph"
        self._anim_start = time.monotonic()
        self._start_w = int(start_w)
        self._target_w = int(target_w)
        self._ticker.start()

    def _on_anim_frame(self, _dt: float) -> bool:
        elapsed = time.monotonic() - self._anim_start
        if self._anim_mode == "open":
            p = clamp01(elapsed / 0.22)
            cy = int(round(lerp(self._start_y, self._target_y, ease_out_back(p, 1.2))))
            self.move(self._target_x, cy)
            self._set_opacity(ease_out_cubic(min(1.0, p * 1.45)))
            if p >= 1.0:
                self.move(self._target_x, self._target_y)
                self._set_opacity(1.0)
                self._anim_mode = None
                return False
            return True
        if self._anim_mode == "close":
            p = clamp01(elapsed / 0.14)
            e = ease_in_cubic(p)
            cy = int(round(lerp(self._start_y, self._target_y, e)))
            self.move(self._target_x, cy)
            self._set_opacity(max(0.0, 1.0 - e))
            if p >= 1.0:
                self._anim_mode = None
                self.hide()
                return False
            return True
        if self._anim_mode == "morph":
            p = clamp01(elapsed / 0.18)
            cw = int(round(lerp(self._start_w, self._target_w, ease_out_quint(p))))
            self.card.set_size_request(cw, -1)
            self.resize(1, 1)
            if self._anchor_window is not None:
                self.position_near(self._anchor_window)
            if p >= 1.0:
                self.card.set_size_request(self._target_w, -1)
                self.resize(1, 1)
                if self._anchor_window is not None:
                    GLib.idle_add(self._reposition_near_anchor)
                self._anim_mode = None
                return False
            return True
        return False

    def open_near(
        self,
        anchor_window: Gtk.Window,
        snap: TimerSnapshot,
        stats: FocusStats,
        page: str = "overview",
    ) -> None:
        self._anchor_window = anchor_window
        self._opened_at = time.monotonic()
        self.update_content(snap, stats)
        self._update_pin_visual()
        target_w = 460 if page == "settings" else 360
        self._active_page = page
        if page == "settings":
            self.settings_panel.sync_from_config()
        self._stack.set_visible_child_name(page)
        self.card.set_size_request(target_w, -1)
        self._update_nav_buttons()
        self.show_all()
        if page == "overview":
            self._render_cards()
        self.resize(1, 1)
        tx, ty, below = self.position_near(anchor_window)
        if hasattr(anchor_window, "set_expanded"):
            anchor_window.set_expanded(True)
        self._animate_open(tx, ty, below)
        self.present()
        if page == "overview":
            self._session_bar.animate_from_zero()
            self._today_bar.animate_from_zero()

    def toggle_near(
        self, anchor_window: Gtk.Window, snap: TimerSnapshot, stats: FocusStats
    ) -> None:
        if self.get_visible() and not self.is_closing:
            self.animate_close()
            return
        self.open_near(anchor_window, snap, stats, page="overview")

    def hide(self) -> None:
        self._ticker.stop()
        self._anim_mode = None
        self._set_opacity(1.0)
        if self._anchor_window and hasattr(self._anchor_window, "set_expanded"):
            self._anchor_window.set_expanded(False)
        super().hide()

    def _on_key_press(self, _w, event) -> bool:
        if event.keyval == Gdk.KEY_Escape:
            self.animate_close()
            return True
        if event.keyval == Gdk.KEY_space and not self._task_editing and self._active_page == "overview":
            self._on_toggle_start()
            return True
        return False

    def _on_focus_out(self, _w, _event) -> bool:
        if not self.get_visible() or (time.monotonic() - self._opened_at) < 0.16:
            return False
        if not self.allows_outside_dismiss or self._task_editing:
            return False
        self.hide()
        return False
