"""
Gear window — equipment loadout editor for KCD2 Items Browser.

Slot definitions and layer constraints come directly from the game's
equipment_slot.xml (Tables.pak).  Item filtering uses the Clothing
attribute prefix so each slot's picker shows only compatible items.
"""

from __future__ import annotations

from typing import Optional

from PyQt6.QtCore import QEvent, Qt, QTimer, pyqtSignal
from PyQt6.QtGui import QColor, QFont, QIcon
from theme import save_icon, plus_icon, rename_icon, delete_icon
from data_loader import load_translations
from PyQt6.QtWidgets import (
    QAbstractItemView,
    QApplication,
    QCheckBox,
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QFrame,
    QGridLayout,
    QGroupBox,
    QHBoxLayout,
    QInputDialog,
    QLabel,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QMenu,
    QMessageBox,
    QPushButton,
    QScrollArea,
    QSplitter,
    QTableWidget,
    QTableWidgetItem,
    QTreeWidget,
    QTreeWidgetItem,
    QVBoxLayout,
    QWidget,
)

from data_loader import Item
from icon_cache import IconCache
from gear_manager import GearManager


# ── slot definitions ──────────────────────────────────────────────────────────
# Each tuple:
#   slot_id            — matches equipment_slot.xml Name attribute
#   display_label      — shown in the UI
#   group              — section header
#   allowed_item_types — set of item_type (XML element tag) values
#   weapon_classes     — set of int Class values (empty = no class filter)
#   clothing_includes  — Clothing attr must startswith one of these (empty = no filter)
#   clothing_excludes  — Clothing attr must NOT startswith any of these (empty = no exclusions)
#
# Clothing values are prefixes; items carry e.g. Clothing="BascinetOpen01_m02"
# so checking startswith("BascinetOpen") is sufficient.

_SD = tuple  # type alias for readability

SLOT_DEFS: list[_SD] = [
    # ── HEAD (diagram: Helmet, Coif, Hood, Collar, Ring, Necklace + hat/cap) ──
    ("head_helmet",      "Helmet",        "HEAD",
     {"Helmet"},         set(), frozenset(), frozenset()),

    # Mail / padded coif — goes under a helmet; required by helmet constraint
    ("head_coif_padded", "Coif",          "HEAD",
     {"Armor"},          set(), frozenset({"CoifSmall", "CoifLarge", "CoifMail"}), frozenset()),

    ("head_hood",        "Hood",          "HEAD",
     {"Hood"},           set(), frozenset(), frozenset()),

    # Hat / cap — mutually exclusive with coif (no padded coif allowed)
    ("head_cap",         "Hat / Cap",     "HEAD",
     {"Armor"},          set(),
     frozenset({"Cap", "F_Hood", "F_Bonnet", "F_CapAndWimple",
                "F_Hat", "F_HoodOpen", "F_Veil", "F_VeilAndWimple"}),
     frozenset()),

    # Coif cap — simple padded skullcap worn under a mail coif
    ("head_coif",        "Coif cap",      "HEAD",
     {"Armor"},          set(), frozenset({"CoifCap"}), frozenset()),

    ("collar",           "Collar",        "HEAD",
     {"Armor"},          set(), frozenset({"Collar"}), frozenset()),

    ("ring",             "Ring",          "HEAD",
     {"Armor"},          set(), frozenset({"Ring"}), frozenset()),

    ("necklace",         "Necklace",      "HEAD",
     {"Armor"},          set(), frozenset({"Necklace"}), frozenset()),

    # ── BODY (diagram: Coat, Chest plate, Chainmail, Gambeson, Sleeves, Gloves)
    # Outermost → innermost order; shirt added as base layer
    ("body_coat",        "Coat / Cloak",  "BODY",
     {"Armor"},          set(), frozenset({"Coat", "Waffenrock"}), frozenset()),

    # Chest plate / brigandine (requires gambeson)
    ("body_plate",       "Chest plate",   "BODY",
     {"Armor"},          set(),
     frozenset({"Brigandine", "BrigandineAlberich", "Cuirass"}),
     frozenset({"BrigandineArm"})),

    # Mail hauberk (requires gambeson)
    ("body_chainmail",   "Chainmail",     "BODY",
     {"Armor"},          set(), frozenset({"MailShort", "MailLong"}), frozenset()),

    # Gambeson / pourpoint — padded layer under chainmail / plate
    ("body_cloth_padded","Gambeson",      "BODY",
     {"Armor"},          set(),
     frozenset({"GambesonShort", "GambesonLong", "GambesonShortKomar", "Caftan"}),
     frozenset()),

    # Shirt / tunic — innermost cloth layer
    ("body_cloth",       "Shirt",         "BODY",
     {"Armor"},          set(),
     frozenset({"TunicShort", "TunicLong", "F_SimpleDress", "F_Smock", "Habit"}),
     frozenset()),

    # Arm guards / vambraces (requires gambeson)
    ("sleeves",          "Arm guards",    "BODY",
     {"Armor"},          set(), frozenset({"BrigandineArm", "ArmPlate"}), frozenset()),

    ("gloves",           "Gloves",        "BODY",
     {"Armor"},          set(), frozenset({"Gloves", "Gauntlets", "HandWrap"}), frozenset()),

    # ── LEGS (diagram: Hose, Cuisses, Shoes, Spurs + leg padding layer) ───────
    ("leg_trousers",     "Hose",          "LEGS",
     {"Armor"},          set(),
     frozenset({"HoseJoined", "HoseLoose", "HoseSeparate"}),
     frozenset()),

    # Padded / mail leg protection — required by leg plate
    ("leg_trousers_padded", "Leg padding", "LEGS",
     {"Armor"},          set(), frozenset({"LegsPadded", "LegsChain"}), frozenset()),

    # Plate / brigandine for legs (diagram: Cuisses)
    ("leg_armor",        "Cuisses",       "LEGS",
     {"Armor"},          set(), frozenset({"LegsBrigandine", "LegsPlate"}), frozenset()),

    ("boot",             "Boots / Shoes", "LEGS",
     {"Armor"},          set(), frozenset({"BootsAnkle", "BootsKnee", "Shoes"}), frozenset()),

    ("spur",             "Spurs",         "LEGS",
     {"Armor"},          set(), frozenset({"Spurs"}), frozenset()),

    # ── OTHER (diagram: Belt, Pouch) ──────────────────────────────────────────
    ("belt",             "Belt",          "OTHER",
     {"QuickSlotContainer"}, set(), frozenset({"Belt"}), frozenset()),

    ("pouch",            "Pouch",         "OTHER",
     {"QuickSlotContainer"}, set(), frozenset({"Pouch"}), frozenset()),

    # ── WEAPONS (4 pairs; pair visibility driven by belt NumberOfQuickSlots) ────
    # Main hand: one-/two-hand swords, axe, mace, sabre, hunting sword,
    #            halberd/oversized, training weapon, bow, crossbow variants.
    # Off hand default: shields — picker switches dynamically to ammo when
    # main hand holds a ranged weapon (bow → arrows, crossbow → bolts).
    ("weapon1_main", "Main 1", "WEAPONS",
     {"MeleeWeapon", "MissileWeapon"}, {1, 2, 3, 4, 5, 6, 7, 9, 10, 14, 15, 16},
     frozenset(), frozenset()),
    ("weapon1_off",  "Off 1",  "WEAPONS",
     {"MeleeWeapon"}, {8, 17}, frozenset(), frozenset()),

    ("weapon2_main", "Main 2", "WEAPONS",
     {"MeleeWeapon", "MissileWeapon"}, {1, 2, 3, 4, 5, 6, 7, 9, 10, 14, 15, 16},
     frozenset(), frozenset()),
    ("weapon2_off",  "Off 2",  "WEAPONS",
     {"MeleeWeapon"}, {8, 17}, frozenset(), frozenset()),

    ("weapon3_main", "Main 3", "WEAPONS",
     {"MeleeWeapon", "MissileWeapon"}, {1, 2, 3, 4, 5, 6, 7, 9, 10, 14, 15, 16},
     frozenset(), frozenset()),
    ("weapon3_off",  "Off 3",  "WEAPONS",
     {"MeleeWeapon"}, {8, 17}, frozenset(), frozenset()),

    ("weapon4_main", "Main 4", "WEAPONS",
     {"MeleeWeapon", "MissileWeapon"}, {1, 2, 3, 4, 5, 6, 7, 9, 10, 14, 15, 16},
     frozenset(), frozenset()),
    ("weapon4_off",  "Off 4",  "WEAPONS",
     {"MeleeWeapon"}, {8, 17}, frozenset(), frozenset()),

    # ── MISC weapons ─────────────────────────────────────────────────────────
    ("weapon_dagger", "Dagger",     "MISC",
     {"MeleeWeapon"}, {0},  frozenset(), frozenset()),
    ("weapon_torch",  "Torch/Flag", "MISC",
     {"MeleeWeapon"}, {11}, frozenset(), frozenset()),

    # ── QUICK SLOTS (1-4; visibility driven by pouch NumberOfQuickSlots) ─────
    ("quick_1", "Quick 1", "QUICK",
     {"Ointment","Food","Herb","CraftingMaterial","MiscItem","AlchemyIngredient","Poison"},
     set(), frozenset(), frozenset()),
    ("quick_2", "Quick 2", "QUICK",
     {"Ointment","Food","Herb","CraftingMaterial","MiscItem","AlchemyIngredient","Poison"},
     set(), frozenset(), frozenset()),
    ("quick_3", "Quick 3", "QUICK",
     {"Ointment","Food","Herb","CraftingMaterial","MiscItem","AlchemyIngredient","Poison"},
     set(), frozenset(), frozenset()),
    ("quick_4", "Quick 4", "QUICK",
     {"Ointment","Food","Herb","CraftingMaterial","MiscItem","AlchemyIngredient","Poison"},
     set(), frozenset(), frozenset()),
]

# Convenience: slot_id → label for readable constraint messages
_SLOT_LABEL: dict[str, str] = {sd[0]: sd[1] for sd in SLOT_DEFS}


# Armor layer constraints removed — players equip freely without warnings.
# Weapon-pair constraints (bow→arrows, xbow→bolts) are still checked in code.
SLOT_CONSTRAINTS: dict[str, dict[str, list[str]]] = {}

# Group → number of columns in the slot grid
_GROUP_COLS: dict[str, int] = {
    "HEAD":    2,   # 8 slots → 4 rows
    "BODY":    2,   # 7 slots → 4 rows
    "LEGS":    2,   # 5 slots → 3 rows
    "OTHER":   2,   # 2 slots → 1 row
    "WEAPONS": 2,   # pairs: main | off  (built as dynamic row containers)
    "MISC":    2,   # dagger | torch
    "QUICK":   2,   # 2-column grid (built with dynamic show/hide)
}

_LEFT_GROUPS  = ["HEAD", "BODY", "LEGS", "OTHER"]
_RIGHT_GROUPS = ["WEAPONS", "MISC", "QUICK"]

# Slot widget visual dimensions
_SLOT_W    = 80
_SLOT_H    = 98
_SLOT_ICON = 58

# RPG stats shown in the summary table (attr_key, display_label, is_int)
_RPG_STATS: list[tuple[str, str, bool]] = [
    ("DefenseStab",     "Def. Stab",   True),
    ("DefenseSlash",    "Def. Slash",  True),
    ("DefenseSmash",    "Def. Smash",  True),
    ("Charisma",        "Charisma",    True),
    ("Noise",           "Noise",       False),
    ("Visibility",      "Visibility",  False),
    ("Conspicuousness", "Conspic.",    False),
]


# ── item compatibility check ──────────────────────────────────────────────────

def _item_fits_slot(item: Item, slot_def: _SD) -> bool:
    """Return True if the item is compatible with the slot definition."""
    _, _label, _grp, allowed_types, weapon_classes, cloth_inc, cloth_exc = slot_def

    if item.item_type not in allowed_types:
        return False

    if weapon_classes:
        try:
            if int(item.attrs.get("Class", "-1")) not in weapon_classes:
                return False
        except (ValueError, TypeError):
            return False

    if cloth_inc:
        clothing = item.attrs.get("Clothing", "")
        if not any(clothing.startswith(p) for p in cloth_inc):
            return False
        if cloth_exc and any(clothing.startswith(p) for p in cloth_exc):
            return False

    return True


# ── InUseToggle ───────────────────────────────────────────────────────────────

class _InUseToggle(QLabel):
    """Tiny clickable ✔/✖ label used as an in-use toggle on slot widgets."""

    toggled = pyqtSignal(bool)

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self._checked = True
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self._refresh()

    def _refresh(self) -> None:
        if self._checked:
            self.setText("✔")
            self.setStyleSheet(
                "color: #4c4; background: transparent;"
                " font-size: 9pt; font-weight: bold;"
            )
        else:
            self.setText("✖")
            self.setStyleSheet(
                "color: #c44; background: transparent;"
                " font-size: 9pt; font-weight: bold;"
            )

    def isChecked(self) -> bool:
        return self._checked

    def setChecked(self, value: bool) -> None:
        self._checked = value
        self._refresh()

    def mousePressEvent(self, event) -> None:
        if event.button() == Qt.MouseButton.LeftButton:
            self._checked = not self._checked
            self._refresh()
            self.toggled.emit(self._checked)
        # intentionally not calling super() — prevents event reaching SlotWidget


# ── SlotWidget ────────────────────────────────────────────────────────────────

class SlotWidget(QFrame):
    """Single equipment slot cell — clickable, shows icon + label."""

    clicked          = pyqtSignal(str)        # slot_id on left-click
    remove_requested = pyqtSignal(str)        # slot_id on right-click → remove
    in_use_changed   = pyqtSignal(str, bool)  # slot_id, new value

    def __init__(self, slot_id: str, label: str, parent=None) -> None:
        super().__init__(parent)
        self._slot_id       = slot_id
        self._slot_label    = label
        self._item: Optional[Item] = None
        self._warning: str  = ""
        self._resolved_name: str = ""
        self._setup_ui()
        self._refresh_style()

    def _setup_ui(self) -> None:
        self.setFixedSize(_SLOT_W, _SLOT_H)
        self.setCursor(Qt.CursorShape.PointingHandCursor)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(4, 4, 4, 2)
        layout.setSpacing(2)

        self._icon_lbl = QLabel()
        self._icon_lbl.setFixedSize(_SLOT_ICON, _SLOT_ICON)
        self._icon_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._icon_lbl.setStyleSheet("background: #1e1e1e; border-radius: 4px;")
        layout.addWidget(self._icon_lbl, alignment=Qt.AlignmentFlag.AlignHCenter)

        self._text_lbl = QLabel(self._slot_label)
        self._text_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._text_lbl.setWordWrap(True)
        self._text_lbl.setMaximumWidth(_SLOT_W - 6)
        f = QFont()
        f.setPointSize(7)
        self._text_lbl.setFont(f)
        layout.addWidget(self._text_lbl)

        # "In use" toggle — overlaid on upper-right corner of the icon
        self._cb = _InUseToggle(self)
        self._cb.setVisible(False)
        self._cb.setToolTip("In use — include in RPG stats")
        self._cb.setGeometry(_SLOT_W - 17, 3, 14, 14)
        self._cb.toggled.connect(self._on_cb_toggled)

    def _refresh_style(self) -> None:
        filled = self._item is not None
        if self._warning:
            border_color = "#c87800"
            bg_color     = "#2a1800"
        elif filled:
            border_color = "#3a5a78"
            bg_color     = "#1a2535"
        else:
            border_color = "#2e2e2e"
            bg_color     = "#181818"

        self.setStyleSheet(
            f"SlotWidget {{ border: 1px solid {border_color}; border-radius: 4px;"
            f" background: {bg_color}; }}"
            f"SlotWidget:hover {{ border-color: {'#e09000' if self._warning else ('#5080aa' if filled else '#444')}; }}"
        )
        if self._warning:
            self._text_lbl.setStyleSheet("color: #c87800; font-size: 7pt;")
        elif filled:
            self._text_lbl.setStyleSheet("color: #ccc; font-size: 7pt;")
        else:
            self._text_lbl.setStyleSheet("color: #555; font-size: 7pt;")

    # ── public API ─────────────────────────────────────────────────────────────

    def set_item(self, item: Optional[Item], pixmap, display_name: str = "") -> None:
        self._item = item
        self._warning = ""  # clear warning on item change; caller re-checks constraints
        if item is None:
            self._resolved_name = ""
            self._icon_lbl.clear()
            self._icon_lbl.setText("+")
            self._icon_lbl.setStyleSheet(
                "background: #1e1e1e; border-radius: 4px; color: #333; font-size: 18pt;"
            )
            self._text_lbl.setText(self._slot_label)
            self.setToolTip(f"{self._slot_label}  —  click to assign item")
            self._cb.setVisible(False)
        else:
            self._resolved_name = display_name or item.display_name or item.name
            if pixmap:
                self._icon_lbl.setPixmap(pixmap)
                self._icon_lbl.setStyleSheet("background: #1e1e1e; border-radius: 4px;")
            else:
                self._icon_lbl.clear()
                self._icon_lbl.setText(item.name[:2].upper())
                self._icon_lbl.setStyleSheet(
                    "background: #1e1e1e; border-radius: 4px; color: #aaa; font-size: 10pt;"
                )
            self._text_lbl.setText(self._resolved_name)
            self.setToolTip(f"{self._slot_label}\n{self._resolved_name}\nRight-click to remove")
            self._cb.setVisible(True)
        self._refresh_style()

    def set_in_use(self, value: bool) -> None:
        """Set in-use state without emitting signal (used during load)."""
        self._cb.blockSignals(True)
        self._cb.setChecked(value)
        self._cb.blockSignals(False)

    @property
    def in_use(self) -> bool:
        return self._cb.isChecked() if self._item is not None else False

    def _on_cb_toggled(self, checked: bool) -> None:
        self.in_use_changed.emit(self._slot_id, checked)

    def set_warning(self, message: str) -> None:
        """Overlay a warning state (orange border) without clearing the item."""
        self._warning = message
        self._refresh_style()
        if message:
            self.setToolTip(
                f"⚠  {message}"
                + (f"\n\n{self._slot_label}: {self._resolved_name}" if self._resolved_name else "")
            )
        else:
            if self._item:
                self.setToolTip(f"{self._slot_label}\n{self._resolved_name}\nRight-click to remove")
            else:
                self.setToolTip(f"{self._slot_label}  —  click to assign item")

    # ── interaction ────────────────────────────────────────────────────────────

    def mousePressEvent(self, event) -> None:
        if event.button() == Qt.MouseButton.LeftButton:
            self.clicked.emit(self._slot_id)
        super().mousePressEvent(event)

    def contextMenuEvent(self, event) -> None:
        menu = QMenu(self)
        if self._item:
            copy_act = menu.addAction("Copy ID")
            menu.addSeparator()
            rm_act   = menu.addAction("Remove item")
            action = menu.exec(event.globalPos())
            if action == copy_act:
                QApplication.clipboard().setText(self._item.id)
            elif action == rm_act:
                self.remove_requested.emit(self._slot_id)
        else:
            assign_act = menu.addAction("Assign item…")
            action = menu.exec(event.globalPos())
            if action == assign_act:
                self.clicked.emit(self._slot_id)


# ── ItemPickerDialog ──────────────────────────────────────────────────────────

class ItemPickerDialog(QDialog):
    """Modal dialog: pick an item from all items compatible with a given slot."""

    def __init__(
        self,
        slot_def: _SD,
        all_items: list[Item],
        icons: IconCache,
        translations: dict[str, str] | None = None,
        parent=None,
    ) -> None:
        super().__init__(parent)
        _, slot_label, *_ = slot_def
        self.setWindowTitle(f"Assign item — {slot_label}")
        self.resize(560, 500)

        self._icons = icons
        self._translations = translations or {}
        self._selected_item: Optional[Item] = None

        # Pre-filter candidates using the slot compatibility function
        self._all_candidates = [i for i in all_items if _item_fits_slot(i, slot_def)]
        self._filtered = list(self._all_candidates)

        self._setup_ui()
        self._rebuild_list()

    def _setup_ui(self) -> None:
        layout = QVBoxLayout(self)

        info = QLabel(f"<i>{len(self._all_candidates)} compatible items</i>")
        info.setStyleSheet("color: #888;")
        layout.addWidget(info)

        self._search = QLineEdit()
        self._search.setPlaceholderText("Search by name, internal name or Id…")
        self._search.setClearButtonEnabled(True)
        self._search.textChanged.connect(self._on_search)
        layout.addWidget(self._search)

        self._list = QListWidget()
        from PyQt6.QtCore import QSize
        self._list.setIconSize(QSize(32, 32))
        self._list.itemDoubleClicked.connect(self._accept_selection)
        layout.addWidget(self._list)

        self._count_lbl = QLabel()
        self._count_lbl.setStyleSheet("color: #666; font-size: 8pt;")
        layout.addWidget(self._count_lbl)

        btns = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel
        )
        btns.accepted.connect(self._accept_selection)
        btns.rejected.connect(self.reject)
        layout.addWidget(btns)

    def _resolved(self, item: Item) -> str:
        key = item.attrs.get("UIName", "")
        return self._translations.get(key) or item.display_name or item.name

    def _rebuild_list(self) -> None:
        self._list.clear()
        for item in self._filtered:
            name = self._resolved(item)
            lw = QListWidgetItem(f"{name}   [{item.name}]")
            lw.setData(Qt.ItemDataRole.UserRole, item)
            px = self._icons.get(item.attrs.get("IconId", ""), 32)
            if px:
                lw.setIcon(QIcon(px))
            self._list.addItem(lw)
        self._count_lbl.setText(
            f"Showing {len(self._filtered)} of {len(self._all_candidates)}"
        )

    def _on_search(self, text: str) -> None:
        t = text.lower().strip()
        if not t:
            self._filtered = list(self._all_candidates)
        else:
            self._filtered = [
                i for i in self._all_candidates
                if t in i.name.lower()
                or t in i.id.lower()
                or t in self._resolved(i).lower()
            ]
        self._rebuild_list()

    def _accept_selection(self) -> None:
        sel = self._list.currentItem()
        if sel:
            self._selected_item = sel.data(Qt.ItemDataRole.UserRole)
            self.accept()

    @property
    def selected_item(self) -> Optional[Item]:
        return self._selected_item


# ── Off-hand picker slot defs ─────────────────────────────────────────────────
# Not in SLOT_DEFS — used only by the picker dialog, chosen dynamically
# based on what is currently equipped in the corresponding main-hand slot.
_OFF_SHIELD_SD: _SD = (
    "_off_shield", "Off hand (Shield)", "WEAPONS",
    {"MeleeWeapon"}, {8, 17}, frozenset(), frozenset(),
)
_OFF_AMMO_SD: _SD = (
    # Accepts all Ammo items.  Arrows vs bolts are not yet distinguished by
    # a known class attribute; the picker shows all ammo and the player picks.
    "_off_ammo", "Off hand (Ammo)", "WEAPONS",
    {"Ammo"}, set(), frozenset(), frozenset(),
)


# ── GearWindow ────────────────────────────────────────────────────────────────

class GearWindow(QWidget):
    """Stand-alone equipment loadout window (non-modal, stays open)."""

    gear_changed = pyqtSignal()

    def __init__(
        self,
        gear_mgr: GearManager,
        all_items: list[Item],
        icons: IconCache,
        languages: list[tuple] | None = None,
        current_lang_idx: int = 0,
        parent=None,
    ) -> None:
        super().__init__(parent, Qt.WindowType.Window)
        self.setWindowTitle("Gear")
        self.resize(920, 680)

        self._mgr           = gear_mgr
        self._all_items     = all_items
        self._icons         = icons
        self._items_by_id   = {i.id: i for i in all_items}
        self._languages     = languages or []
        self._translations: dict[str, str] = {}
        self._current_gear: Optional[str] = None
        self._slot_widgets: dict[str, SlotWidget] = {}
        self._slot_defs:    dict[str, _SD]        = {sd[0]: sd for sd in SLOT_DEFS}
        self._weapon_pair_rows:   list = []   # QWidget containers for pairs 1-4
        self._quick_slot_widgets: list = []   # SlotWidget refs for quick_1..4

        self._setup_ui()
        # Initialise language combo without triggering a reload (blockSignals)
        if self._languages:
            self._lang_combo.blockSignals(True)
            for label, _ in self._languages:
                self._lang_combo.addItem(label)
            idx = max(0, min(current_lang_idx, len(self._languages) - 1))
            self._lang_combo.setCurrentIndex(idx)
            self._lang_combo.blockSignals(False)
            self._load_translations_for(idx)
        self._refresh_gear_combo()

    # ── language helpers ───────────────────────────────────────────────────────

    def _load_translations_for(self, index: int) -> None:
        if 0 <= index < len(self._languages):
            _, pak_path = self._languages[index]
            self._translations = load_translations(pak_path)
        else:
            self._translations = {}

    def _on_lang_change(self, index: int) -> None:
        self._load_translations_for(index)
        self._load_gear(self._current_gear)

    def _display_name(self, item: Item) -> str:
        """Resolve item display name using the gear window's local translations."""
        key = item.attrs.get("UIName", "")
        return self._translations.get(key) or item.display_name or item.name

    # ── construction ───────────────────────────────────────────────────────────

    def _setup_ui(self) -> None:
        root = QVBoxLayout(self)
        root.setContentsMargins(8, 8, 8, 8)
        root.setSpacing(6)

        # Header
        header = QHBoxLayout()
        header.addWidget(QLabel("<b>Gear set:</b>"))

        self._gear_combo = QComboBox()
        self._gear_combo.setMinimumWidth(160)
        self._gear_combo.currentIndexChanged.connect(self._on_gear_selected)
        header.addWidget(self._gear_combo)

        for icon, tooltip, callback in [
            (plus_icon(13),   "New gear set",    self._new_gear),
            (rename_icon(13), "Rename gear set", self._rename_gear),
            (delete_icon(13), "Delete gear set", self._delete_gear),
        ]:
            btn = QPushButton()
            btn.setIcon(icon)
            btn.setFixedSize(26, 26)
            btn.setToolTip(tooltip)
            btn.clicked.connect(callback)
            header.addWidget(btn)

        header.addStretch()

        header.addWidget(QLabel("Lang:"))
        self._lang_combo = QComboBox()
        self._lang_combo.setMinimumWidth(90)
        self._lang_combo.setToolTip("Display language for item names")
        self._lang_combo.currentIndexChanged.connect(self._on_lang_change)
        header.addWidget(self._lang_combo)

        self._save_btn = QPushButton()
        self._save_btn.setIcon(save_icon(13))
        self._save_btn.setFixedSize(26, 26)
        self._save_btn.setToolTip("Save gear sets now")
        self._save_btn.clicked.connect(self._save_now)
        header.addWidget(self._save_btn)
        root.addLayout(header)
        root.addWidget(_hline())

        # Slot grid area
        splitter = QSplitter(Qt.Orientation.Horizontal)
        root.addWidget(splitter, stretch=1)

        # ── Left pane: summary tree + stats table ────────────────────────────
        left_widget = QWidget()
        left_layout = QVBoxLayout(left_widget)
        left_layout.setContentsMargins(0, 0, 0, 0)
        left_layout.setSpacing(4)

        self._tree = QTreeWidget()
        self._tree.setHeaderHidden(True)
        self._tree.setIndentation(14)
        self._tree.setMinimumWidth(60)
        self._tree.setStyleSheet("""
            QTreeWidget {
                background: #161616;
                border: none;
                font-size: 8pt;
            }
            QTreeWidget::item {
                padding: 1px 2px;
            }
            QTreeWidget::item:selected {
                background: transparent;
            }
        """)
        left_layout.addWidget(self._tree, stretch=1)

        stats_lbl = QLabel("RPG Stats  (in-use items)")
        stats_lbl.setStyleSheet("color: #555; font-size: 7pt; padding-left: 2px;")
        left_layout.addWidget(stats_lbl)

        _tf = QFont()
        _tf.setPointSize(8)
        self._stats_table = QTableWidget(len(_RPG_STATS), 2)
        self._stats_table.horizontalHeader().setVisible(False)
        self._stats_table.verticalHeader().setVisible(False)
        self._stats_table.setEditTriggers(
            QAbstractItemView.EditTrigger.NoEditTriggers
        )
        self._stats_table.setSelectionMode(
            QAbstractItemView.SelectionMode.NoSelection
        )
        self._stats_table.setAlternatingRowColors(True)
        self._stats_table.setVerticalScrollBarPolicy(
            Qt.ScrollBarPolicy.ScrollBarAlwaysOff
        )
        self._stats_table.setHorizontalScrollBarPolicy(
            Qt.ScrollBarPolicy.ScrollBarAlwaysOff
        )
        # Col 0 (labels) sizes to content; col 1 (values) takes all remaining space
        from PyQt6.QtWidgets import QHeaderView as _HV
        hdr = self._stats_table.horizontalHeader()
        hdr.setMinimumSectionSize(5)
        hdr.setSectionResizeMode(0, _HV.ResizeMode.ResizeToContents)
        hdr.setSectionResizeMode(1, _HV.ResizeMode.Stretch)
        for row, (_, label, _is_int) in enumerate(_RPG_STATS):
            lbl_item = QTableWidgetItem(label)
            lbl_item.setFont(_tf)
            lbl_item.setForeground(QColor("#888"))
            self._stats_table.setItem(row, 0, lbl_item)
            val_item = QTableWidgetItem("—")
            val_item.setFont(_tf)
            val_item.setTextAlignment(
                Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter
            )
            self._stats_table.setItem(row, 1, val_item)
        self._stats_table.resizeRowsToContents()
        self._stats_table.setFixedHeight(
            self._stats_table.verticalHeader().length() + 16
        )
        left_layout.addWidget(self._stats_table)

        splitter.addWidget(left_widget)

        # ── Slot grids (centre + right panes) ────────────────────────────────
        for groups in (_LEFT_GROUPS, _RIGHT_GROUPS):
            scroll = QScrollArea()
            scroll.setWidgetResizable(True)
            scroll.setFrameShape(QFrame.Shape.NoFrame)
            body = QWidget()
            vbox = QVBoxLayout(body)
            vbox.setContentsMargins(4, 4, 4, 4)
            vbox.setSpacing(6)
            self._build_groups(vbox, groups)
            vbox.addStretch()
            scroll.setWidget(body)
            splitter.addWidget(scroll)

        splitter.setSizes([160, 420, 300])
        self._splitter = splitter

        # Install event filter on every handle so double-click resets to 50/50
        for i in range(1, splitter.count()):
            splitter.handle(i).installEventFilter(self)

        # Status / constraint bar
        root.addWidget(_hline())
        bottom = QHBoxLayout()
        self._status_lbl = QLabel("No gear set selected")
        self._status_lbl.setStyleSheet("color: #666; font-size: 8pt;")
        self._status_lbl.setWordWrap(True)
        bottom.addWidget(self._status_lbl, stretch=1)

        close_btn = QPushButton("Close")
        close_btn.setFixedWidth(70)
        close_btn.clicked.connect(self.close)
        bottom.addWidget(close_btn)
        root.addLayout(bottom)

    def _build_groups(self, parent_layout: QVBoxLayout, groups: list[str]) -> None:
        by_group: dict[str, list] = {}
        for sd in SLOT_DEFS:
            by_group.setdefault(sd[2], []).append(sd)

        _box_style = (
            "QGroupBox { font-size: 8pt; color: #666; border: 1px solid #2a2a2a;"
            " border-radius: 4px; margin-top: 6px; padding-top: 4px; }"
            "QGroupBox::title { subcontrol-origin: margin; left: 8px; }"
        )

        for grp in groups:
            slots = by_group.get(grp, [])
            if not slots:
                continue

            box = QGroupBox(grp.capitalize())
            box.setStyleSheet(_box_style)

            if grp == "WEAPONS":
                self._build_weapon_pairs(box)
                parent_layout.addWidget(box)
                continue

            if grp == "QUICK":
                self._build_quick_slots(box)
                parent_layout.addWidget(box)
                continue

            grid = QGridLayout(box)
            grid.setContentsMargins(4, 4, 4, 4)
            grid.setSpacing(4)

            cols = _GROUP_COLS.get(grp, 2)
            for idx, sd in enumerate(slots):
                slot_id, label = sd[0], sd[1]
                sw = SlotWidget(slot_id, label)
                sw.clicked.connect(self._on_slot_clicked)
                sw.remove_requested.connect(self._on_slot_remove)
                sw.in_use_changed.connect(self._on_in_use_changed)
                self._slot_widgets[slot_id] = sw
                grid.addWidget(sw, idx // cols, idx % cols)

            parent_layout.addWidget(box)

    def _build_weapon_pairs(self, parent_box: QGroupBox) -> None:
        """Build 4 weapon pair rows (main | off) inside the Weapons group box.
        Each row uses a QGridLayout so slots align identically to other sections.
        Pairs 2-4 start hidden; _update_dynamic_slots() reveals them."""
        vbox = QVBoxLayout(parent_box)
        vbox.setContentsMargins(4, 4, 4, 4)
        vbox.setSpacing(4)
        self._weapon_pair_rows = []

        for i in range(1, 5):
            row_w = QWidget()
            row_grid = QGridLayout(row_w)   # ← grid, same as all other groups
            row_grid.setContentsMargins(0, 0, 0, 0)
            row_grid.setSpacing(4)

            for col, (suffix, lbl) in enumerate(
                [("_main", f"Main {i}"), ("_off", f"Off {i}")]
            ):
                slot_id = f"weapon{i}{suffix}"
                sd = self._slot_defs.get(slot_id)
                if sd is None:
                    continue
                sw = SlotWidget(slot_id, lbl)
                sw.clicked.connect(self._on_slot_clicked)
                sw.remove_requested.connect(self._on_slot_remove)
                sw.in_use_changed.connect(self._on_in_use_changed)
                self._slot_widgets[slot_id] = sw
                row_grid.addWidget(sw, 0, col)

            self._weapon_pair_rows.append(row_w)
            vbox.addWidget(row_w)
            row_w.setVisible(i == 1)   # pair 1 always visible; rest shown by belt

    def _build_quick_slots(self, parent_box: QGroupBox) -> None:
        """Build 4 quick slots in a 2-column grid.
        Slots 2-4 start hidden; _update_dynamic_slots() reveals them."""
        grid = QGridLayout(parent_box)
        grid.setContentsMargins(4, 4, 4, 4)
        grid.setSpacing(4)
        self._quick_slot_widgets = []

        for i in range(1, 5):
            slot_id = f"quick_{i}"
            sd = self._slot_defs.get(slot_id)
            if sd is None:
                continue
            sw = SlotWidget(slot_id, f"Quick {i}")
            sw.clicked.connect(self._on_slot_clicked)
            sw.remove_requested.connect(self._on_slot_remove)
            sw.in_use_changed.connect(self._on_in_use_changed)
            self._slot_widgets[slot_id] = sw
            grid.addWidget(sw, (i - 1) // 2, (i - 1) % 2)
            self._quick_slot_widgets.append(sw)
            sw.setVisible(i == 1)   # slot 1 always visible; rest shown by pouch

    # ── gear set management ────────────────────────────────────────────────────

    def _refresh_gear_combo(self) -> None:
        prev = self._current_gear
        self._gear_combo.blockSignals(True)
        self._gear_combo.clear()
        for name in self._mgr.gear_names():
            self._gear_combo.addItem(name, name)
        if prev and prev in self._mgr.gear_names():
            self._gear_combo.setCurrentIndex(self._mgr.gear_names().index(prev))
        self._gear_combo.blockSignals(False)

        if self._gear_combo.count():
            self._load_gear(self._gear_combo.currentData())
        else:
            self._load_gear(None)

    def _on_gear_selected(self, _: int) -> None:
        self._load_gear(self._gear_combo.currentData())

    def _load_gear(self, gear_name: Optional[str]) -> None:
        self._current_gear = gear_name
        for sd in SLOT_DEFS:
            slot_id = sd[0]
            sw = self._slot_widgets.get(slot_id)
            if sw is None:
                continue
            if gear_name is None:
                sw.set_item(None, None)
                sw.setEnabled(False)
            else:
                sw.setEnabled(True)
                item_id = self._mgr.get_slot(gear_name, slot_id)
                item = self._items_by_id.get(item_id) if item_id else None
                pixmap = self._icons.get(item.attrs.get("IconId", ""), _SLOT_ICON) if item else None
                sw.set_item(item, pixmap, self._display_name(item) if item else "")

        # Restore in_use flags after items are loaded
        if gear_name:
            for sd in SLOT_DEFS:
                slot_id = sd[0]
                sw = self._slot_widgets.get(slot_id)
                if sw and sw._item is not None:
                    sw.set_in_use(self._mgr.get_in_use(gear_name, slot_id))

        self._check_constraints()
        self._update_dynamic_slots()
        self._rebuild_tree()
        self._rebuild_stats()
        self._update_status()

    def _new_gear(self) -> None:
        name, ok = QInputDialog.getText(self, "New gear set", "Name:")
        if ok and name.strip():
            name = name.strip()
            if name in self._mgr.gear_names():
                QMessageBox.warning(self, "Duplicate", f"'{name}' already exists.")
                return
            self._mgr.create(name)
            self._refresh_gear_combo()
            idx = self._mgr.gear_names().index(name)
            self._gear_combo.setCurrentIndex(idx)
            self.gear_changed.emit()

    def _rename_gear(self) -> None:
        if not self._current_gear:
            return
        new_name, ok = QInputDialog.getText(
            self, "Rename", "New name:", text=self._current_gear
        )
        if ok and new_name.strip() and new_name.strip() != self._current_gear:
            new_name = new_name.strip()
            if new_name in self._mgr.gear_names():
                QMessageBox.warning(self, "Duplicate", f"'{new_name}' already exists.")
                return
            self._mgr.rename(self._current_gear, new_name)
            self._current_gear = new_name
            self._refresh_gear_combo()
            self.gear_changed.emit()

    def _delete_gear(self) -> None:
        if not self._current_gear:
            return
        if QMessageBox.question(
            self, "Delete", f"Delete gear set '{self._current_gear}'?"
        ) == QMessageBox.StandardButton.Yes:
            self._mgr.delete(self._current_gear)
            self._current_gear = None
            self._refresh_gear_combo()
            self.gear_changed.emit()

    # ── slot interaction ───────────────────────────────────────────────────────

    def _on_slot_clicked(self, slot_id: str) -> None:
        if not self._current_gear:
            QMessageBox.information(self, "No gear set", "Create a gear set first.")
            return

        # Off-hand weapon slots: pick slot_def dynamically based on main hand
        if (slot_id.endswith("_off") and slot_id.startswith("weapon")
                and len(slot_id) > 7 and slot_id[6].isdigit()):
            sd = self._get_off_slot_def(int(slot_id[6]))
        else:
            sd = self._slot_defs.get(slot_id)
        if sd is None:
            return

        dlg = ItemPickerDialog(sd, self._all_items, self._icons,
                               translations=self._translations, parent=self)
        if dlg.exec() == QDialog.DialogCode.Accepted and dlg.selected_item:
            item = dlg.selected_item
            self._mgr.set_slot(self._current_gear, slot_id, item.id)
            pixmap = self._icons.get(item.attrs.get("IconId", ""), _SLOT_ICON)
            self._slot_widgets[slot_id].set_item(item, pixmap, self._display_name(item))
            if slot_id in ("belt", "pouch"):
                self._update_dynamic_slots()
            self._check_constraints()
            self._rebuild_tree()
            self._rebuild_stats()
            self._update_status()
            self.gear_changed.emit()

    def _on_slot_remove(self, slot_id: str) -> None:
        if not self._current_gear:
            return
        self._mgr.clear_slot(self._current_gear, slot_id)
        self._slot_widgets[slot_id].set_item(None, None)
        if slot_id in ("belt", "pouch"):
            self._update_dynamic_slots()
        self._check_constraints()
        self._rebuild_tree()
        self._rebuild_stats()
        self._update_status()
        self.gear_changed.emit()

    def _on_in_use_changed(self, slot_id: str, value: bool) -> None:
        if self._current_gear:
            self._mgr.set_in_use(self._current_gear, slot_id, value)
        self._rebuild_stats()
        self._rebuild_tree()

    # ── manual save ───────────────────────────────────────────────────────────

    def _save_now(self) -> None:
        self._mgr.save()
        self._save_btn.setIcon(QIcon())
        self._save_btn.setText("✓")
        self._save_btn.setStyleSheet("color: #4c4; font-weight: bold;")
        QTimer.singleShot(1500, lambda: (
            self._save_btn.setText(""),
            self._save_btn.setIcon(save_icon(13)),
            self._save_btn.setStyleSheet(""),
        ))

    # ── dynamic slot helpers ──────────────────────────────────────────────────

    def _get_belt_slots(self) -> int:
        """Return NumberOfQuickSlots from the equipped belt (default 1)."""
        sw = self._slot_widgets.get("belt")
        if sw and sw._item:
            try:
                return max(1, int(sw._item.attrs.get("NumberOfQuickSlots", "1")))
            except (ValueError, TypeError):
                pass
        return 1

    def _get_pouch_slots(self) -> int:
        """Return NumberOfQuickSlots from the equipped pouch (default 1)."""
        sw = self._slot_widgets.get("pouch")
        if sw and sw._item:
            try:
                return max(1, int(sw._item.attrs.get("NumberOfQuickSlots", "1")))
            except (ValueError, TypeError):
                pass
        return 1

    def _update_dynamic_slots(self) -> None:
        """Show/hide weapon pairs and quick slots based on belt/pouch."""
        n_weapons = self._get_belt_slots()
        for i, row_w in enumerate(self._weapon_pair_rows):
            row_w.setVisible(i < n_weapons)

        n_quick = self._get_pouch_slots()
        for i, sw in enumerate(self._quick_slot_widgets):
            sw.setVisible(i < n_quick)

    def _get_off_slot_def(self, pair_num: int) -> _SD:
        """Return slot_def for the off-hand picker based on main-hand weapon."""
        main_id = f"weapon{pair_num}_main"
        main_sw = self._slot_widgets.get(main_id)
        if main_sw and main_sw._item:
            item = main_sw._item
            try:
                cls = int(item.attrs.get("Class", -1))
            except (ValueError, TypeError):
                cls = -1
            if item.item_type == "MissileWeapon" and cls == 9:          # bow
                return _OFF_AMMO_SD
            if item.item_type == "MissileWeapon" and cls in (10, 14, 15):  # crossbow
                return _OFF_AMMO_SD
        return _OFF_SHIELD_SD

    # ── summary tree ──────────────────────────────────────────────────────────

    def _rebuild_tree(self) -> None:
        """Repopulate the left-hand summary tree with occupied slots only."""
        self._tree.clear()
        if not self._current_gear:
            return

        # Group slots by their group label, preserving SLOT_DEFS order
        # Each entry: (slot_label, item_name, in_use)
        by_group: dict[str, list[tuple[str, str, bool]]] = {}
        for sd in SLOT_DEFS:
            slot_id, slot_label, group = sd[0], sd[1], sd[2]
            sw = self._slot_widgets.get(slot_id)
            if sw is None or sw._item is None:
                continue
            item_name = sw._resolved_name or self._display_name(sw._item)
            by_group.setdefault(group, []).append((slot_label, item_name, sw.in_use))

        bold = QFont()
        bold.setBold(True)
        bold.setPointSize(8)

        normal = QFont()
        normal.setPointSize(8)

        _dim  = QColor("#555")
        _bright = QColor("#bbb")

        for group in _LEFT_GROUPS + _RIGHT_GROUPS:
            entries = by_group.get(group, [])
            if not entries:
                continue
            group_item = QTreeWidgetItem([group.capitalize()])
            group_item.setFont(0, bold)
            group_item.setForeground(0, QColor("#6aaacb"))
            group_item.setFlags(group_item.flags() & ~Qt.ItemFlag.ItemIsSelectable)
            for slot_label, item_name, in_use in entries:
                child = QTreeWidgetItem([item_name])
                child.setFont(0, normal)
                child.setForeground(0, _bright if in_use else _dim)
                child.setToolTip(0, f"{slot_label}: {item_name}"
                                    + ("" if in_use else "  [not in use]"))
                group_item.addChild(child)
            self._tree.addTopLevelItem(group_item)
            group_item.setExpanded(True)

    # ── RPG stats summary ─────────────────────────────────────────────────────

    def _rebuild_stats(self) -> None:
        """Recompute and display RPG stat totals from all in-use items."""
        totals = [0.0] * len(_RPG_STATS)

        if self._current_gear:
            for sd in SLOT_DEFS:
                sw = self._slot_widgets.get(sd[0])
                if sw is None or sw._item is None or not sw.in_use:
                    continue
                for i, (attr_key, _label, _is_int) in enumerate(_RPG_STATS):
                    raw = sw._item.attrs.get(attr_key, "")
                    try:
                        totals[i] += float(raw) if raw else 0.0
                    except (ValueError, TypeError):
                        pass

        for row, (_attr, _label, is_int) in enumerate(_RPG_STATS):
            val = totals[row]
            if val == 0.0:
                text = "—"
            elif is_int:
                text = str(int(round(val)))
            else:
                text = f"{val:.2f}"
            self._stats_table.item(row, 1).setText(text)

    # ── constraint checking ────────────────────────────────────────────────────

    def _check_constraints(self) -> None:
        """
        Evaluate all layer constraints and mark violating slots orange.

        Rules (from equipment_slot.xml RequiresFilledSlot / RequiresEmptySlot):
          requires_filled  →  slot X is filled, but prerequisite Y is empty  ⚠ on X
          requires_empty   →  slot X is filled, but slot Y (must be empty) is also filled  ⚠ on X
        """
        if not self._current_gear:
            return

        # Set of slot_ids that currently have an item assigned
        filled: set[str] = {
            slot_id
            for slot_id, sw in self._slot_widgets.items()
            if sw._item is not None
        }

        violations: dict[str, str] = {}

        # ── Armor layer constraints (from equipment_slot.xml) ─────────────────
        for slot_id, constraint in SLOT_CONSTRAINTS.items():
            if slot_id not in filled:
                continue  # empty slot → no issue regardless of constraint

            for req in constraint.get("requires_filled", []):
                if req not in filled:
                    req_label = _SLOT_LABEL.get(req, req)
                    violations[slot_id] = f"Requires {req_label} to be equipped first"
                    break

            if slot_id not in violations:
                for req in constraint.get("requires_empty", []):
                    if req in filled:
                        req_label = _SLOT_LABEL.get(req, req)
                        violations[slot_id] = (
                            f"Cannot be worn together with {req_label}"
                        )
                        break

        # ── Weapon pair constraints ───────────────────────────────────────────
        # bow in main  → off must be ammo (arrows)
        # xbow in main → off must be ammo (bolts)
        # ammo in off  → main must be a ranged weapon
        for pair_num in range(1, 5):
            main_id = f"weapon{pair_num}_main"
            off_id  = f"weapon{pair_num}_off"
            main_sw = self._slot_widgets.get(main_id)
            off_sw  = self._slot_widgets.get(off_id)
            if not (off_sw and off_sw._item is not None):
                continue
            off_item = off_sw._item
            if main_sw and main_sw._item:
                main_item = main_sw._item
                try:
                    main_cls = int(main_item.attrs.get("Class", -1))
                except (ValueError, TypeError):
                    main_cls = -1
                if main_item.item_type == "MissileWeapon" and main_cls == 9:
                    # bow: off must be ammo
                    if off_item.item_type != "Ammo":
                        violations[off_id] = "Bow equipped — off hand must hold arrows"
                elif main_item.item_type == "MissileWeapon" and main_cls in (10, 14, 15):
                    # crossbow: off must be ammo
                    if off_item.item_type != "Ammo":
                        violations[off_id] = "Crossbow equipped — off hand must hold bolts"
                elif off_item.item_type == "Ammo":
                    # ammo in off but main is not ranged
                    violations[off_id] = "Ammo requires a bow or crossbow in main hand"
            else:
                # no main weapon — ammo in off hand is still valid (quiver-style)
                pass

        # Apply warning / clear to every slot widget
        for slot_id, sw in self._slot_widgets.items():
            sw.set_warning(violations.get(slot_id, ""))

    # ── splitter reset ────────────────────────────────────────────────────────

    def eventFilter(self, obj, event) -> bool:
        """Double-click on any splitter handle → reset slot panes to 50/50."""
        if event.type() == QEvent.Type.MouseButtonDblClick:
            for i in range(1, self._splitter.count()):
                if obj is self._splitter.handle(i):
                    self._reset_slot_splitter()
                    return True
        return super().eventFilter(obj, event)

    def _reset_slot_splitter(self) -> None:
        """Set the two slot-view panes (armour + weapons) to equal width."""
        sizes = self._splitter.sizes()
        if len(sizes) < 3:
            return
        tree_w = sizes[0]                        # keep tree/stats pane as-is
        slot_total = sum(sizes[1:])
        half = slot_total // 2
        self._splitter.setSizes([tree_w, half, slot_total - half])

    # ── status bar ─────────────────────────────────────────────────────────────

    def _update_status(self) -> None:
        if not self._current_gear:
            self._status_lbl.setText("No gear set — create one with '+ New'")
            return

        filled_count = sum(
            1 for sw in self._slot_widgets.values() if sw._item is not None
        )
        warn_count = sum(
            1 for sw in self._slot_widgets.values() if sw._warning
        )

        msg = f"Gear set: {self._current_gear}  ·  {filled_count} slot(s) filled"
        if warn_count:
            msg += f"  ·  ⚠ {warn_count} constraint violation(s)"
        self._status_lbl.setText(msg)

    # ── public API ─────────────────────────────────────────────────────────────

    def refresh_items(self, all_items: list[Item]) -> None:
        """Call after language change; updates display names in slot labels."""
        self._all_items   = all_items
        self._items_by_id = {i.id: i for i in all_items}
        self._load_gear(self._current_gear)

    def select_gear(self, name: str) -> None:
        """Switch to a named gear set (called from sidebar)."""
        names = self._mgr.gear_names()
        if name in names:
            self._gear_combo.setCurrentIndex(names.index(name))


# ── helpers ───────────────────────────────────────────────────────────────────

def _hline() -> QFrame:
    f = QFrame()
    f.setFrameShape(QFrame.Shape.HLine)
    f.setStyleSheet("color: #2a2a2a;")
    return f
