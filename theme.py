"""
Dark theme for KCD2 Items Browser.
Applied once at startup via apply_dark_theme(app).
"""

from PyQt6.QtGui import QColor, QPalette
from PyQt6.QtWidgets import QApplication


def apply_dark_theme(app: QApplication) -> None:
    app.setStyle("Fusion")

    p = QPalette()

    # ── base surfaces ──────────────────────────────────────────────────────────
    bg          = QColor("#141414")   # window background
    surface     = QColor("#1c1c1c")   # widget / panel background
    surface_mid = QColor("#222222")   # group boxes, tool bars
    surface_alt = QColor("#191919")   # alternating table row (very subtle)
    border      = QColor("#2e2e2e")   # frame / separator

    # ── text ───────────────────────────────────────────────────────────────────
    text        = QColor("#d8d8d8")   # primary text
    text_dim    = QColor("#7a7a7a")   # disabled / placeholder
    text_bright = QColor("#f0f0f0")   # highlighted text

    # ── accent (muted steel-blue instead of vivid Qt blue) ────────────────────
    accent      = QColor("#3a5a78")   # selection background
    accent_hi   = QColor("#4a6e8f")   # hovered selection / focus

    # ── roles ──────────────────────────────────────────────────────────────────
    p.setColor(QPalette.ColorRole.Window,          bg)
    p.setColor(QPalette.ColorRole.WindowText,      text)
    p.setColor(QPalette.ColorRole.Base,            surface)
    p.setColor(QPalette.ColorRole.AlternateBase,   surface_alt)
    p.setColor(QPalette.ColorRole.ToolTipBase,     surface_mid)
    p.setColor(QPalette.ColorRole.ToolTipText,     text)
    p.setColor(QPalette.ColorRole.Text,            text)
    p.setColor(QPalette.ColorRole.Button,          surface_mid)
    p.setColor(QPalette.ColorRole.ButtonText,      text)
    p.setColor(QPalette.ColorRole.BrightText,      text_bright)
    p.setColor(QPalette.ColorRole.Link,            accent_hi)
    p.setColor(QPalette.ColorRole.Highlight,       accent)
    p.setColor(QPalette.ColorRole.HighlightedText, text_bright)
    p.setColor(QPalette.ColorRole.Mid,             border)
    p.setColor(QPalette.ColorRole.Dark,            QColor("#0e0e0e"))
    p.setColor(QPalette.ColorRole.Shadow,          QColor("#080808"))
    p.setColor(QPalette.ColorRole.Light,           surface_mid)

    # disabled group
    p.setColor(QPalette.ColorGroup.Disabled, QPalette.ColorRole.WindowText, text_dim)
    p.setColor(QPalette.ColorGroup.Disabled, QPalette.ColorRole.Text,       text_dim)
    p.setColor(QPalette.ColorGroup.Disabled, QPalette.ColorRole.ButtonText, text_dim)
    p.setColor(QPalette.ColorGroup.Disabled, QPalette.ColorRole.Highlight,  border)
    p.setColor(QPalette.ColorGroup.Disabled, QPalette.ColorRole.HighlightedText, text_dim)

    app.setPalette(p)

    # Fine-tune a few widgets via stylesheet that the palette can't reach cleanly
    app.setStyleSheet("""
        QGroupBox {
            border: 1px solid #2e2e2e;
            border-radius: 4px;
            margin-top: 6px;
            padding-top: 4px;
            color: #888;
        }
        QGroupBox::title {
            subcontrol-origin: margin;
            left: 8px;
        }
        QTableView {
            gridline-color: #252525;
            border: 1px solid #2e2e2e;
        }
        QHeaderView::section {
            background-color: #1e1e1e;
            color: #aaa;
            border: none;
            border-right: 1px solid #2e2e2e;
            border-bottom: 1px solid #2e2e2e;
            padding: 3px 6px;
        }
        QScrollBar:vertical {
            background: #181818;
            width: 10px;
        }
        QScrollBar::handle:vertical {
            background: #383838;
            min-height: 20px;
            border-radius: 5px;
        }
        QScrollBar::handle:vertical:hover {
            background: #4a4a4a;
        }
        QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical { height: 0; }
        QScrollBar:horizontal {
            background: #181818;
            height: 10px;
        }
        QScrollBar::handle:horizontal {
            background: #383838;
            min-width: 20px;
            border-radius: 5px;
        }
        QScrollBar::handle:horizontal:hover {
            background: #4a4a4a;
        }
        QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal { width: 0; }
        QSplitter::handle {
            background: #2a2a2a;
        }
        QComboBox {
            background: #222;
            border: 1px solid #333;
            border-radius: 3px;
            padding: 2px 6px;
        }
        QComboBox::drop-down { border: none; }
        QComboBox QAbstractItemView {
            background: #1e1e1e;
            selection-background-color: #3a5a78;
        }
        QLineEdit {
            background: #1e1e1e;
            border: 1px solid #333;
            border-radius: 3px;
            padding: 2px 6px;
            color: #d8d8d8;
        }
        QPushButton {
            background: #252525;
            border: 1px solid #333;
            border-radius: 3px;
            padding: 3px 10px;
            color: #d0d0d0;
        }
        QPushButton:hover  { background: #2e2e2e; }
        QPushButton:pressed { background: #1a1a1a; }
        QListWidget {
            background: #1c1c1c;
            border: 1px solid #2e2e2e;
        }
        QStatusBar { background: #141414; color: #666; }
        QMenuBar { background: #181818; color: #ccc; }
        QMenuBar::item:selected { background: #3a5a78; }
        QMenu { background: #1e1e1e; border: 1px solid #333; color: #ccc; }
        QMenu::item:selected { background: #3a5a78; }
        QToolBar { background: #181818; border: none; }
        QCheckBox { color: #ccc; }
    """)
