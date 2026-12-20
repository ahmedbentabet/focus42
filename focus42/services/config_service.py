"""Atomic JSON config persistence with listener notifications."""

import json
import os
import tempfile
from typing import Callable, List

from focus42.constants import CONFIG_DIR, CONFIG_FILE
from focus42.models.config import UserConfig


class ConfigService:
    def __init__(self, path: str = CONFIG_FILE) -> None:
        self.path = path
        self._listeners: List[Callable[[UserConfig], None]] = []
        self.config: UserConfig = self.load()

    def load(self) -> UserConfig:
        if not os.path.exists(self.path):
            return UserConfig()
        try:
            with open(self.path, "r", encoding="utf-8") as fh:
                raw = json.load(fh)
            if isinstance(raw, dict):
                return UserConfig.from_dict(raw)
        except Exception:
            pass
        return UserConfig()

    def save(self, notify: bool = True) -> None:
        directory = os.path.dirname(self.path) or CONFIG_DIR
        os.makedirs(directory, exist_ok=True)
        payload = json.dumps(self.config.to_dict(), indent=2, ensure_ascii=False)
        fd, tmp_path = tempfile.mkstemp(prefix="focus42-cfg-", dir=directory)
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as fh:
                fh.write(payload)
            os.chmod(tmp_path, 0o600)
            os.replace(tmp_path, self.path)
        except Exception:
            try:
                os.unlink(tmp_path)
            except OSError:
                pass
        if notify:
            for cb in list(self._listeners):
                try:
                    cb(self.config)
                except Exception:
                    pass

    def subscribe(self, callback: Callable[[UserConfig], None]) -> None:
        if callback not in self._listeners:
            self._listeners.append(callback)

    def unsubscribe(self, callback: Callable[[UserConfig], None]) -> None:
        if callback in self._listeners:
            self._listeners.remove(callback)
