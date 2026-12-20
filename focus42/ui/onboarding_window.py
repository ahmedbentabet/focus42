"""First-run 3-step Quick Guide matching xattendo-widget's onboarding card."""

import gi

gi.require_version("Gtk", "3.0")
gi.require_version("Gdk", "3.0")
from gi.repository import Gdk, Gtk

from focus42.constants import APP_NAME
from focus42.services.config_service import ConfigService
from focus42.ui.styles import enable_rgba

_SLIDES = (
    (
        "1. Top-Bar Pill & Controls",
        "Your live Pomodoro timer sits quietly in the GNOME top bar (or floats on desktop).",
        (
            "Left-click the pill to open the Overview & timer controls.",
            "Drag left/right to reposition it, or click the Pin icon to lock it.",
            "Right-click the pill to open inline Settings directly.",
            "Colors show your state: Cyan (Focus), Emerald (Break), Violet (Long), Amber (Paused).",
        ),
    ),
    (
        "2. Hover-Interactive Focus Cards",
        "Track your current round, daily focus goal, and weekly streak at a glance.",
        (
            "Hover any card to reveal finish ETA, remaining minutes, and weekday labels.",
            "Name your current task right inside the Overview card before hitting Start.",
            "Click the clock icon in the header anytime to inspect your 7-day history chart.",
            "Use +5m, Skip, or mode switches (Focus / Short / Long) without leaving your flow.",
        ),
    ),
    (
        "3. Smart Alerts & 42 Lock Sync",
        "Gentle nudges keep you fresh and accurate throughout long coding sessions.",
        (
            "Pre-end red pill flash warns you before a focus block or break wraps up.",
            "Optional screen overlay & synthesized chimes play when a round finishes.",
            "Auto-pause on screen lock (ft_lock) keeps your focus stats honest.",
            "Customize durations, presets, daily goals, and off days in Settings.",
        ),
    ),
)


class OnboardingWindow(Gtk.Window):
    def __init__(self, config_service: ConfigService) -> None:
        super().__init__(type=Gtk.WindowType.TOPLEVEL)
        self.config_service = config_service
        self._index = 0

        self.set_title(f"{APP_NAME} — Quick Guide")
        self.get_style_context().add_class("focus42-transparent")
        self.set_decorated(False)
        self.set_keep_above(True)
        self.set_position(Gtk.WindowPosition.CENTER)
        self.set_resizable(False)
        enable_rgba(self)
        self.connect("key-press-event", self._on_key)
        self.connect("delete-event", self._on_close)

        card = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=0)
        card.get_style_context().add_class("focus42-card")
        card.set_size_request(440, -1)
        self.add(card)

        body = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=14)
        body.get_style_context().add_class("focus42-card-body")
        card.pack_start(body, True, True, 0)

        # Header
        hdr = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=10)
        badge = Gtk.Label(label="F42")
        badge.get_style_context().add_class("focus42-badge")
        hdr.pack_start(badge, False, False, 0)
        col = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=1)
        t = Gtk.Label(label=f"{APP_NAME} Desktop Widget")
        t.get_style_context().add_class("focus42-title")
        t.set_xalign(0.0)
        self._step_lbl = Gtk.Label(label="Step 1 of 3")
        self._step_lbl.get_style_context().add_class("focus42-subtitle")
        self._step_lbl.set_xalign(0.0)
        col.pack_start(t, False, False, 0)
        col.pack_start(self._step_lbl, False, False, 0)
        hdr.pack_start(col, True, True, 0)
        body.pack_start(hdr, False, False, 0)

        # Slide panel
        panel = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10)
        panel.get_style_context().add_class("focus42-section")
        self._title_lbl = Gtk.Label()
        self._title_lbl.get_style_context().add_class("focus42-title")
        self._title_lbl.set_xalign(0.0)
        self._desc_lbl = Gtk.Label()
        self._desc_lbl.get_style_context().add_class("focus42-hint")
        self._desc_lbl.set_line_wrap(True)
        self._desc_lbl.set_xalign(0.0)
        self._bullets_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        panel.pack_start(self._title_lbl, False, False, 0)
        panel.pack_start(self._desc_lbl, False, False, 0)
        panel.pack_start(self._bullets_box, False, False, 4)
        body.pack_start(panel, True, True, 0)

        # Footer nav
        foot = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        self._skip_btn = Gtk.Button(label="Skip")
        self._skip_btn.get_style_context().add_class("focus42-secondary-btn")
        self._skip_btn.connect("clicked", self._on_finish)
        foot.pack_start(self._skip_btn, False, False, 0)

        self._dots_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        self._dots_box.set_halign(Gtk.Align.CENTER)
        self._dots_box.set_valign(Gtk.Align.CENTER)
        foot.pack_start(self._dots_box, True, True, 0)

        self._next_btn = Gtk.Button(label="Next")
        self._next_btn.get_style_context().add_class("focus42-primary-btn")
        self._next_btn.connect("clicked", self._on_next)
        foot.pack_end(self._next_btn, False, False, 0)
        body.pack_start(foot, False, False, 0)

        self._render_slide()

    def open_guide(self, start_index: int = 0) -> None:
        self._index = max(0, min(len(_SLIDES) - 1, start_index))
        self._render_slide()
        self.show_all()
        self.present()

    def _render_slide(self) -> None:
        title, desc, bullets = _SLIDES[self._index]
        self._step_lbl.set_text(f"Step {self._index + 1} of {len(_SLIDES)}")
        self._title_lbl.set_text(title)
        self._desc_lbl.set_text(desc)

        for c in self._bullets_box.get_children():
            self._bullets_box.remove(c)
        for text in bullets:
            row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
            dot = Gtk.Label(label="•")
            dot.get_style_context().add_class("focus42-bullet")
            dot.set_valign(Gtk.Align.START)
            lbl = Gtk.Label(label=text)
            lbl.get_style_context().add_class("focus42-card-meta")
            lbl.set_line_wrap(True)
            lbl.set_xalign(0.0)
            row.pack_start(dot, False, False, 0)
            row.pack_start(lbl, True, True, 0)
            self._bullets_box.pack_start(row, False, False, 0)

        for c in self._dots_box.get_children():
            self._dots_box.remove(c)
        for i in range(len(_SLIDES)):
            d = Gtk.Box()
            d.get_style_context().add_class(
                "focus42-dot-active" if i == self._index else "focus42-dot-idle"
            )
            self._dots_box.pack_start(d, False, False, 0)

        is_last = self._index == len(_SLIDES) - 1
        self._next_btn.set_label("Get Started" if is_last else "Next")
        self._skip_btn.set_label("Back" if self._index > 0 else "Skip")
        self._bullets_box.show_all()
        self._dots_box.show_all()

    def _on_next(self, _btn) -> None:
        if self._index < len(_SLIDES) - 1:
            self._index += 1
            self._render_slide()
        else:
            self._on_finish(None)

    def _on_finish(self, _btn) -> None:
        if _btn is self._skip_btn and self._index > 0:
            self._index -= 1
            self._render_slide()
            return
        self.config_service.config.onboarding_completed = True
        self.config_service.save(notify=False)
        self.hide()

    def _on_key(self, _w, event) -> bool:
        if event.keyval == Gdk.KEY_Escape:
            self._on_finish(None)
            return True
        return False

    def _on_close(self, _w, _event) -> bool:
        self.config_service.config.onboarding_completed = True
        self.config_service.save(notify=False)
        self.hide()
        return True
