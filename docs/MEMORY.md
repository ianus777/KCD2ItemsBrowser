# Memory Index

## Standing Instructions
- **Always mirror memory notes to the project docs folder** at `G:\My Drive\Projects\Python\KCD2ItemsBrowser\docs\` — every time a memory file is created or updated, the matching file in `docs\` must be updated too.

## UI Guidelines
- **Prefer icon-only square buttons** over text buttons wherever practical (toolbars, sidebars, headers)
- Icons are SVG-rendered via `svg_icon()` helper in `theme.py` — add new icons there as `_NAME_SVG` + `name_icon(size)` function
- Existing icons: `save_icon`, `plus_icon`, `rename_icon`, `delete_icon`, `copy_icon`
- Button size convention: 24×24px (sidebars), 26×26px (window headers)
- On-click feedback: briefly swap icon for "✓" text in green (`#4c4`), restore after 1500ms via `QTimer.singleShot`

- **Current version:** 1.5.0
- **Key files:** `constants.py` (APP_NAME, APP_VERSION, all PAK paths); `settings.py` (game path, file names, theme — reads/writes settings.ini)
- **Gear manager v2 format:** `{slots:{}, in_use:{}}` per gear set — auto-migrates v1 and renames legacy slot IDs (scabbard_left→weapon1_main, weapon_shield→weapon1_off, etc.)
- **Gear window groups:** HEAD / BODY / LEGS / OTHER (left pane) + WEAPONS / MISC / QUICK (right pane) — matches official KCD2 inventory layout
- **Dynamic slots:** belt `NumberOfQuickSlots` → weapon pair rows 1–4 visibility; pouch `NumberOfQuickSlots` → quick slot 1–4 visibility

- [Project overview](project_overview.md) — full architecture, file map, features, data model, build notes
- [Session history](project_sessions.md) — what was built/changed in each session
- [Localization system](project_localization.md) — why some languages show English text; mod PAKs override translation tables automatically
- [GitHub repository](project_github.md) — repo URL and git identity (ianus777)
