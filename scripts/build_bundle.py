#!/usr/bin/env python3
"""Build a standalone single-file executable dist/focus42.pyz bundle."""

import os
import shutil
import tempfile
import zipapp

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DIST_DIR = os.path.join(REPO_ROOT, "dist")
OUTPUT = os.path.join(DIST_DIR, "focus42.pyz")


def main() -> None:
    os.makedirs(DIST_DIR, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="focus42-build-") as stage:
        shutil.copytree(
            os.path.join(REPO_ROOT, "focus42"),
            os.path.join(stage, "focus42"),
            ignore=shutil.ignore_patterns("__pycache__", "*.pyc"),
        )
        shutil.copytree(
            os.path.join(REPO_ROOT, "assets"),
            os.path.join(stage, "assets"),
        )
        shutil.copy2(
            os.path.join(REPO_ROOT, "run.py"),
            os.path.join(stage, "__main__.py"),
        )
        zipapp.create_archive(
            stage,
            target=OUTPUT,
            interpreter="/usr/bin/env python3",
            compressed=True,
        )
    os.chmod(OUTPUT, 0o755)
    size_kb = os.path.getsize(OUTPUT) / 1024.0
    print(f"✔ Built {OUTPUT} ({size_kb:.1f} KB)")


if __name__ == "__main__":
    main()
