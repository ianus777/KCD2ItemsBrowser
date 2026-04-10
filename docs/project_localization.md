---
name: KCD2 localization system
description: How KCD2 localization works and why some languages show English text
type: project
---

Western European languages (Italian, German, Polish, etc.) only translate ~1295 of ~5100 item names in their `text_ui_items.xml` — the rest are identical to English. This is intentional: Warhorse shipped placeholder English text, and full translations are expected to be delivered via mods that override those PAK files.

**Why:** The localization system supports mod overrides — a mod can ship its own PAK in the Localization folder that substitutes translation tables.

**How to apply:** The browser already handles this correctly — it scans whatever PAKs are present, so mod-supplied translations will be picked up automatically. No code change needed.
