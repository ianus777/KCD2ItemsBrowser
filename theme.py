"""
Dark theme for KCD2 Items Browser.
Applied once at startup via apply_dark_theme(app).
"""

from PyQt6.QtGui import QColor, QIcon, QImage, QPalette, QPixmap
from PyQt6.QtWidgets import QApplication


# ── SVG icon helper ────────────────────────────────────────────────────────────

def svg_icon(svg: str, size: int = 16) -> QIcon:
    """Render an SVG string to a QIcon at the given pixel size."""
    from PyQt6.QtSvg import QSvgRenderer
    from PyQt6.QtGui import QPainter
    from PyQt6.QtCore import QRectF, QByteArray
    renderer = QSvgRenderer(QByteArray(svg.encode()))
    img = QImage(size, size, QImage.Format.Format_ARGB32)
    img.fill(0)
    painter = QPainter(img)
    renderer.render(painter, QRectF(0, 0, size, size))
    painter.end()
    return QIcon(QPixmap.fromImage(img))


# ── icon SVGs ──────────────────────────────────────────────────────────────────

_SAVE_SVG = """
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 16 16">
  <rect x="1" y="1" width="14" height="14" rx="2" fill="#5a8aaa"/>
  <rect x="4"  y="1" width="7" height="5"  fill="#a8cce0"/>
  <rect x="6"  y="1" width="2" height="4"  fill="#4a7a9a"/>
  <rect x="2"  y="8" width="12" height="7" rx="1" fill="#a8cce0"/>
  <rect x="3.5" y="9.5" width="9" height="4.5" fill="#7aaac4"/>
</svg>
"""

_PLUS_SVG = """
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 16 16">
  <rect x="7" y="2"  width="2" height="12" rx="1" fill="#aaaaaa"/>
  <rect x="2" y="7"  width="12" height="2" rx="1" fill="#aaaaaa"/>
</svg>
"""

_RENAME_SVG = """
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 16 16">
  <polygon points="2,12 9,5 11,7 4,14" fill="#aaaaaa"/>
  <polygon points="9,5 11,3 13,5 11,7" fill="#cccccc"/>
  <polygon points="11,3 12.5,1.5 14.5,3.5 13,5" fill="#888888"/>
  <rect x="2" y="14" width="6" height="1.5" rx="0.5" fill="#777777"/>
</svg>
"""

_DELETE_SVG = """
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 16 16">
  <rect x="5.5" y="1"   width="5"  height="2"   rx="1"   fill="#aa6666"/>
  <rect x="2"   y="3"   width="12" height="1.5" rx="0.5" fill="#aa6666"/>
  <path d="M3.5 5 L4.5 14.5 Q4.6 15 5.5 15 L10.5 15 Q11.4 15 11.5 14.5 L12.5 5 Z" fill="#aa6666"/>
  <rect x="7.3" y="6.5" width="1.4" height="6.5" rx="0.5" fill="#cc8888"/>
  <rect x="5.0" y="6.5" width="1.4" height="6.5" rx="0.5" fill="#cc8888"/>
  <rect x="9.6" y="6.5" width="1.4" height="6.5" rx="0.5" fill="#cc8888"/>
</svg>
"""

_COPY_SVG = """
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 16 16">
  <rect x="5" y="1" width="8" height="10" rx="1.5" fill="#5a8aaa"/>
  <rect x="3" y="5" width="8" height="10" rx="1.5" fill="#a8cce0"/>
  <rect x="5" y="8"  width="4" height="1"   rx="0.5" fill="#4a7a9a"/>
  <rect x="5" y="10" width="4" height="1"   rx="0.5" fill="#4a7a9a"/>
  <rect x="5" y="12" width="2.5" height="1" rx="0.5" fill="#4a7a9a"/>
</svg>
"""

def save_icon(size: int = 16) -> QIcon:
    return svg_icon(_SAVE_SVG, size)

def plus_icon(size: int = 16) -> QIcon:
    return svg_icon(_PLUS_SVG, size)

def rename_icon(size: int = 16) -> QIcon:
    return svg_icon(_RENAME_SVG, size)

def delete_icon(size: int = 16) -> QIcon:
    return svg_icon(_DELETE_SVG, size)

def copy_icon(size: int = 16) -> QIcon:
    return svg_icon(_COPY_SVG, size)


def apply_dark_theme(app: QApplication) -> None:
    import settings as _settings
    c = _settings.theme_colors()

    app.setStyle("Fusion")

    p = QPalette()

    # ── base surfaces ──────────────────────────────────────────────────────────
    bg          = QColor(c["bg"])
    surface     = QColor(c["surface"])
    surface_mid = QColor(c["surface"]).lighter(115)
    surface_alt = QColor(c["surface_alt"])
    border      = QColor("#2e2e2e")

    # ── text ───────────────────────────────────────────────────────────────────
    text        = QColor(c["text"])
    text_dim    = QColor("#7a7a7a")
    text_bright = QColor("#f0f0f0")

    # ── accent ─────────────────────────────────────────────────────────────────
    accent      = QColor(c["accent"])
    accent_hi   = QColor(c["accent"]).lighter(120)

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
