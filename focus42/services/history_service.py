"""Atomic JSON session history persistence."""

import json
import os
import tempfile
from typing import List

from focus42.constants import CONFIG_DIR, HISTORY_FILE
from focus42.models.timer import SessionRecord

MAX_HISTORY_RECORDS = 2000


class HistoryService:
    def __init__(self, path: str = HISTORY_FILE) -> None:
        self.path = path
        self.records: List[SessionRecord] = self.load()

    def load(self) -> List[SessionRecord]:
        if not os.path.exists(self.path):
            return []
        try:
            with open(self.path, "r", encoding="utf-8") as fh:
                raw = json.load(fh)
            if isinstance(raw, list):
                return [
                    SessionRecord.from_dict(item)
                    for item in raw
                    if isinstance(item, dict)
                ]
        except Exception:
            pass
        return []

    def add(self, record: SessionRecord) -> None:
        self.records.append(record)
        if len(self.records) > MAX_HISTORY_RECORDS:
            self.records = self.records[-MAX_HISTORY_RECORDS:]
        self.save()

    def clear(self) -> None:
        self.records = []
        self.save()

    def save(self) -> None:
        directory = os.path.dirname(self.path) or CONFIG_DIR
        os.makedirs(directory, exist_ok=True)
        payload = json.dumps(
            [r.to_dict() for r in self.records], indent=2, ensure_ascii=False
        )
        fd, tmp_path = tempfile.mkstemp(prefix="focus42-hist-", dir=directory)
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
