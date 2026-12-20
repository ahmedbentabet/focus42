"""Desktop notifications and URL opening via standard Linux utilities."""

import os
import shutil
import subprocess

from focus42.constants import APP_NAME, DEFAULT_ICON_PATH


class SystemService:
    def notify(self, title: str, body: str, enabled: bool = True, urgency: str = "normal") -> None:
        if not enabled:
            return
        notify_bin = shutil.which("notify-send")
        if not notify_bin:
            return
        cmd = [notify_bin, "-a", APP_NAME, "-u", urgency]
        if os.path.exists(DEFAULT_ICON_PATH):
            cmd.extend(["-i", DEFAULT_ICON_PATH])
        cmd.extend([title, body])
        try:
            subprocess.Popen(
                cmd,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
        except Exception:
            pass

    def open_url(self, url: str) -> None:
        opener = shutil.which("xdg-open")
        if not opener:
            return
        try:
            subprocess.Popen(
                [opener, url],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
        except Exception:
            pass
