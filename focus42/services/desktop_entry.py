"""Desktop launcher (.desktop) helper for Linux application menus."""

import os
import shutil
import subprocess
import sys

from focus42.constants import APP_NAME, APP_TAGLINE, DEFAULT_ICON_PATH

APPLICATIONS_DIR = os.path.expanduser("~/.local/share/applications")
DESKTOP_FILE = os.path.join(APPLICATIONS_DIR, "focus42.desktop")


def quote_desktop_exec_arg(path: str) -> str:
    if any(ch in path for ch in (' ', '\t', '"', "'", "\\")):
        escaped = path.replace("\\", "\\\\").replace('"', '\\"')
        return f'"{escaped}"'
    return path


def ensure_desktop_entry(
    desktop_file: str = DESKTOP_FILE,
    exec_cmd: str = "",
    icon_path: str = DEFAULT_ICON_PATH,
) -> bool:
    if not exec_cmd:
        entry = os.path.abspath(sys.argv[0]) if sys.argv else ""
        if entry.endswith(".pyz") and os.path.exists(entry):
            exec_cmd = quote_desktop_exec_arg(entry)
        else:
            exec_cmd = f"{quote_desktop_exec_arg(sys.executable)} {quote_desktop_exec_arg(entry)}"
    os.makedirs(os.path.dirname(desktop_file), exist_ok=True)
    content = (
        "[Desktop Entry]\n"
        "Type=Application\n"
        f"Name={APP_NAME}\n"
        f"Comment={APP_TAGLINE}\n"
        f"Exec={exec_cmd}\n"
        f"Icon={icon_path}\n"
        "Terminal=false\n"
        "Categories=Utility;Office;Clock;\n"
        f"StartupWMClass={APP_NAME}\n"
    )
    try:
        with open(desktop_file, "w", encoding="utf-8") as fh:
            fh.write(content)
        updater = shutil.which("update-desktop-database")
        if updater:
            subprocess.Popen(
                [updater, os.path.dirname(desktop_file)],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
        return True
    except Exception:
        return False
