"""Focus42 History window with 7-day bar chart and today's session log."""

import datetime

import gi

gi.require_version("Gtk", "3.0")
gi.require_version("Gdk", "3.0")
from gi.repository import Gdk, Gtk

from focus42.core.formatting import format_duration_short
from focus42.models.timer import FocusStats
from focus42.ui.styles import enable_rgba
from focus42.ui.widgets import MiniWeekChart


class HistoryWindow(Gtk.Window):
    def __init__(self) -> None:
        super().__init__(type=Gtk.WindowType.TOPLEVEL)
        self.set_title("Focus42 — History")
        self.get_style_context().add_class("focus42-transparent")
        self.set_decorated(False)
        self.set_keep_above(True)
        self.set_position(Gtk.WindowPosition.CENTER)
        self.set_resizable(False)
        enable_rgba(self)
        self.connect("key-press-event", self._on_key_press)
        self.connect("delete-event", self._on_delete)

        card = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=0)
        card.get_style_context().add_class("focus42-card")
        card.set_size_request(400, -1)
        self.add(card)

        body = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=12)
        body.get_style_context().add_class("focus42-card-body")
        card.pack_start(body, True, True, 0)

        # Header
        hdr = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=10)
        badge = Gtk.Label(label="F42")
        badge.get_style_context().add_class("focus42-badge")
        hdr.pack_start(badge, False, False, 0)

        title_col = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=1)
        title = Gtk.Label(label="Focus History")
        title.get_style_context().add_class("focus42-title")
        title.set_xalign(0.0)
        self._sub_lbl = Gtk.Label(label="This week's deep work")
        self._sub_lbl.get_style_context().add_class("focus42-subtitle")
        self._sub_lbl.set_xalign(0.0)
        title_col.pack_start(title, False, False, 0)
        title_col.pack_start(self._sub_lbl, False, False, 0)
        hdr.pack_start(title_col, True, True, 0)

        close_btn = Gtk.Button(label="Close")
        close_btn.get_style_context().add_class("focus42-secondary-btn")
        close_btn.connect("clicked", lambda *_: self.hide())
        hdr.pack_end(close_btn, False, False, 0)
        body.pack_start(hdr, False, False, 0)

        # Stats summary row
        stats_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        stats_row.set_homogeneous(True)
        self._today_val = self._stat_card(stats_row, "TODAY")
        self._week_val = self._stat_card(stats_row, "THIS WEEK")
        self._streak_val = self._stat_card(stats_row, "STREAK")
        body.pack_start(stats_row, False, False, 0)

        # Chart card
        chart_card = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
        chart_card.get_style_context().add_class("focus42-section")
        chart_lbl = Gtk.Label(label="WEEKLY FOCUS (MON – SUN)")
        chart_lbl.get_style_context().add_class("focus42-section-title")
        chart_lbl.set_xalign(0.0)
        chart_card.pack_start(chart_lbl, False, False, 0)
        self._chart = MiniWeekChart()
        chart_card.pack_start(self._chart, False, False, 0)
        body.pack_start(chart_card, False, False, 0)

        # Today's sessions list
        list_card = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        list_card.get_style_context().add_class("focus42-section")
        list_lbl = Gtk.Label(label="TODAY'S SESSIONS")
        list_lbl.get_style_context().add_class("focus42-section-title")
        list_lbl.set_xalign(0.0)
        list_card.pack_start(list_lbl, False, False, 0)

        scroll = Gtk.ScrolledWindow()
        scroll.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
        scroll.set_max_content_height(190)
        scroll.set_propagate_natural_height(True)
        self._rows_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
        scroll.add(self._rows_box)
        list_card.pack_start(scroll, True, True, 0)
        body.pack_start(list_card, True, True, 0)

    def _stat_card(self, parent: Gtk.Box, heading: str) -> Gtk.Label:
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2)
        box.get_style_context().add_class("focus42-inset-row")
        h = Gtk.Label(label=heading)
        h.get_style_context().add_class("focus42-section-title")
        h.set_xalign(0.0)
        v = Gtk.Label(label="0m")
        v.get_style_context().add_class("focus42-field-label")
        v.set_xalign(0.0)
        box.pack_start(h, False, False, 0)
        box.pack_start(v, False, False, 0)
        parent.pack_start(box, True, True, 0)
        return v

    def _on_key_press(self, _w, event) -> bool:
        if event.keyval == Gdk.KEY_Escape:
            self.hide()
            return True
        return False

    def _on_delete(self, _w, _event) -> bool:
        self.hide()
        return True

    def open_with_stats(self, stats: FocusStats) -> None:
        self._today_val.set_text(format_duration_short(stats.today_focus_seconds))
        self._week_val.set_text(format_duration_short(stats.week_focus_seconds))
        s_txt = f"{stats.streak_days} day" if stats.streak_days == 1 else f"{stats.streak_days} days"
        self._streak_val.set_text(s_txt)
        self._sub_lbl.set_text(
            f"{stats.week_sessions} completed sessions · {stats.week_days_hit}/7 goal days"
        )
        self._chart.set_days(stats.week_days)

        for child in self._rows_box.get_children():
            self._rows_box.remove(child)

        if not stats.today_records:
            empty = Gtk.Label(label="No sessions logged today yet. Start a focus round!")
            empty.get_style_context().add_class("focus42-hint")
            empty.set_xalign(0.0)
            empty.set_margin_top(6)
            empty.set_margin_bottom(6)
            self._rows_box.pack_start(empty, False, False, 0)
        else:
            for rec in stats.today_records[:20]:
                row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
                row.get_style_context().add_class("focus42-history-row")
                left = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=1)
                tag = "Focus" if rec.phase == "focus" else ("Long Break" if rec.phase == "long_break" else "Break")
                name = rec.task or tag
                if not rec.completed:
                    name = f"{name} (partial)"
                name_lbl = Gtk.Label(label=name)
                name_lbl.get_style_context().add_class("focus42-field-label")
                name_lbl.set_xalign(0.0)
                name_lbl.set_ellipsize(3)  # Pango.EllipsizeMode.END

                when = rec.ended_at[11:16] if len(rec.ended_at) >= 16 else rec.date
                meta_lbl = Gtk.Label(label=f"{tag} · finished {when}")
                meta_lbl.get_style_context().add_class("focus42-hint")
                meta_lbl.set_xalign(0.0)
                left.pack_start(name_lbl, False, False, 0)
                left.pack_start(meta_lbl, False, False, 0)
                row.pack_start(left, True, True, 0)

                dur_lbl = Gtk.Label(label=format_duration_short(rec.duration_seconds))
                dur_lbl.get_style_context().add_class("focus42-card-meta")
                if rec.phase == "focus" and rec.completed:
                    dur_lbl.get_style_context().add_class("accent")
                elif rec.phase != "focus":
                    dur_lbl.get_style_context().add_class("done")
                row.pack_end(dur_lbl, False, False, 0)
                self._rows_box.pack_start(row, False, False, 0)

        self.show_all()
        self.present()
