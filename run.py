#!/usr/bin/env python3
"""Entrypoint for Focus42 — Dynamic Island Focus & Pomodoro Desktop Widget."""

import argparse
import signal
from typing import Optional

import gi

gi.require_version("Gtk", "3.0")
from gi.repository import Gtk

from focus42.services.config_service import ConfigService
from focus42.services.desktop_entry import ensure_desktop_entry
from focus42.services.history_service import HistoryService
from focus42.services.sound_service import SoundService
from focus42.services.system_service import SystemService
from focus42.ui.pill_window import PillWindow
from focus42.ui.styles import install_css


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Focus42 — Standalone Focus & Pomodoro Desktop Widget"
    )
    parser.add_argument(
        "--simulate",
        choices=["focus", "break", "long_break", "paused", "warning", "done"],
        default=None,
        help="Run a live visual simulation for a Pomodoro state",
    )
    return parser.parse_args()


class AppController:
    def __init__(self, simulate: Optional[str] = None) -> None:
        self.simulate = simulate
        if not self.simulate:
            ensure_desktop_entry()
        self.config_service = ConfigService()
        self.history_service = HistoryService()
        self.system_service = SystemService()
        self.sound_service = SoundService()
        self.pill: Optional[PillWindow] = None
        self._create_pill()

    def _create_pill(self, engine=None) -> None:
        self.pill = PillWindow(
            config_service=self.config_service,
            history_service=self.history_service,
            system_service=self.system_service,
            sound_service=self.sound_service,
            simulate=self.simulate,
            on_top_bar_mode_changed=self._on_mode_changed,
            engine=engine,
        )

    def _on_mode_changed(self, _top_bar_enabled: bool) -> bool:
        existing_engine = self.pill.engine if self.pill is not None else None
        if self.pill is not None:
            self.pill.cleanup()
            self.pill = None
        self._create_pill(engine=existing_engine)
        return False


def main() -> None:
    args = parse_args()
    signal.signal(signal.SIGINT, signal.SIG_DFL)
    install_css()
    controller = AppController(simulate=args.simulate)
    try:
        Gtk.main()
    finally:
        if controller.pill is not None:
            controller.pill.cleanup()


if __name__ == "__main__":
    main()
