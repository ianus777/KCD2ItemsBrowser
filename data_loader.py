"""
Loads KCD2 item data from Tables.pak and translations from language PAK files.
Both .pak files are ZIP archives.
"""

from __future__ import annotations

import os
import zipfile
from pathlib import Path
from xml.etree import ElementTree as ET
from dataclasses import dataclass, field
from typing import Optional


# ── paths ──────────────────────────────────────────────────────────────────────
TABLES_PAK = Path(
    r"E:\SteamLibrary\steamapps\common\KingdomComeDeliverance2\Data\Tables.pak"
)
LOCALIZATION_DIR = Path(
    r"E:\SteamLibrary\steamapps\common\KingdomComeDeliverance2\Localization"
)

# PAK files to skip in the Localization folder
SKIP_PAKS = {
    "english-part0.pak",
    "english-part1.pak",
    "english-part2.pak",
    "english-part3.pak",
    "IPL_english.pak",
}

# Localization file to load from each language PAK
LOC_XML_FILE = "text_ui_items.xml"

# All item XML files inside Tables.pak
ITEM_XML_PATHS = [
    "Libs/Tables/item/item.xml",
    "Libs/Tables/item/item__alchemy.xml",
    "Libs/Tables/item/item__aux.xml",
    "Libs/Tables/item/item__dlc.xml",
    "Libs/Tables/item/item__horse.xml",
    "Libs/Tables/item/item__reward.xml",
    "Libs/Tables/item/item__rewards.xml",
    "Libs/Tables/item/item__system.xml",
    "Libs/Tables/item/item__unique.xml",
]


@dataclass
class Item:
    id: str
    name: str                        # internal Name attribute
    item_type: str                   # XML element tag (MeleeWeapon, Hood, …)
    display_name: str = ""           # resolved from UIName key
    display_info: str = ""           # resolved from UIInfo key
    source_file: str = ""            # which XML file it came from
    attrs: dict = field(default_factory=dict)  # all raw attributes

    @property
    def weight(self) -> float:
        try:
            return float(self.attrs.get("Weight", 0))
        except ValueError:
            return 0.0

    @property
    def price(self) -> int:
        try:
            return int(float(self.attrs.get("Price", 0)))
        except ValueError:
            return 0

    @property
    def is_quest_item(self) -> bool:
        return self.attrs.get("IsQuestItem", "false").lower() == "true"


# ── language discovery ─────────────────────────────────────────────────────────

def discover_languages() -> list[tuple[str, Path]]:
    """
    Return a sorted list of (language_label, pak_path) for all language PAKs
    in the Localization folder that contain text_ui_items.xml.
    Skips PAKs listed in SKIP_PAKS.
    """
    if not LOCALIZATION_DIR.exists():
        return []

    results: list[tuple[str, Path]] = []
    for filename in sorted(os.listdir(LOCALIZATION_DIR)):
        if not filename.endswith(".pak"):
            continue
        if filename in SKIP_PAKS:
            continue
        pak_path = LOCALIZATION_DIR / filename
        try:
            with zipfile.ZipFile(pak_path) as z:
                if LOC_XML_FILE in z.namelist():
                    # Derive label: "English_xml.pak" → "English"
                    label = filename.replace("_xml.pak", "").replace(".pak", "")
                    results.append((label, pak_path))
        except Exception:
            pass

    return results


# ── translation loading ────────────────────────────────────────────────────────

def load_translations(pak_path: Path) -> dict[str, str]:
    """Load key→text mapping from text_ui_items.xml inside the given PAK."""
    translations: dict[str, str] = {}
    try:
        with zipfile.ZipFile(pak_path) as z:
            if LOC_XML_FILE not in z.namelist():
                return translations
            data = z.read(LOC_XML_FILE).decode("utf-8", errors="replace")
            root = ET.fromstring(data)
            for row in root.findall("Row"):
                cells = row.findall("Cell")
                if len(cells) >= 2:
                    key = (cells[0].text or "").strip()
                    value = (cells[1].text or "").strip()
                    if key:
                        translations[key] = value
    except Exception as exc:
        print(f"Warning: failed to load translations from {pak_path}: {exc}")
    return translations


def apply_translations(items: list[Item], translations: dict[str, str]) -> None:
    """Re-resolve display_name / display_info on every item in-place."""
    for item in items:
        ui_name_key = item.attrs.get("UIName", "")
        ui_info_key = item.attrs.get("UIInfo", "")
        item.display_name = translations.get(ui_name_key, ui_name_key)
        item.display_info = translations.get(ui_info_key, ui_info_key)


# ── item loading ───────────────────────────────────────────────────────────────

def _parse_items(
    pak: zipfile.ZipFile,
    paths: list[str],
    translations: dict[str, str],
) -> list[Item]:
    items: list[Item] = []
    available = set(pak.namelist())

    for xml_path in paths:
        if xml_path not in available:
            continue
        try:
            raw = pak.read(xml_path).decode("us-ascii", errors="replace")
            root = ET.fromstring(raw)
            item_classes = root.find("ItemClasses")
            if item_classes is None:
                continue
            source = xml_path.split("/")[-1]
            for elem in item_classes:
                attrs = dict(elem.attrib)
                item = Item(
                    id=attrs.get("Id", ""),
                    name=attrs.get("Name", ""),
                    item_type=elem.tag,
                    display_name=translations.get(attrs.get("UIName", ""), attrs.get("UIName", "")),
                    display_info=translations.get(attrs.get("UIInfo", ""), attrs.get("UIInfo", "")),
                    source_file=source,
                    attrs=attrs,
                )
                items.append(item)
        except Exception as exc:
            print(f"Warning: failed to parse {xml_path}: {exc}")

    return items


def load_items(translations: dict[str, str] | None = None) -> list[Item]:
    """
    Load all items from Tables.pak.
    If translations is None, display_name/display_info will equal the raw UIName/UIInfo keys.
    """
    if translations is None:
        translations = {}
    if not TABLES_PAK.exists():
        return []
    with zipfile.ZipFile(TABLES_PAK) as tables_pak:
        return _parse_items(tables_pak, ITEM_XML_PATHS, translations)


def get_item_types(items: list[Item]) -> list[str]:
    return sorted({i.item_type for i in items})


def get_source_files(items: list[Item]) -> list[str]:
    return sorted({i.source_file for i in items})
