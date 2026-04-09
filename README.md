# KCD2 Items Browser

A desktop item browser for **Kingdom Come: Deliverance 2**, built with Python and PyQt6.

Browse, search, filter and collect all in-game items directly from the game's own data files — no third-party databases required.

![Dark UI theme with item icons and stat panel]

## Features

- **5 000+ items** loaded directly from the game's `Tables.pak`
- **Item icons** rendered from the game's DDS textures (BC7/DX10)
- **16 languages** — switch instantly between any language the game ships
- **Stats panel** with in-game RPG icons (attack, defense, charisma, noise…)
- **Effect panel** for potions and food — shows buff icon, duration, and parameters
- **Full attribute table** — every raw XML attribute, selectable and copyable (Ctrl+C)
- **Search & filter** — free text, item type, source file, quest-items-only
- **Collections** — create named lists, add items, persist to disk
- **Export** — visible items to CSV or JSON

## Requirements

- Kingdom Come: Deliverance 2 installed via Steam (default path or configurable)
- Python 3.11+
- PyQt6
- Pillow

```
pip install PyQt6 pillow
```

## Running

```
python main.py
```

or double-click `run.bat` on Windows.

## Game data paths

The app reads directly from your KCD2 installation:

| Data | File |
|------|------|
| Items | `Data/Tables.pak` → `Libs/Tables/item/item*.xml` |
| Icons | `Data/IPL_GameData.pak` → `Libs/UI/Textures/Icons/` |
| Translations | `Localization/{Language}_xml.pak` → `text_ui_items.xml` |

Default Steam path: `E:\SteamLibrary\steamapps\common\KingdomComeDeliverance2`
(edit `data_loader.py` and `icon_cache.py` to change the path)

## Project structure

```
main.py               # entry point
main_window.py        # PyQt6 UI
data_loader.py        # item XML parser + language loader
buff_loader.py        # buff/effect definitions
icon_cache.py         # DDS → QPixmap loader
collections_manager.py# named collections, persisted to collections.json
theme.py              # dark Fusion palette
run.bat               # Windows launcher
```

## License

MIT
