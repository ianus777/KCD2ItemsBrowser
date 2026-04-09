"""
Lazy-loading icon cache: reads .dds files from IPL_GameData.pak and converts
them to QPixmap via Pillow (which handles BC7/DX10 DDS natively).
"""

from __future__ import annotations

import io
import zipfile
from pathlib import Path
from typing import Optional

from PIL import Image, ImageFile
ImageFile.LOAD_TRUNCATED_IMAGES = True
from PyQt6.QtGui import QImage, QPixmap

ICON_PAK = Path(
    r"E:\SteamLibrary\steamapps\common\KingdomComeDeliverance2\Data\IPL_GameData.pak"
)
ICON_PREFIX = "Libs/UI/Textures/Icons/Items/"


class IconCache:
    def __init__(self) -> None:
        self._pak: Optional[zipfile.ZipFile] = None
        # icon_id (lowercase) -> full path inside PAK
        self._index: dict[str, str] = {}
        # full path set for fast membership test
        self._all_paths: set[str] = set()
        # cache key -> QPixmap (None = confirmed missing)
        self._cache: dict[str, Optional[QPixmap]] = {}
        self._loaded = False

    def _ensure_loaded(self) -> None:
        if self._loaded:
            return
        self._loaded = True
        if not ICON_PAK.exists():
            return
        self._pak = zipfile.ZipFile(ICON_PAK)
        self._all_paths = set(self._pak.namelist())
        for name in self._all_paths:
            if name.startswith(ICON_PREFIX) and name.endswith(".dds"):
                base = name[len(ICON_PREFIX):]          # e.g. "Apple_icon.dds"
                icon_id = base.replace("_icon.dds", "").lower()
                self._index[icon_id] = name

    def get(self, icon_id: str, size: int = 64) -> Optional[QPixmap]:
        """Return a QPixmap for the given IconId attribute, or None if not found."""
        if not icon_id:
            return None
        self._ensure_loaded()
        key = icon_id.lower()

        if key in self._cache:
            cached = self._cache[key]
            if cached is None:
                return None
            if size != 64:
                return cached.scaled(
                    size, size,
                    aspectRatioMode=__import__("PyQt6.QtCore", fromlist=["Qt"]).Qt.AspectRatioMode.KeepAspectRatio,
                    transformMode=__import__("PyQt6.QtCore", fromlist=["Qt"]).Qt.TransformationMode.SmoothTransformation,
                )
            return cached

        path = self._index.get(key)
        if path is None:
            self._cache[key] = None
            return None

        try:
            data = self._pak.read(path)
            pil_img = Image.open(io.BytesIO(data)).convert("RGBA")
            raw = pil_img.tobytes("raw", "RGBA")
            qimage = QImage(raw, pil_img.width, pil_img.height, QImage.Format.Format_RGBA8888)
            pixmap = QPixmap.fromImage(qimage)
            self._cache[key] = pixmap
            if size != 64:
                from PyQt6.QtCore import Qt
                return pixmap.scaled(
                    size, size,
                    Qt.AspectRatioMode.KeepAspectRatio,
                    Qt.TransformationMode.SmoothTransformation,
                )
            return pixmap
        except Exception as exc:
            print(f"Warning: failed to load icon '{icon_id}': {exc}")
            self._cache[key] = None
            return None

    def get_from_folder(self, icon_id: str, folder: str, size: int = 64) -> Optional[QPixmap]:
        """Load an icon from a specific Icons subfolder (e.g. 'RPG', 'Buffs')."""
        if not icon_id:
            return None
        self._ensure_loaded()
        # ICON_PREFIX = "Libs/UI/Textures/Icons/Items/" → go up to Icons/
        base = ICON_PREFIX.rstrip("/").rsplit("/", 1)[0]  # "Libs/UI/Textures/Icons"
        path = f"{base}/{folder}/{icon_id}_icon.dds"
        # Use a folder-qualified cache key
        cache_key = f"{folder}/{icon_id}"
        if cache_key in self._cache:
            cached = self._cache[cache_key]
            if cached is None:
                return None
            if size != 64:
                from PyQt6.QtCore import Qt
                return cached.scaled(size, size,
                    Qt.AspectRatioMode.KeepAspectRatio,
                    Qt.TransformationMode.SmoothTransformation)
            return cached

        if self._pak is None or path not in self._all_paths:
            self._cache[cache_key] = None
            return None

        try:
            data = self._pak.read(path)
            pil_img = Image.open(io.BytesIO(data)).convert("RGBA")
            raw = pil_img.tobytes("raw", "RGBA")
            qimage = QImage(raw, pil_img.width, pil_img.height, QImage.Format.Format_RGBA8888)
            pixmap = QPixmap.fromImage(qimage)
            self._cache[cache_key] = pixmap
            if size != 64:
                from PyQt6.QtCore import Qt
                return pixmap.scaled(size, size,
                    Qt.AspectRatioMode.KeepAspectRatio,
                    Qt.TransformationMode.SmoothTransformation)
            return pixmap
        except Exception as exc:
            print(f"Warning: failed to load icon '{folder}/{icon_id}': {exc}")
            self._cache[cache_key] = None
            return None

    def close(self) -> None:
        if self._pak:
            self._pak.close()
            self._pak = None
