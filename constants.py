"""
Application-wide constants for KCD2 Items Browser.

These are internal values that users must not change.
User-configurable settings (game path, save filenames, theme) live in settings.ini.
"""

# ── application ───────────────────────────────────────────────────────────────
APP_NAME    = "KCD2 Items Browser"
APP_VERSION = "1.4.0"

# ── paths relative to game_dir (from settings.ini) ───────────────────────────
PAK_TABLES = "Data/Tables.pak"
PAK_ICONS  = "Data/IPL_GameData.pak"
LOC_FOLDER = "Localization"          # game_dir / LOC_FOLDER / {lang}_xml.pak

# ── paths inside Tables.pak ───────────────────────────────────────────────────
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

# ── paths inside Localization PAKs ───────────────────────────────────────────
LOC_XML_FILE  = "text_ui_items.xml"

# Partial / non-translation PAKs to skip when discovering languages
LOC_SKIP_PAKS = {
    "english-part0.pak",
    "english-part1.pak",
    "english-part2.pak",
    "english-part3.pak",
    "IPL_english.pak",
}

# ── paths inside IPL_GameData.pak ────────────────────────────────────────────
ICON_PREFIX = "Libs/UI/Textures/Icons/Items/"
