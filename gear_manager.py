"""
Gear manager: named equipment loadouts persisted to gears.json.
Each gear set maps slot_id -> item_id (or absent = empty slot).
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Optional

import settings as _settings


def _gears_file() -> Path:
    return _settings._app_dir() / "gears.json"


class GearManager:
    def __init__(self) -> None:
        self._data: dict[str, dict[str, str]] = {}  # gear_name -> {slot_id: item_id}
        self._load()

    # ── persistence ────────────────────────────────────────────────────────────

    def _load(self) -> None:
        p = _gears_file()
        if p.exists():
            try:
                self._data = json.loads(p.read_text(encoding="utf-8"))
            except Exception:
                self._data = {}

    def _save(self) -> None:
        _gears_file().write_text(
            json.dumps(self._data, indent=2, ensure_ascii=False),
            encoding="utf-8",
        )

    def save(self) -> None:
        """Public explicit save — same as auto-save, for manual save button."""
        self._save()

    # ── gear set management ────────────────────────────────────────────────────

    def gear_names(self) -> list[str]:
        """Return gear set names in insertion order."""
        return list(self._data.keys())

    def create(self, name: str) -> None:
        if name not in self._data:
            self._data[name] = {}
            self._save()

    def rename(self, old: str, new: str) -> None:
        if old in self._data and new not in self._data:
            # Preserve insertion order by rebuilding dict
            self._data = {
                (new if k == old else k): v
                for k, v in self._data.items()
            }
            self._save()

    def delete(self, name: str) -> None:
        self._data.pop(name, None)
        self._save()

    # ── slot access ────────────────────────────────────────────────────────────

    def get_slot(self, gear_name: str, slot_id: str) -> Optional[str]:
        """Return the item_id assigned to slot_id in the given gear set, or None."""
        return self._data.get(gear_name, {}).get(slot_id)

    def set_slot(self, gear_name: str, slot_id: str, item_id: Optional[str]) -> None:
        if gear_name not in self._data:
            self._data[gear_name] = {}
        if item_id is None:
            self._data[gear_name].pop(slot_id, None)
        else:
            self._data[gear_name][slot_id] = item_id
        self._save()

    def clear_slot(self, gear_name: str, slot_id: str) -> None:
        self.set_slot(gear_name, slot_id, None)

    def get_all_slots(self, gear_name: str) -> dict[str, str]:
        """Return a copy of all slot assignments for the given gear set."""
        return dict(self._data.get(gear_name, {}))
