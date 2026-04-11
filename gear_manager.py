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

    # Old slot IDs → new slot IDs.  None = remove the slot.
    # scabbard_left / weapon_bow / weapon_crossbow all map to weapon1_main;
    # first one found wins (priority: scabbard_left > weapon_bow > weapon_crossbow).
    _SLOT_RENAME: dict[str, str | None] = {
        "scabbard_left":   "weapon1_main",
        "weapon_bow":      "weapon1_main",
        "weapon_crossbow": "weapon1_main",
        "weapon_shield":   "weapon1_off",
        "weapon_quiver":   None,   # quiver slot removed; arrows/bolts go in off-hand
        "quick_5":         None,
        "quick_6":         None,
    }

    @staticmethod
    def _migrate(raw: dict) -> dict:
        """Upgrade v1 flat format to v2 nested format; rename legacy slot IDs."""
        result = {}
        for name, val in raw.items():
            if isinstance(val, dict) and "slots" in val:
                entry: dict = {"slots": dict(val["slots"]), "in_use": dict(val.get("in_use", {}))}
            else:
                entry = {"slots": dict(val), "in_use": {}}

            # Rename / remove legacy slot IDs
            new_slots: dict = {}
            new_in_use: dict = {}
            for slot_id, item_id in entry["slots"].items():
                new_id = GearManager._SLOT_RENAME.get(slot_id, slot_id)
                if new_id is None:
                    continue          # slot removed
                if new_id in new_slots:
                    continue          # first occurrence wins
                new_slots[new_id] = item_id
                new_in_use[new_id] = entry["in_use"].get(slot_id, True)
            # Carry over in_use for slots that were NOT renamed
            for slot_id, flag in entry["in_use"].items():
                new_id = GearManager._SLOT_RENAME.get(slot_id, slot_id)
                if new_id and new_id in new_slots and new_id not in new_in_use:
                    new_in_use[new_id] = flag

            result[name] = {"slots": new_slots, "in_use": new_in_use}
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
