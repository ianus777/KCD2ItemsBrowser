---
name: Project overview
description: Full summary of KCD2 Items Browser — purpose, stack, architecture, features
type: project
---

# KCD2 Items Browser — Master Overview

A PyQt6 desktop app for browsing, searching, and collecting items from **Kingdom Come: Deliverance 2**.
Reads data directly from the game's PAK files (ZIP archives). No game modification needed.

## Purpose

- Browse all in-game items (armor, weapons, food, misc, etc.)
- Filter/search by name, type, source file, language, quest flag
- View full item stats + buff effects in a detail panel
- Organize items into named **collections**
- Build named **gear loadouts** (equipment sets) with slot constraint validation
- Export visible items to CSV

---

## Stack

- Python 3.11+, PyQt6, Pillow (DDS decoding), configparser (settings.ini)
- Entry point: `main.py` → `MainWindow` in `main_window.py`
- Build: PyInstaller, spec `kcd2ib.spec`, output to `dist/kcd2ib.exe`

---

## Game Data Sources

PAK files are ZIP archives read with `zipfile`. Paths configured in `settings.ini`:

| PAK | Contents used |
|-----|--------------|
| `Data/Tables.pak` | `Libs/Tables/item/item*.xml` — item definitions; `Libs/Tables/rpg/buff*.xml` — buff definitions; `Libs/Tables/item/equipment_slot.xml` — slot constraints |
| `Data/IPL_GameData.pak` | `Libs/UI/Textures/Icons/Items/*.dds` — item icons; `Libs/UI/Textures/Icons/Buffs/*.dds` — buff icons; `Libs/UI/Textures/Icons/RPG/*.dds` — stat icons |
| `Localization/{Lang}_xml.pak` | `text_ui_items.xml` — item display names and descriptions |

Default game path: `E:\SteamLibrary\steamapps\common\KingdomComeDeliverance2`

---

## File Map

| File | Role |
|------|------|
| `main.py` | Entry point — creates QApplication, applies theme, shows MainWindow |
| `main_window.py` | Main window: item table, filter bar, detail panel, sidebars, menus |
| `gear_window.py` | Gear loadout editor window (separate, non-modal) |
| `data_loader.py` | Parses item XMLs + ItemAlias entries; loads/applies translations |
| `buff_loader.py` | Loads buff definitions from rpg/buff*.xml |
| `icon_cache.py` | Lazy DDS→QPixmap loader from IPL_GameData.pak |
| `gear_manager.py` | Named loadouts persisted to `gears.json` |
| `collections_manager.py` | Named item collections persisted to `collections.json` |
| `settings.py` | Reads/writes `settings.ini`; single source of truth for paths + theme colors |
| `theme.py` | Dark Fusion palette + stylesheet applied at startup |
| `kcd2ib.spec` | PyInstaller build spec |
| `icon_image.jpeg` | App icon source image (knight helmet + shield + swords) |
| `icon.ico` | Multi-size icon generated from icon_image.jpeg (16/32/48/64/128/256px) |

---

## Persistent Data (local files)

| File | Contents |
|------|---------|
| `settings.ini` | game_dir, default_language, theme colors |
| `collections.json` | Named item collections: `{name: [item_id, ...]}` |
| `gears.json` | Named gear sets: `{name: {slot_id: item_id}}` |

---

## Main Window Layout

```
[Left sidebar 180px] | [Center: filter bar + item table] | [Right: detail panel 300px+]
```

**Left sidebar:**
- Top half: Collections sidebar (list of named collections, click to filter table)
- Bottom half: Gears sidebar (list of named gear sets, double-click to open gear window)

**Center:**
- Filter bar: search box, language dropdown, type dropdown, source file dropdown, quest-only checkbox
- Item table (sortable): icon, Type, Name, Display Name, Id
- Right-click context menu: add to collection, assign to gear slot

**Right (DetailPanel):**
- Item name + type + description
- Stats section (attack/defense/weight/price/etc.) with RPG icons
- Buffs section (if item has buffs) with buff icons
- Raw attributes table (all XML attrs, Ctrl+C to copy)
- Collections membership display

**Menu bar:**
- File → Export visible items… (Ctrl+E), Exit (Ctrl+Alt+X)
- Collections → New collection…
- Gear → Open Gear Window (Ctrl+G), New gear set…
- Help → About…

**About dialog:** version, Python/PyQt6 versions, platform, app dir, game data path, app icon displayed

---

## Item Data Model

```python
@dataclass
class Item:
    id: str           # UUID from XML
    name: str         # internal Name attribute
    item_type: str    # XML element tag: Armor, MeleeWeapon, Hood, Helmet, Food, etc.
    display_name: str # resolved from UIName translation key
    display_info: str # resolved from UIInfo translation key
    source_file: str  # which item*.xml it came from
    attrs: dict       # all raw XML attributes
```

**ItemAlias** support: `item.xml` contains `<ItemAlias>` elements (named/unique variants of base items, e.g. "Dagger of Astarte"). These are loaded in a second pass — they inherit `item_type` and filtering attrs (Clothing, Class, etc.) from the source item but carry their own `display_name`, `display_info`, `IconId`. This makes them searchable and assignable to slots correctly.

---

## Localization System

- Languages discovered by scanning `Localization/` folder for `*_xml.pak` files containing `text_ui_items.xml`
- `SKIP_PAKS` list excludes vanilla English base packs (mod overrides take priority)
- Selected language stored in `settings.ini`; changing language reloads all display names in-place
- Some languages may show English text if the mod/DLC PAK doesn't include a translation

---

## Icon System (IconCache)

- Lazy-loads from `IPL_GameData.pak`
- Indexes all `Libs/UI/Textures/Icons/Items/*_icon.dds` by lowercased icon_id
- DDS decoded by Pillow (handles BC7/DX10), converted to QPixmap via QImage
- `get(icon_id, size)` — item icons
- `get_from_folder(icon_id, folder, size)` — for buff/RPG/stat icons in subfolders
- Icons cached in memory after first load

---

## Collections

- `CollectionsManager` — `collections.json`, `{name: [item_id, ...]}`
- Create, rename, delete collections
- Add/remove items from collections via right-click context menu
- Click a collection in sidebar → filters main table to that collection
- "All items" clears collection filter

---

## Gear / Loadout System

See `project_gear_constraints.md` for full details on constraints.

- `GearManager` — `gears.json`, `{gear_name: {slot_id: item_id}}`
- `GearWindow` — separate floating window, opened from menu or sidebar
- Slots defined in `SLOT_DEFS` in `gear_window.py` (slot_id, label, group, allowed types, weapon classes, clothing includes/excludes)
- 3-pane layout: summary tree | left slot grid | right slot grid
- Summary tree: hierarchical view of occupied slots (Head > item name, Torso > item name, etc.), updates live
- Constraint violations shown as orange slot borders with tooltip explanation
- Status bar shows slot count + violation count

---

## UI Guidelines

- **Prefer icon-only square buttons** over text buttons wherever practical (toolbars, sidebars, headers)
- Icons are SVG-rendered via `svg_icon()` helper in `theme.py` — add new icons there as `_NAME_SVG` + `name_icon(size)` function
- Existing icons: `save_icon`, `plus_icon`, `rename_icon`, `delete_icon`
- Button size convention: 24×24px (sidebars), 26×26px (window headers)
- On-click feedback: briefly swap icon for "✓" text in green (`#4c4`), restore after 1500ms via `QTimer.singleShot`

---

## Build Notes

- `kcd2ib.spec` bundles: `main.py`, `settings.py`, `icon.svg`, `icon.ico`
- `icon.ico` generated from `icon_image.jpeg` using PyQt6 SVG renderer + Pillow
- Console disabled (`console=False`), UPX compression enabled
- Output: `dist/kcd2ib.exe`
