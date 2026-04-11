"""
Manages named collections of item IDs, persisted to a local JSON file.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Dict, List

import settings as _settings


class CollectionsManager:
    def __init__(self) -> None:
        self._data: Dict[str, List[str]] = {}  # name → list[item_id]
        self._load()

    def _file(self) -> Path:
        return _settings.collections_file()

    # ── persistence ────────────────────────────────────────────────────────────

    def _load(self) -> None:
        p = self._file()
        if p.exists():
            try:
                with open(p, encoding="utf-8") as f:
                    self._data = json.load(f)
            except Exception:
                self._data = {}

    def _save(self) -> None:
        with open(self._file(), "w", encoding="utf-8") as f:
            json.dump(self._data, f, indent=2, ensure_ascii=False)

    def save(self) -> None:
        """Public explicit save — same as auto-save, for manual save button."""
        self._save()

    # ── public API ─────────────────────────────────────────────────────────────

    def collection_names(self) -> List[str]:
        return sorted(self._data.keys())

    def get(self, name: str) -> List[str]:
        return list(self._data.get(name, []))

    def create(self, name: str) -> None:
        if name and name not in self._data:
            self._data[name] = []
            self._save()

    def rename(self, old_name: str, new_name: str) -> None:
        if old_name in self._data and new_name and new_name not in self._data:
            self._data[new_name] = self._data.pop(old_name)
            self._save()

    def delete(self, name: str) -> None:
        if name in self._data:
            del self._data[name]
            self._save()

    def add_item(self, collection: str, item_id: str) -> None:
        if collection in self._data and item_id not in self._data[collection]:
            self._data[collection].append(item_id)
            self._save()

    def remove_item(self, collection: str, item_id: str) -> None:
        if collection in self._data:
            try:
                self._data[collection].remove(item_id)
                self._save()
            except ValueError:
                pass

    def contains(self, collection: str, item_id: str) -> bool:
        return item_id in self._data.get(collection, [])

    def item_collections(self, item_id: str) -> List[str]:
        """Return names of all collections that contain this item."""
        return [name for name, ids in self._data.items() if item_id in ids]
