---
name: Session history
description: What was built/changed in each session
type: project
---

# Session History

## Session: ~2026-04 (reconstructed from code)
*Original planning session — lost, reconstructed by reverse engineering.*

Designed and built the entire application from scratch:
- `main.py`, `main_window.py`, `theme.py` — main window, dark Fusion theme
- `data_loader.py` — PAK/ZIP reading, XML parsing, translation system
- `buff_loader.py` — buff definitions from rpg/buff*.xml
- `icon_cache.py` — lazy DDS icon loader (Pillow BC7 decode → QPixmap)
- `collections_manager.py` — named item collections, persisted to collections.json
- `gear_manager.py` — named gear loadouts, persisted to gears.json
- `gear_window.py` — full gear editor: slot widgets, item picker dialog, constraint checking
- `settings.py` — settings.ini read/write
- `kcd2ib.spec` — PyInstaller build spec
- Gear slot constraints implemented: SLOT_CONSTRAINTS dict + _check_constraints() in gear_window.py
  (RequiresFilledSlot / RequiresEmptySlot from equipment_slot.xml)

## Session: 2026-04-10 — v1.1.0, v1.2.0

### v1.1.0
1. Menu: Quit → Exit (Ctrl+Alt+X)
2. Help → About dialog with version, platform info, app icon
3. App icon from icon_image.jpeg → icon.ico (multi-size)
4. ItemAlias support in data_loader.py (named items like "Dagger of Astarte")
5. Gear window summary tree (left pane, hierarchical occupied slots)

### v1.2.0
1. SVG icon system in theme.py: svg_icon(), save/plus/rename/delete icons
2. All sidebar/gear buttons replaced with icon-only square buttons
3. Save buttons added to Collections, Gears sidebars and Gear window
4. Explicit save on MainWindow close
5. GearWindow: independent language combobox for item name display
6. GearWindow: Close button at bottom
7. Torch / Flag slot added (MeleeWeapon Class 11)
8. ItemPickerDialog uses local translations
9. PolyForm Noncommercial 1.0.0 license added (Copyright Jozef Nižnanský)
10. kcd2ib.spec now tracked in git; icon.svg removed; .gitignore cleaned up
11. First successful .exe build (54MB, PyInstaller 6.19.0, Python 3.14.3)

## Session: 2026-04-11 — v1.4.0

### v1.4.0
1. **RPG stats summary** — gear window left pane extended: tree view + stats table below it
   - 7 rows: Def. Stab / Slash / Smash, Charisma, Noise, Visibility, Conspicuousness
   - Sums only items marked "in use"; rebuilt on every item assign/remove/toggle
   - Stats formula researched from `rpg_param.xml`: defense = weighted avg (0.25/slot), noise/visibility/charisma = additive
2. **"In use" toggle per slot** — `_InUseToggle` widget (✔ green / ✖ red, transparent) overlaid on upper-right corner of each filled slot icon
   - Persisted in `gears.json` under new `in_use` key per gear set (v2 format, auto-migrates v1)
   - Non-in-use items shown dimmed (#555) in the summary tree
3. **Item picker**: bracket now shows internal `Name` (e.g. `torch_weapon`) instead of item type — disambiguates identical display names
4. **`constants.py`** (new) — single source of truth for `APP_NAME`, `APP_VERSION`, all PAK paths (relative to game root) and all PAK-internal paths
5. **`settings.py`** — added `[files]` section: `gears_file` and `collections_file` (user-configurable filenames); `load()` now always writes back so new keys appear in `settings.ini` automatically
6. **`gear_manager.py`** — migrated to v2 JSON format `{slots:{}, in_use:{}}` with transparent v1→v2 migration on load; `gears_file` name read from settings
7. **`collections_manager.py`** — `collections_file` name read from settings instead of hardcoded
8. **`data_loader.py` / `icon_cache.py`** — PAK path strings imported from `constants.py`
9. **`main_window.py`** — `APP_NAME` and `APP_VERSION` imported from `constants.py`; no more hardcoded strings
10. **Tree group labels** (Head, Torso…) shown in light blue `#6aaacb` bold

## Session: 2026-04-11 (continued) — v1.5.1

### v1.5.1 — fixes & small additions
1. **PAK shared file access** (`pak_reader.py` new file) — app now works while the game is running. Used Windows `CreateFileW` with `FILE_SHARE_READ|WRITE|DELETE` so our read-only access is compatible with however the game holds the files open. `data_loader.py` and `icon_cache.py` both updated to use `open_pak()`.
2. **Main window search fixed** — `setFilterFixedString()` was bypassing our custom `filterAcceptsRow` haystack entirely (only visible table columns were searched). Replaced with `set_search()` + `invalidateFilter()` so all fields are searched: internal name, UUID, localised display name, item type, description, tags.
3. **Gear slot context menu** — right-clicking an occupied slot now shows **Copy ID** (copies item UUID to clipboard) above the existing **Remove item** entry.
4. **README rewritten** — prominent first-launch game path instructions; screenshots of main window and gear window added; outdated content removed.
5. **Warhorse reference images untracked** — `kcd2_clothing_slots.jpg` and `kcd2_slots_structure.jpg` removed from git, kept locally.
6. **Docs cleanup** — `project_gear_constraints.md` deleted (constraints removed in v1.5.0); `project_overview.md` fully updated to reflect v1.5.0 state.
7. **About dialog branding** — added *Alchemy Dump* as a clickable link (alchemydump.com); build date (`YYYY-MM-DD HH:MM`) embedded at PyInstaller build time via auto-generated `build_info.py` (gitignored); falls back to "development build" when running from source.

## Session: 2026-04-11 (continued) — v1.5.0

### v1.5.0
1. **Weapon slot redesign** — replaced flat scabbard/bow/crossbow/shield slots with 4 dynamic main|off pairs:
   - `weapon1_main` … `weapon4_main`: accepts all main-hand weapons (melee classes 1–7, 16 + ranged classes 9, 10, 14, 15)
   - `weapon1_off` … `weapon4_off`: default = shields; picker switches to Ammo when main is bow or crossbow
   - Pair rows 2–4 start hidden — revealed by belt's `NumberOfQuickSlots`
   - Constraint warnings: bow+non-ammo / crossbow+non-ammo / ammo-without-ranged
2. **MISC group** (new) — standalone Dagger and Torch/Flag slots (quiver removed — arrows/bolts live in off-hand)
3. **QUICK group** — reduced from 6 to 4 slots; visibility driven by pouch's `NumberOfQuickSlots`
4. **Inventory groups reorganised** to match official KCD2 player-facing layout (both diagrams):
   - **HEAD**: Helmet, Coif, Hood, Hat/Cap, Coif cap, Collar, Ring, Necklace
   - **BODY**: Coat, Chest plate, Chainmail, Gambeson, Shirt, Arm guards, Gloves
   - **LEGS**: Hose, Leg padding, Cuisses, Boots/Shoes, Spurs
   - **OTHER**: Belt, Pouch
   - Left pane: HEAD, BODY, LEGS, OTHER — Right pane: WEAPONS, MISC, QUICK
5. **All armor layer constraints removed** — no more orange warnings for layering order
6. **Weapon pair slot alignment fixed** — each pair row now uses `QGridLayout` matching column distribution of all other groups
7. **Splitter double-click reset** — double-clicking either splitter handle sets the two slot panes to 50/50 width; tree/stats pane stays unchanged
8. **RPG stats value column** now uses `ResizeToContents` (labels) + `Stretch` (values) instead of hardcoded 78 px — values stay visible at any pane width
9. **`gear_manager.py` migration map** extended: `scabbard_left`/`weapon_bow`/`weapon_crossbow` → `weapon1_main`, `weapon_shield` → `weapon1_off`, `weapon_quiver`/`quick_5`/`quick_6` dropped

## Session: 2026-04-11 (continued) — weapon slot redesign

### Weapon slot redesign (committed, not yet versioned)
1. **WEAPONS group** — replaced flat slot layout with 4 dynamic main|off pairs:
   - `weapon1_main` … `weapon4_main`: accepts all main-hand weapons (melee classes 1–7, 16 + ranged classes 9, 10, 14, 15)
   - `weapon1_off` … `weapon4_off`: default = shields; picker switches to Ammo when main is bow or crossbow
   - Pair rows 2–4 start hidden — `_update_dynamic_slots()` reveals them based on belt's `NumberOfQuickSlots`
2. **MISC group** (new) — standalone Dagger, Torch/Flag, Quiver slots
3. **QUICK group** — reduced from 6 to 4 slots; slot visibility driven by pouch's `NumberOfQuickSlots` (was always 6)
4. **Dynamic slot helpers** (new methods on GearWindow):
   - `_get_belt_slots()` / `_get_pouch_slots()` — read `NumberOfQuickSlots` from equipped belt/pouch
   - `_update_dynamic_slots()` — called on load, and when belt/pouch slot changes
   - `_get_off_slot_def(pair_num)` — returns `_OFF_SHIELD_SD` or `_OFF_AMMO_SD` based on main-hand item
5. **Off-hand picker** — `_on_slot_clicked` detects off-hand slots and opens picker with dynamically chosen slot_def (shields vs ammo)
6. **Weapon pair constraints** in `_check_constraints()`:
   - bow + non-ammo off-hand → warning "off hand must hold arrows"
   - crossbow + non-ammo off-hand → warning "off hand must hold bolts"
   - ammo off-hand + non-ranged main → warning "requires bow/crossbow in main hand"
7. **gear_manager.py migration**: `_SLOT_RENAME` dict renames legacy slot IDs on load — `scabbard_left`/`weapon_bow`/`weapon_crossbow` → `weapon1_main`, `weapon_shield` → `weapon1_off`, `quick_5`/`quick_6` removed

## Session: 2026-04-10 — v1.3.0

### v1.3.0
1. **Console command generator** — bottom pane of detail panel restructured into a `QTabWidget`:
   - Tab 1: "All Attributes" — existing key/value table, unchanged
   - Tab 2: "Commands" — grid with one command per row:
     - *Spawn one*: `wh_cheat_additem {item.name}` + copy button
     - *Spawn many*: `wh_cheat_additem {item.name} {qty}` + qty spinbox (default 10, range 1–999) + copy button
2. **Copy icon** added to `theme.py` (`_COPY_SVG` + `copy_icon()`) — two overlapping pages, blue palette matching save icon
3. Copy buttons use icon-only 24×24 square + ✓ green flash feedback (same pattern as save buttons)
4. Command fields update live when item is selected or qty spinbox changes; cleared when no item selected
