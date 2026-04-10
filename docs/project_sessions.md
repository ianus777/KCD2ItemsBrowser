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
