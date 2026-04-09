"""
Loads buff definitions from Tables.pak.
Maps buff_id (UUID) → {icon_id, name, params, duration_seconds}.
"""

from __future__ import annotations

import zipfile
from pathlib import Path
from xml.etree import ElementTree as ET
from dataclasses import dataclass

TABLES_PAK = Path(
    r"E:\SteamLibrary\steamapps\common\KingdomComeDeliverance2\Data\Tables.pak"
)

BUFF_XML_PATHS = [
    "Libs/Tables/rpg/buff.xml",
    "Libs/Tables/rpg/buff__alchemy.xml",
    "Libs/Tables/rpg/buff__dlc.xml",
    "Libs/Tables/rpg/buff__dlc2_beds.xml",
    "Libs/Tables/rpg/buff__dlc2_others.xml",
    "Libs/Tables/rpg/buff__dlc2_tables.xml",
    "Libs/Tables/rpg/buff__perk.xml",
    "Libs/Tables/rpg/buff__perk_hardcore.xml",
    "Libs/Tables/rpg/buff__perk_kcd1.xml",
]


@dataclass
class BuffInfo:
    buff_id: str
    icon_id: str       # matches Icons/Buffs/{icon_id}_icon.dds
    name: str          # ui name key (localization key)
    params: str        # raw param string e.g. "alp+1,strength+2"
    duration: int      # seconds, 0 = permanent


def load_buffs() -> dict[str, BuffInfo]:
    """Return dict of buff_id → BuffInfo."""
    buffs: dict[str, BuffInfo] = {}
    if not TABLES_PAK.exists():
        return buffs

    with zipfile.ZipFile(TABLES_PAK) as z:
        available = set(z.namelist())
        for path in BUFF_XML_PATHS:
            if path not in available:
                continue
            try:
                raw = z.read(path).decode("us-ascii", errors="replace")
                root = ET.fromstring(raw)
                for elem in root.iter("buff"):
                    bid = elem.attrib.get("buff_id", "")
                    if not bid:
                        continue
                    try:
                        dur = int(elem.attrib.get("duration", "0"))
                    except ValueError:
                        dur = 0
                    buffs[bid] = BuffInfo(
                        buff_id=bid,
                        icon_id=elem.attrib.get("icon_id", ""),
                        name=elem.attrib.get("buff_ui_name", elem.attrib.get("buff_name", "")),
                        params=elem.attrib.get("buff_params", ""),
                        duration=dur,
                    )
            except Exception as exc:
                print(f"Warning: failed to parse {path}: {exc}")

    return buffs


def format_duration(seconds: int) -> str:
    if seconds <= 0:
        return "Permanent"
    if seconds < 60:
        return f"{seconds}s"
    m, s = divmod(seconds, 60)
    if s == 0:
        return f"{m}m"
    return f"{m}m {s}s"


def format_params(params: str) -> str:
    """Turn raw param string into readable lines."""
    if not params:
        return ""
    # Split on commas, clean up each token
    parts = [p.strip() for p in params.split(",") if p.strip()]
    # Skip internal engine flags like alp+1, poi=1, LimitRun etc.
    skip_prefixes = ("alp", "poi=", "xvi", "psp", "ies=", "rst", "rdq", "owl",
                     "exh", "LimitRun", "vision", "weapon_sword", "weapon_large",
                     "heavy_weapons", "marksmanship", "weapon_unarmed")
    readable = []
    for p in parts:
        if any(p.startswith(s) for s in skip_prefixes):
            continue
        readable.append(p)
    return "  ".join(readable) if readable else "  ".join(parts[:4])
