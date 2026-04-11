"""
Reads and writes settings.ini next to the executable (or script).
All other modules import from here instead of hardcoding paths/values.
"""

from __future__ import annotations

import configparser
import sys
from pathlib import Path


def _app_dir() -> Path:
    """Directory where the exe or main.py lives."""
    if getattr(sys, "frozen", False):
        return Path(sys.executable).parent
    return Path(__file__).parent


SETTINGS_FILE = _app_dir() / "settings.ini"

# ── defaults ───────────────────────────────────────────────────────────────────
DEFAULTS = {
    "paths": {
        "game_dir": r"E:\SteamLibrary\steamapps\common\KingdomComeDeliverance2",
    },
    "app": {
        "default_language": "English",
    },
    "files": {
        "gears_file":       "gears.json",
        "collections_file": "collections.json",
    },
    "theme": {
        "bg":          "#141414",
        "surface":     "#1c1c1c",
        "surface_alt": "#191919",
        "accent":      "#3a5a78",
        "text":        "#d8d8d8",
    },
}


def _make_default_config() -> configparser.ConfigParser:
    cfg = configparser.ConfigParser()
    for section, values in DEFAULTS.items():
        cfg[section] = values
    return cfg


def load() -> configparser.ConfigParser:
    """Load settings.ini, merging with defaults and writing back any new keys."""
    cfg = _make_default_config()
    if SETTINGS_FILE.exists():
        cfg.read(SETTINGS_FILE, encoding="utf-8")
    save(cfg)   # always write back — adds new sections/keys, preserves existing values
    return cfg


def save(cfg: configparser.ConfigParser) -> None:
    SETTINGS_FILE.parent.mkdir(parents=True, exist_ok=True)
    with open(SETTINGS_FILE, "w", encoding="utf-8") as f:
        cfg.write(f)


# ── convenience accessors ──────────────────────────────────────────────────────

_cfg: configparser.ConfigParser | None = None


def get() -> configparser.ConfigParser:
    global _cfg
    if _cfg is None:
        _cfg = load()
    return _cfg


def game_dir() -> Path:
    return Path(get()["paths"]["game_dir"])

def gears_file() -> Path:
    return _app_dir() / get()["files"]["gears_file"]

def collections_file() -> Path:
    return _app_dir() / get()["files"]["collections_file"]


def default_language() -> str:
    return get()["app"]["default_language"]


def theme_colors() -> dict[str, str]:
    t = get()["theme"]
    return {
        "bg":          t.get("bg",          DEFAULTS["theme"]["bg"]),
        "surface":     t.get("surface",     DEFAULTS["theme"]["surface"]),
        "surface_alt": t.get("surface_alt", DEFAULTS["theme"]["surface_alt"]),
        "accent":      t.get("accent",      DEFAULTS["theme"]["accent"]),
        "text":        t.get("text",        DEFAULTS["theme"]["text"]),
    }
