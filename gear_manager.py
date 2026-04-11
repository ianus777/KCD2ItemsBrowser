"""
Gear manager: named equipment loadouts persisted to gears.json.

Storage format (v2):
    {
      "My Gear": {
        "slots":  { slot_id: item_id, ... },
        "in_use": { slot_id: true/false, ... }
      },
      ...
    }

Old v1 format (flat dict slot_id→item_id) is auto-migrated on load.
New items default to in_use=True.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Optional

import settings as _settings


def _gears_file() -> Path:
    return _settings.gears_file()


class GearManager:
    def __init__(self) -> None:
        self._data: dict[str, dict] = {}   # gear_name -> {slots:{}, in_use:{}}
        self._load()

    # ── persistence ────────────────────────────────────────────────────────────

    def _load(self) -> None:
        p = _gears_file()
        if p.exists():
            try:
                raw = json.loads(p.read_text(encoding="utf-8"))
                self._data = self._migrate(raw)
            except Exception:
                self._data = {}

    @staticmethod
    def _migrate(raw: dict) -> dict:
        """Upgrade v1 flat format to v2 nested format transparently."""
        result = {}
        for name, val in raw.items():
            if isinstance(val, dict) and "slots" in val:
                result[name] = val          # already v2
            else:
                result[name] = {"slots": dict(val), "in_use": {}}
        return result

    def _save(self) -> None:
        _gears_file().write_text(
            json.dumps(self._data, indent=2, ensure_ascii=False),
            encoding="utf-8",
        )

    def save(self) -> None:
        """Public explicit save — same as auto-save, for save button."""
        self._save()

    def _entry(self, gear_name: str) -> dict:
        """Return (creating if needed) the dict for a gear set."""
        if gear_name not in self._data:
            self._data[gear_name] = {"slots": {}, "in_use": {}}
        return self._data[gear_name]

    # ── gear set management ────────────────────────────────────────────────────

    def gear_names(self) -> list[str]:
        """Return gear set names in insertion order."""
        return list(self._data.keys())

    def create(self, name: str) -> None:
        if name not in self._data:
            self._data[name] = {"slots": {}, "in_use": {}}
            self._save()

    def rename(self, old: str, new: str) -> None:
        if old in self._data and new not in self._data:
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
        """Return the item_id assigned to slot_id, or None."""
        return self._data.get(gear_name, {}).get("slots", {}).get(slot_id)

    def set_slot(self, gear_name: str, slot_id: str, item_id: Optional[str]) -> None:
        entry = self._entry(gear_name)
        if item_id is None:
            entry["slots"].pop(slot_id, None)
            entry["in_use"].pop(slot_id, None)
        else:
            entry["slots"][slot_id] = item_id
            entry["in_use"].setdefault(slot_id, True)   # new items default to in-use
        self._save()

    def clear_slot(self, gear_name: str, slot_id: str) -> None:
        self.set_slot(gear_name, slot_id, None)

    def get_all_slots(self, gear_name: str) -> dict[str, str]:
        """Return a copy of all slot assignments for the given gear set."""
        return dict(self._data.get(gear_name, {}).get("slots", {}))

    # ── in_use flags ──────────────────────────────────────────────────────────

    def get_in_use(self, gear_name: str, slot_id: str) -> bool:
        """Return whether the item in slot_id is marked as in-use (default True)."""
        return self._data.get(gear_name, {}).get("in_use", {}).get(slot_id, True)

    def set_in_use(self, gear_name: str, slot_id: str, value: bool) -> None:
        self._entry(gear_name)["in_use"][slot_id] = value
        self._save()

    def get_all_in_use(self, gear_name: str) -> dict[str, bool]:
        return dict(self._data.get(gear_name, {}).get("in_use", {}))
