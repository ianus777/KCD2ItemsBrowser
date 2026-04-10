# KCD2 Items Browser

A PyQt6 desktop app for browsing, searching, and collecting items from **Kingdom Come: Deliverance 2**, reading data directly from the game's PAK files (ZIP archives).

## Stack

- Python 3.11+
- PyQt6 (UI framework)
- Pillow (DDS icon decoding)
- `settings.ini` for user configuration (game path, language, theme colors)

## Running

```
python main.py
```

or `run.bat` on Windows.

## Project structure

| File | Purpose |
|------|---------|
| `main.py` | Entry point |
| `main_window.py` | Main PyQt6 window |
| `gear_window.py` | Gear/equipment view |
| `data_loader.py` | Parses item XMLs from `Tables.pak`; loads translations from language PAKs |
| `buff_loader.py` | Loads buff/effect definitions |
| `icon_cache.py` | DDS → QPixmap loader from `IPL_GameData.pak` |
| `gear_manager.py` | Gear slot logic |
| `collections_manager.py` | Named collections, persisted to `collections.json` |
| `settings.py` | Reads/writes `settings.ini`; single source of truth for paths and theme |
| `theme.py` | Dark Fusion palette applied at startup |

## Game data

PAK files are ZIP archives. The app reads:

- `Data/Tables.pak` → `Libs/Tables/item/item*.xml` (item definitions)
- `Data/IPL_GameData.pak` → `Libs/UI/Textures/Icons/` (DDS icons)
- `Localization/{Language}_xml.pak` → `text_ui_items.xml` (translations)

Default game path: `E:\SteamLibrary\steamapps\common\KingdomComeDeliverance2`  
Configurable via `settings.ini` or the in-app settings dialog.

## Build

PyInstaller spec: `kcd2ib.spec`. Output goes to `dist/`.
