---
name: Gear slot constraints
description: Layer/prerequisite constraints for the gear loadout editor, implemented in gear_window.py
type: project
---

Slot constraints from `equipment_slot.xml` (inside `Tables.pak`) were implemented in a previous session and are fully working in `gear_window.py`.

- `SLOT_CONSTRAINTS` dict (line 209) — hardcoded `requires_filled` / `requires_empty` rules
- `_check_constraints()` (line 721) — called on every slot change, marks violating slots orange
- `SlotWidget.set_warning()` — shows orange border + tooltip on violation
- Status bar shows count of active violations

**Why:** KCD2's layering system requires e.g. padded coif before helmet, padded trousers before leg armor, boots before spurs. Data sourced from `Libs/Tables/item/equipment_slot.xml` inside `Tables.pak` (`RequiresFilledSlot` / `RequiresEmptySlot` attributes).

**How to apply:** When touching gear slot logic, constraints live in `gear_window.py`, not `gear_manager.py`.

### Full constraint table (from equipment_slot.xml):

| Slot | Rule | Requires |
|------|------|---------|
| `head_helmet` | requires_filled | `head_coif_padded` |
| `head_cap` | requires_empty | `head_coif_padded` |
| `body_chainmail` | requires_filled | `body_cloth_padded` |
| `body_plate` | requires_filled | `body_cloth_padded` |
| `sleeves` | requires_filled | `body_cloth_padded` |
| `leg_armor` | requires_filled | `leg_trousers_padded` |
| `spur` | requires_filled | `boot` |
| `horse_torso` | requires_filled | `horse_saddle` |
