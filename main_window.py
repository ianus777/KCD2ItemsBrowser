"""
KCD2 Items Browser — main PyQt6 window.
"""

from __future__ import annotations

import csv
import io
import json
from pathlib import Path
from typing import Any, List, Optional

from PyQt6.QtCore import (
    QAbstractTableModel,
    QModelIndex,
    QSortFilterProxyModel,
    Qt,
    QTimer,
    pyqtSignal,
)
from PyQt6.QtGui import QAction, QColor, QFont, QIcon
from PyQt6.QtWidgets import (
    QAbstractItemView,
    QApplication,
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QFileDialog,
    QFrame,
    QGroupBox,
    QHBoxLayout,
    QInputDialog,
    QLabel,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QMainWindow,
    QMenu,
    QMessageBox,
    QPushButton,
    QScrollArea,
    QSizePolicy,
    QSplitter,
    QStatusBar,
    QTableView,
    QTextEdit,
    QToolBar,
    QVBoxLayout,
    QWidget,
    QCheckBox,
    QGridLayout,
    QSpinBox,
    QTabWidget,
)

from theme import save_icon, plus_icon, copy_icon
from data_loader import (
    Item, get_item_types, get_source_files, load_items,
    load_translations, apply_translations, discover_languages,
)
from collections_manager import CollectionsManager
from icon_cache import IconCache
from buff_loader import BuffInfo, load_buffs, format_duration, format_params
from gear_manager import GearManager
from gear_window import GearWindow
from constants import APP_NAME, APP_VERSION

# ── attribute → (label, rpg_icon_id) ─────────────────────────────────────────
# Shown in the Stats section of the detail panel, in this order.
STAT_ROWS: list[tuple[str, str, str | None]] = [
    # attr_key,          label,            rpg_icon_id
    ("Attack",           "Attack",         "skill_fencing"),
    ("AttackModStab",    "Stab mod",       "skill_fencing"),
    ("AttackModSlash",   "Slash mod",      "skill_fencing"),
    ("AttackModSmash",   "Smash mod",      "skill_fencing"),
    ("Defense",          "Defense",        "derived_con"),
    ("DefenseStab",      "Def. stab",      "derived_con"),
    ("DefenseSlash",     "Def. slash",     "derived_con"),
    ("DefenseSmash",     "Def. smash",     "derived_con"),
    ("LimbResistance",   "Limb resist.",   "derived_con"),
    ("StrReq",           "Str. required",  "character_strength"),
    ("AgiReq",           "Agi. required",  "character_agility"),
    ("MaxStatus",        "Durability",     "state_health"),
    ("Charisma",         "Charisma",       "character_charisma"),
    ("Noise",            "Noise",          "character_noise"),
    ("Visibility",       "Visibility",     "character_visibility"),
    ("Conspicuousness",  "Conspicuous.",   "character_conspicuousness"),
    ("HealthBenefit",    "Health",         "state_health"),
    ("NutritionBenefit", "Nutrition",      "character_nourishment"),
    ("RefreshBenefit",   "Refresh",        "character_rest"),
    ("AlcoholContent",   "Alcohol",        "skill_drinking"),
    ("Weight",           "Weight",         None),
    ("Price",            "Price",          None),
]

# Zero-like values to skip (don't show a stat row if value is this)
_ZERO = {"0", "0.0", "false", "", "0.000000"}



# ── table columns (icon column is index 0, handled separately) ─────────────────
ICON_COL = 0
COLUMNS = [
    ("",             None,           48),   # icon column
    ("Type",         "item_type",    130),
    ("Name",         "name",         200),
    ("Display Name", "display_name", 250),
    ("Id",           "id",           300),
]

ICON_SIZE = 40  # pixels in table rows


class ItemTableModel(QAbstractTableModel):
    def __init__(self, items: List[Item], icons: IconCache, parent=None) -> None:
        super().__init__(parent)
        self._items = items
        self._icons = icons

    def rowCount(self, parent=QModelIndex()) -> int:
        return len(self._items)

    def columnCount(self, parent=QModelIndex()) -> int:
        return len(COLUMNS)

    def data(self, index: QModelIndex, role: int = Qt.ItemDataRole.DisplayRole) -> Any:
        if not index.isValid():
            return None
        item = self._items[index.row()]
        col = index.column()
        col_label, col_attr, _ = COLUMNS[col]

        # Icon column
        if col == ICON_COL:
            if role == Qt.ItemDataRole.DecorationRole:
                return self._icons.get(item.attrs.get("IconId", ""), ICON_SIZE)
            if role == Qt.ItemDataRole.DisplayRole:
                return None
            if role == Qt.ItemDataRole.SizeHintRole:
                from PyQt6.QtCore import QSize
                return QSize(ICON_SIZE + 8, ICON_SIZE + 8)
            return None

        if role == Qt.ItemDataRole.DisplayRole:
            val = getattr(item, col_attr, "")
            return str(val) if val else ""

        if role == Qt.ItemDataRole.UserRole:
            return getattr(item, col_attr, "")

        if role == Qt.ItemDataRole.ForegroundRole:
            if item.is_quest_item:
                return QColor("#c8a000")

        return None

    def headerData(self, section: int, orientation: Qt.Orientation, role: int = Qt.ItemDataRole.DisplayRole) -> Any:
        if orientation == Qt.Orientation.Horizontal and role == Qt.ItemDataRole.DisplayRole:
            return COLUMNS[section][0]
        return None

    def item_at(self, row: int) -> Optional[Item]:
        if 0 <= row < len(self._items):
            return self._items[row]
        return None


class ItemSortFilterProxy(QSortFilterProxyModel):
    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self._type_filter: str = ""
        self._source_filter: str = ""
        self._search: str = ""
        self._quest_only: bool = False
        self.setFilterCaseSensitivity(Qt.CaseSensitivity.CaseInsensitive)
        self.setFilterKeyColumn(-1)  # search all columns

    def set_search(self, text: str) -> None:
        self._search = text.lower().strip()
        self.invalidateFilter()

    def set_type_filter(self, item_type: str) -> None:
        self._type_filter = item_type
        self.invalidateFilter()

    def set_source_filter(self, source: str) -> None:
        self._source_filter = source
        self.invalidateFilter()

    def set_quest_only(self, enabled: bool) -> None:
        self._quest_only = enabled
        self.invalidateFilter()

    def filterAcceptsRow(self, source_row: int, source_parent: QModelIndex) -> bool:
        model: ItemTableModel = self.sourceModel()
        item = model.item_at(source_row)
        if item is None:
            return False

        if self._type_filter and item.item_type != self._type_filter:
            return False
        if self._source_filter and item.source_file != self._source_filter:
            return False
        if self._quest_only and not item.is_quest_item:
            return False

        if self._search:
            haystack = " ".join([
                item.name, item.id, item.display_name, item.item_type,
                item.display_info, item.attrs.get("Tags", ""),
            ]).lower()
            if self._search not in haystack:
                return False

        return True

    def lessThan(self, left: QModelIndex, right: QModelIndex) -> bool:
        lv = left.data(Qt.ItemDataRole.UserRole)
        rv = right.data(Qt.ItemDataRole.UserRole)
        try:
            return float(lv) < float(rv)
        except (TypeError, ValueError):
            return str(lv or "").lower() < str(rv or "").lower()


# ── Attributes table model ────────────────────────────────────────────────────
class AttrsTableModel(QAbstractTableModel):
    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self._rows: list[tuple[str, str]] = []

    def set_data(self, rows: list[tuple[str, str]]) -> None:
        self.beginResetModel()
        self._rows = rows
        self.endResetModel()

    def rowCount(self, parent=QModelIndex()) -> int:
        return len(self._rows)

    def columnCount(self, parent=QModelIndex()) -> int:
        return 2

    def data(self, index: QModelIndex, role: int = Qt.ItemDataRole.DisplayRole) -> Any:
        if not index.isValid() or role != Qt.ItemDataRole.DisplayRole:
            return None
        key, val = self._rows[index.row()]
        return key if index.column() == 0 else val


# ── Detail panel ───────────────────────────────────────────────────────────────
class DetailPanel(QWidget):
    def __init__(
        self,
        collections_mgr: CollectionsManager,
        icons: IconCache,
        buffs: dict,
        parent=None,
    ) -> None:
        super().__init__(parent)
        self._mgr = collections_mgr
        self._icons = icons
        self._buffs: dict[str, BuffInfo] = buffs
        self._item: Optional[Item] = None
        self._setup_ui()

    def _setup_ui(self) -> None:
        # Outer layout: vertical splitter so attrs table gets all remaining space
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(0)

        splitter = QSplitter(Qt.Orientation.Vertical)
        outer.addWidget(splitter)

        # ── top pane: scrollable summary ───────────────────────────────────────
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        container = QWidget()
        layout = QVBoxLayout(container)
        layout.setContentsMargins(8, 8, 8, 8)
        layout.setSpacing(6)
        scroll.setWidget(container)
        splitter.addWidget(scroll)

        # icon + name
        top_row = QHBoxLayout()
        self._icon_label = QLabel()
        self._icon_label.setFixedSize(96, 96)
        self._icon_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._icon_label.setStyleSheet("background: #2a2a2a; border-radius: 6px;")
        top_row.addWidget(self._icon_label)

        name_col = QVBoxLayout()
        self._name_label = QLabel("")
        self._name_label.setFont(QFont("Segoe UI", 11, QFont.Weight.Bold))
        self._name_label.setWordWrap(True)
        name_col.addWidget(self._name_label)

        self._type_label = QLabel("")
        self._type_label.setStyleSheet("color: #888;")
        name_col.addWidget(self._type_label)

        self._info_label = QLabel("")
        self._info_label.setWordWrap(True)
        self._info_label.setStyleSheet("font-style: italic; color: #aaa;")
        name_col.addWidget(self._info_label)
        name_col.addStretch()
        top_row.addLayout(name_col, stretch=1)
        layout.addLayout(top_row)

        layout.addWidget(_hline())

        # stats
        self._stats_group = QGroupBox("Stats")
        self._stats_layout = QVBoxLayout(self._stats_group)
        self._stats_layout.setSpacing(3)
        self._stats_layout.setContentsMargins(6, 6, 6, 6)
        layout.addWidget(self._stats_group)

        # buff
        self._buff_group = QGroupBox("Effect")
        self._buff_layout = QVBoxLayout(self._buff_group)
        self._buff_layout.setSpacing(3)
        self._buff_layout.setContentsMargins(6, 6, 6, 6)
        layout.addWidget(self._buff_group)

        # collections
        coll_group = QGroupBox("Collections")
        coll_layout = QVBoxLayout(coll_group)
        self._coll_list = QListWidget()
        self._coll_list.setMaximumHeight(80)
        coll_layout.addWidget(self._coll_list)
        btn_row = QHBoxLayout()
        self._add_coll_btn = QPushButton("Add to…")
        self._add_coll_btn.clicked.connect(self._add_to_collection)
        self._rm_coll_btn = QPushButton("Remove")
        self._rm_coll_btn.clicked.connect(self._remove_from_collection)
        btn_row.addWidget(self._add_coll_btn)
        btn_row.addWidget(self._rm_coll_btn)
        coll_layout.addLayout(btn_row)
        layout.addWidget(coll_group)

        layout.addStretch()

        # ── bottom pane: tab widget ────────────────────────────────────────────
        tabs = QTabWidget()
        splitter.addWidget(tabs)

        # ── Tab 1: All Attributes ──────────────────────────────────────────────
        attrs_wrap = QWidget()
        attrs_outer = QVBoxLayout(attrs_wrap)
        attrs_outer.setContentsMargins(8, 4, 8, 8)
        attrs_outer.setSpacing(2)

        self._attrs_model = AttrsTableModel()
        self._attrs_table = QTableView()
        self._attrs_table.setModel(self._attrs_model)
        self._attrs_table.horizontalHeader().setStretchLastSection(True)
        self._attrs_table.horizontalHeader().setVisible(False)
        self._attrs_table.verticalHeader().setVisible(False)
        self._attrs_table.setSelectionMode(
            QAbstractItemView.SelectionMode.ExtendedSelection
        )
        self._attrs_table.setSelectionBehavior(
            QAbstractItemView.SelectionBehavior.SelectItems
        )
        self._attrs_table.setEditTriggers(
            QAbstractItemView.EditTrigger.NoEditTriggers
        )
        self._attrs_table.setAlternatingRowColors(True)
        self._attrs_table.setColumnWidth(0, 150)
        # Ctrl+C
        copy_action = QAction("Copy", self._attrs_table)
        copy_action.setShortcut("Ctrl+C")
        copy_action.setShortcutContext(Qt.ShortcutContext.WidgetShortcut)
        copy_action.triggered.connect(self._copy_attrs_selection)
        self._attrs_table.addAction(copy_action)

        attrs_outer.addWidget(self._attrs_table)
        tabs.addTab(attrs_wrap, "All Attributes")

        # ── Tab 2: Commands ────────────────────────────────────────────────────
        cmd_widget = QWidget()
        cmd_outer = QVBoxLayout(cmd_widget)
        cmd_outer.setContentsMargins(8, 8, 8, 8)
        cmd_outer.setSpacing(6)

        cmd_grid = QGridLayout()
        cmd_grid.setSpacing(6)
        cmd_grid.setColumnStretch(1, 1)   # command field stretches

        _lbl_style = "font-size: 8pt; color: #aaa;"
        _cmd_font  = QFont("Consolas", 8)

        # Row 0 — Spawn one
        lbl0 = QLabel("Spawn one")
        lbl0.setStyleSheet(_lbl_style)
        cmd_grid.addWidget(lbl0, 0, 0)
        self._cmd_spawn1 = QLineEdit()
        self._cmd_spawn1.setReadOnly(True)
        self._cmd_spawn1.setFont(_cmd_font)
        self._cmd_spawn1.setPlaceholderText("select an item…")
        cmd_grid.addWidget(self._cmd_spawn1, 0, 1)
        self._copy1_btn = QPushButton()
        self._copy1_btn.setFixedSize(24, 24)
        self._copy1_btn.setIcon(copy_icon(14))
        self._copy1_btn.setToolTip("Copy to clipboard")
        self._copy1_btn.clicked.connect(
            lambda: self._copy_command(self._cmd_spawn1, self._copy1_btn)
        )
        cmd_grid.addWidget(self._copy1_btn, 0, 2)

        # Row 1 — Spawn many
        lbl1 = QLabel("Spawn many")
        lbl1.setStyleSheet(_lbl_style)
        cmd_grid.addWidget(lbl1, 1, 0)
        self._cmd_spawnN = QLineEdit()
        self._cmd_spawnN.setReadOnly(True)
        self._cmd_spawnN.setFont(_cmd_font)
        self._cmd_spawnN.setPlaceholderText("select an item…")
        cmd_grid.addWidget(self._cmd_spawnN, 1, 1)
        self._cmd_qty = QSpinBox()
        self._cmd_qty.setRange(1, 999)
        self._cmd_qty.setValue(10)
        self._cmd_qty.setFixedWidth(55)
        self._cmd_qty.setToolTip("Quantity")
        self._cmd_qty.valueChanged.connect(self._update_commands)
        cmd_grid.addWidget(self._cmd_qty, 1, 2)
        self._copyN_btn = QPushButton()
        self._copyN_btn.setFixedSize(24, 24)
        self._copyN_btn.setIcon(copy_icon(14))
        self._copyN_btn.setToolTip("Copy to clipboard")
        self._copyN_btn.clicked.connect(
            lambda: self._copy_command(self._cmd_spawnN, self._copyN_btn)
        )
        cmd_grid.addWidget(self._copyN_btn, 1, 3)

        cmd_outer.addLayout(cmd_grid)
        cmd_outer.addStretch()
        tabs.addTab(cmd_widget, "Commands")

        # Give the top pane ~40% and tab widget ~60% initially
        splitter.setSizes([300, 400])

    # ── public ─────────────────────────────────────────────────────────────────

    def show_item(self, item: Optional[Item]) -> None:
        self._item = item
        if item is None:
            self._icon_label.clear()
            self._icon_label.setText("?")
            self._name_label.setText("")
            self._type_label.setText("")
            self._info_label.setText("")
            self._clear_layout(self._stats_layout)
            self._clear_layout(self._buff_layout)
            self._attrs_model.set_data([])
            self._coll_list.clear()
            self._stats_group.setVisible(False)
            self._buff_group.setVisible(False)
            self._update_commands()
            return

        # Icon
        pixmap = self._icons.get(item.attrs.get("IconId", ""), 96)
        if pixmap:
            self._icon_label.setPixmap(pixmap)
        else:
            self._icon_label.clear()
            self._icon_label.setText("—")

        self._name_label.setText(item.display_name or item.name)
        self._type_label.setText(f"{item.item_type}  ·  {item.name}")
        self._info_label.setText(item.display_info)

        self._rebuild_stats(item)
        self._rebuild_buff(item)
        self._refresh_collections()
        self._rebuild_attrs(item)
        self._update_commands()

    def refresh_collections_display(self) -> None:
        self._refresh_collections()

    # ── stats ──────────────────────────────────────────────────────────────────

    def _rebuild_stats(self, item: Item) -> None:
        self._clear_layout(self._stats_layout)
        rows_added = 0
        for attr_key, label, rpg_icon in STAT_ROWS:
            val = item.attrs.get(attr_key, "")
            if not val or val in _ZERO:
                continue
            row = self._make_stat_row(rpg_icon, label, val, icon_folder="RPG")
            self._stats_layout.addWidget(row)
            rows_added += 1
        self._stats_group.setVisible(rows_added > 0)

    def _rebuild_buff(self, item: Item) -> None:
        self._clear_layout(self._buff_layout)
        bid = item.attrs.get("BuffDefinitionId", "")
        buff = self._buffs.get(bid) if bid else None
        if buff is None:
            self._buff_group.setVisible(False)
            return

        # Icon + name row
        top = QHBoxLayout()
        icon_lbl = QLabel()
        px = self._icons.get_from_folder(buff.icon_id, "Buffs", 32)
        if px:
            icon_lbl.setPixmap(px)
        else:
            icon_lbl.setText("·")
        icon_lbl.setFixedSize(36, 36)
        icon_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        top.addWidget(icon_lbl)

        name_lbl = QLabel(buff.name)
        name_lbl.setFont(QFont("Segoe UI", 9, QFont.Weight.Bold))
        name_lbl.setWordWrap(True)
        top.addWidget(name_lbl, stretch=1)
        top_w = QWidget()
        top_w.setLayout(top)
        self._buff_layout.addWidget(top_w)

        # Duration
        if buff.duration > 0:
            dur_lbl = QLabel(f"Duration: {format_duration(buff.duration)}")
            dur_lbl.setStyleSheet("color: #aaa; font-size: 8pt;")
            self._buff_layout.addWidget(dur_lbl)

        # Params
        params_str = format_params(buff.params)
        if params_str:
            params_lbl = QLabel(params_str)
            params_lbl.setStyleSheet("color: #ccc; font-size: 8pt;")
            params_lbl.setWordWrap(True)
            self._buff_layout.addWidget(params_lbl)

        self._buff_group.setVisible(True)

    def _make_stat_row(
        self, rpg_icon: Optional[str], label: str, value: str, icon_folder: str = "RPG"
    ) -> QWidget:
        row = QHBoxLayout()
        row.setContentsMargins(0, 0, 0, 0)
        row.setSpacing(6)

        icon_lbl = QLabel()
        icon_lbl.setFixedSize(20, 20)
        icon_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        if rpg_icon:
            px = self._icons.get_from_folder(rpg_icon, icon_folder, 20)
            if px:
                icon_lbl.setPixmap(px)
        row.addWidget(icon_lbl)

        lbl = QLabel(label)
        lbl.setStyleSheet("color: #aaa;")
        lbl.setMinimumWidth(110)
        row.addWidget(lbl)

        val_lbl = QLabel(f"<b>{value}</b>")
        val_lbl.setTextFormat(Qt.TextFormat.RichText)
        val_lbl.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        row.addWidget(val_lbl, stretch=1)

        w = QWidget()
        w.setLayout(row)
        return w

    # ── attrs ──────────────────────────────────────────────────────────────────

    def _rebuild_attrs(self, item: Item) -> None:
        rows = sorted(item.attrs.items())
        self._attrs_model.set_data(rows)

    # ── commands ───────────────────────────────────────────────────────────────

    def _update_commands(self) -> None:
        if self._item is None:
            self._cmd_spawn1.setText("")
            self._cmd_spawnN.setText("")
            return
        name = self._item.name
        qty  = self._cmd_qty.value()
        self._cmd_spawn1.setText(f"wh_cheat_additem {name}")
        self._cmd_spawnN.setText(f"wh_cheat_additem {name} {qty}")

    def _copy_command(self, field: QLineEdit, btn: QPushButton) -> None:
        text = field.text()
        if not text:
            return
        QApplication.clipboard().setText(text)
        btn.setIcon(QIcon())
        btn.setText("✓")
        btn.setStyleSheet("color: #4c4; font-weight: bold;")
        QTimer.singleShot(1500, lambda: (
            btn.setText(""),
            btn.setIcon(copy_icon(14)),
            btn.setStyleSheet(""),
        ))

    def _copy_attrs_selection(self) -> None:
        indexes = self._attrs_table.selectedIndexes()
        if not indexes:
            return

        # Group by row
        from collections import defaultdict
        by_row: dict[int, dict[int, str]] = defaultdict(dict)
        for idx in indexes:
            by_row[idx.row()][idx.column()] = idx.data() or ""

        lines = []
        for row in sorted(by_row):
            cols = by_row[row]
            if set(cols.keys()) == {0, 1}:
                # Both columns selected → "Key: Value"
                lines.append(f"{cols[0]}: {cols[1]}")
            elif 0 in cols:
                lines.append(cols[0])
            else:
                lines.append(cols[1])

        QApplication.clipboard().setText("\n".join(lines))

    @staticmethod
    def _clear_layout(layout) -> None:
        while layout.count():
            it = layout.takeAt(0)
            if it.widget():
                it.widget().deleteLater()

    # ── collections ────────────────────────────────────────────────────────────

    def _refresh_collections(self) -> None:
        self._coll_list.clear()
        if self._item:
            for cname in self._mgr.item_collections(self._item.id):
                self._coll_list.addItem(QListWidgetItem(cname))

    def _add_to_collection(self) -> None:
        if not self._item:
            return
        names = self._mgr.collection_names()
        if not names:
            QMessageBox.information(self, "No collections", "Create a collection first via Collections menu.")
            return
        name, ok = QInputDialog.getItem(self, "Add to collection", "Collection:", names, 0, False)
        if ok and name:
            self._mgr.add_item(name, self._item.id)
            self._refresh_collections()

    def _remove_from_collection(self) -> None:
        if not self._item:
            return
        selected = self._coll_list.currentItem()
        if selected:
            self._mgr.remove_item(selected.text(), self._item.id)
            self._refresh_collections()


def _hline() -> QFrame:
    f = QFrame()
    f.setFrameShape(QFrame.Shape.HLine)
    return f


# ── Collections sidebar ────────────────────────────────────────────────────────
class CollectionsSidebar(QWidget):
    collection_selected = pyqtSignal(str)  # "" = show all
    collection_changed = pyqtSignal()

    def __init__(self, mgr: CollectionsManager, parent=None) -> None:
        super().__init__(parent)
        self._mgr = mgr
        self._setup_ui()

    def _setup_ui(self) -> None:
        layout = QVBoxLayout(self)
        layout.setContentsMargins(4, 4, 4, 4)

        header = QHBoxLayout()
        header.addWidget(QLabel("<b>Collections</b>"))
        header.addStretch()
        save_btn = QPushButton()
        save_btn.setIcon(save_icon(14))
        save_btn.setFixedSize(24, 24)
        save_btn.setToolTip("Save collections now")
        save_btn.clicked.connect(lambda: self._save_now(save_btn))
        header.addWidget(save_btn)
        new_btn = QPushButton()
        new_btn.setIcon(plus_icon(12))
        new_btn.setFixedSize(24, 24)
        new_btn.setToolTip("New collection")
        new_btn.clicked.connect(self._new_collection)
        header.addWidget(new_btn)
        layout.addLayout(header)

        self._list = QListWidget()
        self._list.itemClicked.connect(self._on_select)
        self._list.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self._list.customContextMenuRequested.connect(self._context_menu)
        layout.addWidget(self._list)

        show_all = QPushButton("Show All Items")
        show_all.clicked.connect(lambda: self.collection_selected.emit(""))
        layout.addWidget(show_all)

        self._refresh()

    def _refresh(self) -> None:
        self._list.clear()
        for name in self._mgr.collection_names():
            count = len(self._mgr.get(name))
            item = QListWidgetItem(f"{name}  ({count})")
            item.setData(Qt.ItemDataRole.UserRole, name)
            self._list.addItem(item)

    def _on_select(self, item: QListWidgetItem) -> None:
        self.collection_selected.emit(item.data(Qt.ItemDataRole.UserRole))

    def _new_collection(self) -> None:
        name, ok = QInputDialog.getText(self, "New Collection", "Collection name:")
        if ok and name.strip():
            self._mgr.create(name.strip())
            self._refresh()
            self.collection_changed.emit()

    def _context_menu(self, pos) -> None:
        item = self._list.itemAt(pos)
        if not item:
            return
        name = item.data(Qt.ItemDataRole.UserRole)
        menu = QMenu(self)
        rename_act = menu.addAction("Rename…")
        delete_act = menu.addAction("Delete")
        action = menu.exec(self._list.mapToGlobal(pos))
        if action == rename_act:
            new_name, ok = QInputDialog.getText(self, "Rename", "New name:", text=name)
            if ok and new_name.strip():
                self._mgr.rename(name, new_name.strip())
                self._refresh()
                self.collection_changed.emit()
        elif action == delete_act:
            if QMessageBox.question(self, "Delete", f"Delete collection '{name}'?") == QMessageBox.StandardButton.Yes:
                self._mgr.delete(name)
                self._refresh()
                self.collection_selected.emit("")
                self.collection_changed.emit()

    def _save_now(self, btn: QPushButton) -> None:
        self._mgr.save()
        btn.setIcon(QIcon())
        btn.setText("✓")
        btn.setStyleSheet("color: #4c4; font-weight: bold;")
        QTimer.singleShot(1500, lambda: (
            btn.setText(""),
            btn.setIcon(save_icon(14)),
            btn.setStyleSheet(""),
        ))

    def refresh(self) -> None:
        self._refresh()


# ── Gears sidebar ──────────────────────────────────────────────────────────────
class GearsSidebar(QWidget):
    """Shows a list of named gear sets; double-click opens the Gear window."""

    open_gear = pyqtSignal(str)   # gear set name to open/select
    gear_changed = pyqtSignal()

    def __init__(self, mgr: GearManager, parent=None) -> None:
        super().__init__(parent)
        self._mgr = mgr
        self._setup_ui()

    def _setup_ui(self) -> None:
        layout = QVBoxLayout(self)
        layout.setContentsMargins(4, 4, 4, 4)

        header = QHBoxLayout()
        header.addWidget(QLabel("<b>Gears</b>"))
        header.addStretch()
        save_btn = QPushButton()
        save_btn.setIcon(save_icon(14))
        save_btn.setFixedSize(24, 24)
        save_btn.setToolTip("Save gear sets now")
        save_btn.clicked.connect(lambda: self._save_now(save_btn))
        header.addWidget(save_btn)
        new_btn = QPushButton()
        new_btn.setIcon(plus_icon(12))
        new_btn.setFixedSize(24, 24)
        new_btn.setToolTip("New gear set")
        new_btn.clicked.connect(self._new_gear)
        header.addWidget(new_btn)
        layout.addLayout(header)

        self._list = QListWidget()
        self._list.itemDoubleClicked.connect(self._on_double_click)
        self._list.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self._list.customContextMenuRequested.connect(self._context_menu)
        layout.addWidget(self._list)

        open_btn = QPushButton("Open Gear Window")
        open_btn.clicked.connect(self._open_selected)
        layout.addWidget(open_btn)

        self._refresh()

    def _refresh(self) -> None:
        self._list.clear()
        for name in self._mgr.gear_names():
            item = QListWidgetItem(name)
            item.setData(Qt.ItemDataRole.UserRole, name)
            self._list.addItem(item)

    def _on_double_click(self, item: QListWidgetItem) -> None:
        self.open_gear.emit(item.data(Qt.ItemDataRole.UserRole))

    def _open_selected(self) -> None:
        sel = self._list.currentItem()
        if sel:
            self.open_gear.emit(sel.data(Qt.ItemDataRole.UserRole))
        else:
            self.open_gear.emit("")   # open window without selecting

    def _new_gear(self) -> None:
        name, ok = QInputDialog.getText(self, "New gear set", "Name:")
        if ok and name.strip():
            self._mgr.create(name.strip())
            self._refresh()
            self.gear_changed.emit()

    def _context_menu(self, pos) -> None:
        item = self._list.itemAt(pos)
        if not item:
            return
        name = item.data(Qt.ItemDataRole.UserRole)
        menu = QMenu(self)
        open_act   = menu.addAction("Open…")
        rename_act = menu.addAction("Rename…")
        delete_act = menu.addAction("Delete")
        action = menu.exec(self._list.mapToGlobal(pos))
        if action == open_act:
            self.open_gear.emit(name)
        elif action == rename_act:
            new_name, ok = QInputDialog.getText(self, "Rename", "New name:", text=name)
            if ok and new_name.strip():
                self._mgr.rename(name, new_name.strip())
                self._refresh()
                self.gear_changed.emit()
        elif action == delete_act:
            if QMessageBox.question(self, "Delete", f"Delete gear set '{name}'?") == QMessageBox.StandardButton.Yes:
                self._mgr.delete(name)
                self._refresh()
                self.gear_changed.emit()

    def _save_now(self, btn: QPushButton) -> None:
        self._mgr.save()
        btn.setIcon(QIcon())
        btn.setText("✓")
        btn.setStyleSheet("color: #4c4; font-weight: bold;")
        QTimer.singleShot(1500, lambda: (
            btn.setText(""),
            btn.setIcon(save_icon(14)),
            btn.setStyleSheet(""),
        ))

    def refresh(self) -> None:
        self._refresh()


# ── Main window ────────────────────────────────────────────────────────────────
class MainWindow(QMainWindow):
    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle(APP_NAME)
        self.resize(1400, 800)

        for _icon_name in ("icon.ico", "icon.svg"):
            _icon_path = Path(__file__).parent / _icon_name
            if _icon_path.exists():
                self.setWindowIcon(QIcon(str(_icon_path)))
                break

        self._mgr = CollectionsManager()
        self._gear_mgr = GearManager()
        self._icons = IconCache()
        self._buffs = load_buffs()
        self._all_items: List[Item] = []
        self._collection_filter: str = ""  # "" = no filter
        self._languages: List[tuple] = []  # (label, pak_path)
        self._gear_window: Optional[GearWindow] = None

        self._setup_ui()
        self._setup_menu()

        # Discover languages then load data
        QTimer.singleShot(0, self._init_languages_and_load)

    def _setup_ui(self) -> None:
        central = QWidget()
        self.setCentralWidget(central)
        root_layout = QHBoxLayout(central)
        root_layout.setContentsMargins(0, 0, 0, 0)
        root_layout.setSpacing(0)

        # ── left: collections + gears sidebar ─────────────────────────────────
        left_sidebar = QWidget()
        left_sidebar.setFixedWidth(180)
        left_vbox = QVBoxLayout(left_sidebar)
        left_vbox.setContentsMargins(0, 0, 0, 0)
        left_vbox.setSpacing(0)

        self._collections_sidebar = CollectionsSidebar(self._mgr)
        self._collections_sidebar.collection_selected.connect(self._on_collection_selected)
        self._collections_sidebar.collection_changed.connect(self._on_collection_changed)
        left_vbox.addWidget(self._collections_sidebar, stretch=1)

        sep_h = QFrame()
        sep_h.setFrameShape(QFrame.Shape.HLine)
        left_vbox.addWidget(sep_h)

        self._gears_sidebar = GearsSidebar(self._gear_mgr)
        self._gears_sidebar.open_gear.connect(self._open_gear_window)
        self._gears_sidebar.gear_changed.connect(self._gears_sidebar.refresh)
        left_vbox.addWidget(self._gears_sidebar, stretch=1)

        root_layout.addWidget(left_sidebar)

        sep = QFrame()
        sep.setFrameShape(QFrame.Shape.VLine)
        root_layout.addWidget(sep)

        # ── center+right splitter ──────────────────────────────────────────────
        main_splitter = QSplitter(Qt.Orientation.Horizontal)
        root_layout.addWidget(main_splitter, stretch=1)

        # Center: filter bar + table
        center = QWidget()
        center_layout = QVBoxLayout(center)
        center_layout.setContentsMargins(8, 8, 8, 4)

        # Filter bar
        filter_bar = QHBoxLayout()
        self._search_box = QLineEdit()
        self._search_box.setPlaceholderText("Search items…")
        self._search_box.setClearButtonEnabled(True)
        self._search_box.textChanged.connect(self._on_search)
        filter_bar.addWidget(self._search_box, stretch=1)

        filter_bar.addWidget(QLabel("Language:"))
        self._lang_combo = QComboBox()
        self._lang_combo.setMinimumWidth(100)
        self._lang_combo.currentIndexChanged.connect(self._on_language_change)
        filter_bar.addWidget(self._lang_combo)

        filter_bar.addWidget(QLabel("Type:"))
        self._type_combo = QComboBox()
        self._type_combo.addItem("All types", "")
        self._type_combo.currentIndexChanged.connect(self._on_type_filter)
        filter_bar.addWidget(self._type_combo)

        filter_bar.addWidget(QLabel("Source:"))
        self._source_combo = QComboBox()
        self._source_combo.addItem("All files", "")
        self._source_combo.currentIndexChanged.connect(self._on_source_filter)
        filter_bar.addWidget(self._source_combo)

        self._quest_check = QCheckBox("Quest items only")
        self._quest_check.toggled.connect(self._on_quest_toggle)
        filter_bar.addWidget(self._quest_check)

        center_layout.addLayout(filter_bar)

        # Table
        self._table = QTableView()
        self._table.setSortingEnabled(True)
        self._table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self._table.setSelectionMode(QAbstractItemView.SelectionMode.ExtendedSelection)
        self._table.horizontalHeader().setStretchLastSection(True)
        self._table.verticalHeader().setVisible(False)
        self._table.setAlternatingRowColors(True)
        self._table.verticalHeader().setDefaultSectionSize(ICON_SIZE + 8)
        self._table.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self._table.customContextMenuRequested.connect(self._table_context_menu)
        self._table.selectionModel  # will be set after model
        center_layout.addWidget(self._table)

        # Status bar label inside center
        self._count_label = QLabel("Loading…")
        center_layout.addWidget(self._count_label)

        main_splitter.addWidget(center)

        # Right: detail panel
        self._detail = DetailPanel(self._mgr, self._icons, self._buffs)
        self._detail.setMinimumWidth(300)
        main_splitter.addWidget(self._detail)
        main_splitter.setSizes([900, 350])

        # Status bar
        self.setStatusBar(QStatusBar())

    def _setup_menu(self) -> None:
        menubar = self.menuBar()

        # File menu
        file_menu = menubar.addMenu("File")
        export_act = QAction("Export visible items…", self)
        export_act.setShortcut("Ctrl+E")
        export_act.triggered.connect(self._export)
        file_menu.addAction(export_act)
        file_menu.addSeparator()
        exit_act = QAction("Exit", self)
        exit_act.setShortcut("Ctrl+Alt+X")
        exit_act.triggered.connect(self.close)
        file_menu.addAction(exit_act)

        # Collections menu
        coll_menu = menubar.addMenu("Collections")
        new_coll_act = QAction("New collection…", self)
        new_coll_act.triggered.connect(self._collections_sidebar._new_collection)
        coll_menu.addAction(new_coll_act)

        # Gear menu
        gear_menu = menubar.addMenu("Gear")
        open_gear_act = QAction("Open Gear Window", self)
        open_gear_act.setShortcut("Ctrl+G")
        open_gear_act.triggered.connect(lambda: self._open_gear_window())
        gear_menu.addAction(open_gear_act)
        gear_menu.addSeparator()
        new_gear_act = QAction("New gear set…", self)
        new_gear_act.triggered.connect(self._gears_sidebar._new_gear)
        gear_menu.addAction(new_gear_act)

        # Help menu
        help_menu = menubar.addMenu("Help")
        about_act = QAction("About…", self)
        about_act.triggered.connect(self._show_about)
        help_menu.addAction(about_act)

    def _show_about(self) -> None:
        import platform
        import sys
        from PyQt6.QtWidgets import QDialog, QVBoxLayout, QHBoxLayout, QLabel, QDialogButtonBox
        from PyQt6.QtGui import QPixmap
        from PyQt6.QtCore import Qt
        import settings as _settings

        game_dir = str(_settings.game_dir())
        app_dir  = str(_settings._app_dir())

        try:
            import importlib.metadata
            qt_version = importlib.metadata.version("PyQt6")
        except Exception:
            qt_version = "unknown"

        try:
            from build_info import BUILD_DATE as _build_date
        except ImportError:
            _build_date = "development build"

        lines = [
            f"<b>{APP_NAME}</b>",
            f"Version {APP_VERSION}",
            f'<a href="https://www.alchemydump.com" style="color:#6aaacb;">Alchemy Dump</a>',
            "",
            f"<b>Built:</b> {_build_date}",
            f"<b>Python:</b> {sys.version.split()[0]}",
            f"<b>PyQt6:</b> {qt_version}",
            f"<b>Platform:</b> {platform.system()} {platform.release()} ({platform.machine()})",
            "",
            f"<b>App directory:</b><br>{app_dir}",
            f"<b>Game data path:</b><br>{game_dir}",
        ]

        dlg = QDialog(self)
        dlg.setWindowTitle(f"About {APP_NAME}")
        dlg.setMinimumWidth(460)
        root = QVBoxLayout(dlg)
        root.setSpacing(6)

        # Top row: text on left, icon on right
        top = QHBoxLayout()
        top.setSpacing(12)

        lbl = QLabel("<br>".join(lines))
        lbl.setTextFormat(Qt.TextFormat.RichText)
        lbl.setOpenExternalLinks(True)
        lbl.setWordWrap(True)
        top.addWidget(lbl, stretch=1)

        icon_lbl = QLabel()
        icon_lbl.setFixedSize(110, 110)
        icon_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        for _icon_name in ("icon_image.jpeg", "icon.ico", "icon.svg"):
            _icon_path = Path(__file__).parent / _icon_name
            if _icon_path.exists():
                px = QPixmap(str(_icon_path)).scaled(
                    110, 110,
                    Qt.AspectRatioMode.KeepAspectRatio,
                    Qt.TransformationMode.SmoothTransformation,
                )
                icon_lbl.setPixmap(px)
                break
        top.addWidget(icon_lbl, alignment=Qt.AlignmentFlag.AlignTop)

        root.addLayout(top)
        root.addSpacing(8)

        btns = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok)
        btns.accepted.connect(dlg.accept)
        root.addWidget(btns)

        dlg.exec()

    # ── data loading ───────────────────────────────────────────────────────────

    def _init_languages_and_load(self) -> None:
        self.statusBar().showMessage("Discovering languages…")
        QApplication.processEvents()

        self._languages = discover_languages()

        # Populate language combo (block signals while filling)
        self._lang_combo.blockSignals(True)
        for label, pak_path in self._languages:
            self._lang_combo.addItem(label, str(pak_path))
        # Default to language from settings.ini
        import settings as _settings
        preferred = _settings.default_language().lower()
        for i, (label, _) in enumerate(self._languages):
            if label.lower() == preferred:
                self._lang_combo.setCurrentIndex(i)
                break
        self._lang_combo.blockSignals(False)

        self._load_data()

    def _load_data(self) -> None:
        self.statusBar().showMessage("Loading items…")
        QApplication.processEvents()

        # Load translations for the current language
        pak_path_str = self._lang_combo.currentData()
        translations: dict = {}
        if pak_path_str:
            from pathlib import Path as _Path
            translations = load_translations(_Path(pak_path_str))

        self._all_items = load_items(translations)

        # Build model + proxy
        self._model = ItemTableModel(self._all_items, self._icons)
        self._proxy = ItemSortFilterProxy()
        self._proxy.setSourceModel(self._model)
        self._table.setModel(self._proxy)

        # Column widths
        for col, (_, _, width) in enumerate(COLUMNS):
            self._table.setColumnWidth(col, width)

        # Wire selection
        self._table.selectionModel().selectionChanged.connect(self._on_selection)

        # Sort by Name by default
        self._table.sortByColumn(0, Qt.SortOrder.AscendingOrder)

        # Populate type/source filters (only on first load)
        if self._type_combo.count() == 1:  # only "All types" present
            for t in get_item_types(self._all_items):
                self._type_combo.addItem(t, t)

        if self._source_combo.count() == 1:
            for s in get_source_files(self._all_items):
                self._source_combo.addItem(s, s)

        self._update_count()
        self.statusBar().showMessage(
            f"Loaded {len(self._all_items)} items"
            f"  ·  Language: {self._lang_combo.currentText()}", 3000
        )

    def _on_language_change(self, _: int) -> None:
        """Re-translate display names without re-parsing the XML."""
        if not hasattr(self, "_model") or not self._all_items:
            return
        pak_path_str = self._lang_combo.currentData()
        if not pak_path_str:
            return
        from pathlib import Path as _Path
        translations = load_translations(_Path(pak_path_str))
        apply_translations(self._all_items, translations)
        # Notify the view that cell data changed (correct signal for in-place updates)
        top_left = self._model.index(0, 0)
        bottom_right = self._model.index(
            self._model.rowCount() - 1,
            self._model.columnCount() - 1,
        )
        self._model.dataChanged.emit(top_left, bottom_right)
        # Refresh gear window if open (display names changed)
        if self._gear_window and self._gear_window.isVisible():
            self._gear_window.refresh_items(self._all_items)
        self.statusBar().showMessage(f"Language: {self._lang_combo.currentText()}", 2000)

    # ── filter handlers ────────────────────────────────────────────────────────

    def _on_search(self, text: str) -> None:
        self._proxy.set_search(text)
        self._update_count()

    def _on_type_filter(self, _: int) -> None:
        self._proxy.set_type_filter(self._type_combo.currentData())
        self._update_count()

    def _on_source_filter(self, _: int) -> None:
        self._proxy.set_source_filter(self._source_combo.currentData())
        self._update_count()

    def _on_quest_toggle(self, checked: bool) -> None:
        self._proxy.set_quest_only(checked)
        self._update_count()

    def _on_collection_selected(self, name: str) -> None:
        self._collection_filter = name
        self._apply_collection_filter()
        self._update_count()

    def _apply_collection_filter(self) -> None:
        if not self._collection_filter:
            # Show all — rebuild model with all items
            self._model = ItemTableModel(self._all_items, self._icons)
            self._proxy.setSourceModel(self._model)
        else:
            ids = set(self._mgr.get(self._collection_filter))
            filtered = [i for i in self._all_items if i.id in ids]
            self._model = ItemTableModel(filtered, self._icons)
            self._proxy.setSourceModel(self._model)
        self._table.selectionModel().selectionChanged.connect(self._on_selection)

    def _on_collection_changed(self) -> None:
        if self._collection_filter:
            self._apply_collection_filter()
        self._detail.refresh_collections_display()

    # ── gear window ────────────────────────────────────────────────────────────

    def _open_gear_window(self, gear_name: str = "") -> None:
        """Open (or bring to front) the Gear window, optionally selecting a gear set."""
        if self._gear_window is None or not self._gear_window.isVisible():
            self._gear_window = GearWindow(
                self._gear_mgr, self._all_items, self._icons,
                languages=self._languages,
                current_lang_idx=self._lang_combo.currentIndex(),
                parent=self,
            )
            self._gear_window.gear_changed.connect(self._gears_sidebar.refresh)
        if gear_name:
            self._gear_window.select_gear(gear_name)
        self._gear_window.show()
        self._gear_window.raise_()
        self._gear_window.activateWindow()

    def _update_count(self) -> None:
        visible = self._proxy.rowCount()
        total = len(self._all_items)
        label = f"Showing {visible} of {total} items"
        if self._collection_filter:
            label += f"  (collection: {self._collection_filter})"
        self._count_label.setText(label)

    # ── selection ──────────────────────────────────────────────────────────────

    def _on_selection(self) -> None:
        indexes = self._table.selectionModel().selectedRows()
        if len(indexes) == 1:
            proxy_row = indexes[0].row()
            source_row = self._proxy.mapToSource(self._proxy.index(proxy_row, 0)).row()
            item = self._model.item_at(source_row)
            self._detail.show_item(item)
        else:
            self._detail.show_item(None)

    # ── context menu ───────────────────────────────────────────────────────────

    def _table_context_menu(self, pos) -> None:
        indexes = self._table.selectionModel().selectedRows()
        if not indexes:
            return

        menu = QMenu(self)

        if self._mgr.collection_names():
            add_coll_menu = menu.addMenu("Add to collection")
            for cname in self._mgr.collection_names():
                act = add_coll_menu.addAction(cname)
                act.setData(("collection", cname))

        # Gear: only show when exactly one item is selected
        if len(indexes) == 1 and self._gear_mgr.gear_names():
            gear_menu = menu.addMenu("Assign to gear…")
            for gname in self._gear_mgr.gear_names():
                act = gear_menu.addAction(gname)
                act.setData(("gear_open", gname))

        action = menu.exec(self._table.mapToGlobal(pos))
        if not action or not action.data():
            return

        action_type, payload = action.data()

        if action_type == "collection":
            cname = payload
            for idx in indexes:
                proxy_row = idx.row()
                source_row = self._proxy.mapToSource(self._proxy.index(proxy_row, 0)).row()
                item = self._model.item_at(source_row)
                if item:
                    self._mgr.add_item(cname, item.id)
            self._collections_sidebar.refresh()
            self._detail.refresh_collections_display()

        elif action_type == "gear_open":
            # Open gear window focused on chosen gear set; user then clicks a slot
            self._open_gear_window(payload)

    # ── export ─────────────────────────────────────────────────────────────────

    def _export(self) -> None:
        path, _ = QFileDialog.getSaveFileName(
            self, "Export items", "", "CSV files (*.csv);;JSON files (*.json)"
        )
        if not path:
            return

        # Collect visible items
        items: List[Item] = []
        for row in range(self._proxy.rowCount()):
            source_row = self._proxy.mapToSource(self._proxy.index(row, 0)).row()
            item = self._model.item_at(source_row)
            if item:
                items.append(item)

        if path.endswith(".json"):
            data = [
                {"id": i.id, "name": i.name, "type": i.item_type,
                 "display_name": i.display_name, "weight": i.weight,
                 "price": i.price, **i.attrs}
                for i in items
            ]
            with open(path, "w", encoding="utf-8") as f:
                json.dump(data, f, indent=2, ensure_ascii=False)
        else:
            all_keys = sorted({k for i in items for k in i.attrs})
            with open(path, "w", newline="", encoding="utf-8") as f:
                writer = csv.DictWriter(f, fieldnames=["id", "name", "item_type", "display_name", "display_info"] + all_keys)
                writer.writeheader()
                for i in items:
                    row = {"id": i.id, "name": i.name, "item_type": i.item_type,
                           "display_name": i.display_name, "display_info": i.display_info}
                    row.update(i.attrs)
                    writer.writerow(row)

        self.statusBar().showMessage(f"Exported {len(items)} items to {path}", 4000)

    def closeEvent(self, event) -> None:
        self._mgr.save()
        self._gear_mgr.save()
        if self._gear_window:
            self._gear_window.close()
        self._icons.close()
        super().closeEvent(event)
