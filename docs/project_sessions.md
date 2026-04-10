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

## Session: 2026-04-10 — v1.1.0

### Features added:
1. **Menu: Quit → Exit** with shortcut Ctrl+Alt+X (was Ctrl+Q)
2. **Help → About dialog** — version 1.0 Build 2, Python/PyQt6/platform info, app dir, game data path, app icon displayed top-right
3. **App icon** — created `icon.svg` (medieval sword + haze), then user provided `icon_image.jpeg` (knight helmet + shield + crossed swords); generated `icon.ico` multi-size from JPEG; wired into window and .spec
4. **ItemAlias support** in `data_loader.py` — unique/named items (e.g. "Dagger of Astarte") now load correctly via two-pass parsing; they inherit source item's type+filtering attrs but show their own display name
5. **Gear window summary tree** — QTreeWidget pane on left of gear window showing occupied slots grouped by body part (Head, Torso, etc.); updates live on slot assign/remove; window widened to 900px
