
"""Simple file-based JSON memory with safe atomic operations.

This module ensures deterministic, thread-safe reads and writes and avoids
corrupting the JSON by writing to a temporary file then replacing it.
"""

import json
from pathlib import Path
from threading import RLock
from typing import Any
import tempfile


class MemoryStore:
    def __init__(self, path: str):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        # Use a reentrant lock so callers can safely call load/update from
        # within other locked contexts without deadlocking.
        self._lock = RLock()
        # Seed a minimal structure if file missing
        if not self.path.exists():
            self._write_atomic({"skills": [], "tasks": [], "hobbies": [], "preferences": {}})

    def _write_atomic(self, data: Any) -> None:
        # Use a temp file in same directory to ensure atomic replace
        tmp_fd, tmp_path = tempfile.mkstemp(dir=str(self.path.parent))
        try:
            with open(tmp_fd, "w", encoding="utf-8") as f:
                json.dump(data, f, indent=2, ensure_ascii=False)
            Path(tmp_path).replace(self.path)
        finally:
            # if tmp still exists, remove
            tmp = Path(tmp_path)
            if tmp.exists() and tmp != self.path:
                try:
                    tmp.unlink()
                except Exception:
                    pass

    def load(self) -> dict:
        with self._lock:
            # Always return validated JSON object or default
            try:
                if not self.path.exists():
                    return {"skills": [], "tasks": [], "hobbies": [], "preferences": {}}
                with open(self.path, "r", encoding="utf-8") as f:
                    data = json.load(f)
                # Basic guard: ensure keys exist
                if not isinstance(data, dict):
                    return {"skills": [], "tasks": [], "hobbies": [], "preferences": {}}
                for key in ["skills", "tasks", "hobbies", "preferences"]:
                    if key not in data:
                        data.setdefault(key, [] if key != "preferences" else {})
                return data
            except json.JSONDecodeError:
                # If file corrupted, backup and reinitialize clean structure
                backup = self.path.with_suffix(".corrupt.json")
                try:
                    self.path.replace(backup)
                except Exception:
                    pass
                clean = {"skills": [], "tasks": [], "hobbies": [], "preferences": {}}
                self._write_atomic(clean)
                return clean

    def save(self, new_state: dict) -> None:
        if not isinstance(new_state, dict):
            raise TypeError("MemoryStore.save expects a dict")
        with self._lock:
            # Minimal validation
            for key in ["skills", "tasks", "hobbies", "preferences"]:
                new_state.setdefault(key, [] if key != "preferences" else {})
            self._write_atomic(new_state)

    def update(self, updater):
        # updater: function that accepts and returns dict
        with self._lock:
            state = self.load()
            new_state = updater(state)
            if not isinstance(new_state, dict):
                raise TypeError("Updater must return a dict")
            self._write_atomic(new_state)
