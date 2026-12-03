# -*- coding: utf-8 -*-
"""Theme tokens, system theme detection, QSS builder and app-wide application.

Two themes share one QSS template: ``fluent`` (light) and ``devtool`` (dark).
Only token values differ. PyQt5's Fusion style is always used so native
widgets (spin buttons, combo arrows, checkbox indicators) follow the palette
in both themes instead of leaking the light Windows style into the dark one.
"""
import os
import tempfile
from string import Template

from PyQt5.QtCore import QPointF, QRectF, Qt
from PyQt5.QtGui import (QColor, QFont, QPainter, QPainterPath, QPalette,
                         QPen, QPixmap)
from PyQt5.QtWidgets import QApplication

THEMES = ("fluent", "devtool")
DEFAULT_THEME = "fluent"

_FLUENT = {
    "window_bg": "#f3f3f3", "card_bg": "#ffffff", "border": "#e5e5e5",
    "text": "#1b1b1b", "muted": "#6b7688",
    "accent": "#0067c0", "accent_text": "#0067c0",
    "accent_soft": "rgba(0,103,192,0.08)",
    "primary_bg": "#0067c0", "primary_hover": "#1a76c9",
    "primary_pressed": "#005ba3",
    "success": "#2e7d32", "success_soft": "rgba(46,125,50,0.12)",
    "danger": "#c42b1c", "danger_soft": "rgba(196,43,28,0.08)",
    "danger_border": "#f1c0c4", "danger_hover": "rgba(196,43,28,0.14)",
    "warn": "#b45309", "warn_soft": "rgba(180,83,9,0.10)",
    "warn_border": "#e8d07a", "warn_hover": "rgba(180,83,9,0.18)",
    "muted_soft": "rgba(107,118,136,0.14)", "badge_fg": "#3d4756",
    "btn_bg": "#fbfbfb", "btn_border": "#d1d1d1", "btn_hover": "#f2f2f2",
    "btn_pressed": "#ebebeb", "btn_dis_bg": "#f5f5f5",
    "btn_dis_fg": "#9a9a9a", "btn_dis_border": "#e5e5e5",
    "ctl_bg": "#ffffff", "ctl_border": "#d1d1d1",
    "ind_bg": "#ffffff", "ind_border": "#8a8a8a",
    "table_alt": "#fafafa", "table_sel_bg": "#cce4f7",
    "table_sel_fg": "#0f3d5c", "table_grid": "#f0f0f0",
    "head_bg": "#f7f7f7", "head_fg": "#616161",
    "prog_bg": "#e5e5e5", "prog_chunk": "#0067c0",
    "log_bg": "#191919", "log_fg": "#d4d4d4", "log_border": "#e5e5e5",
    "log_ts": "#8a94a6", "log_success": "#8be28b",
    "log_warn": "#f2c97d", "log_error": "#ff8080",
    "sb_handle": "#c8c8c8", "sb_hover": "#b0b0b0",
    "menu_bg": "#ffffff", "menu_border": "#d1d1d1",
    "menu_sel_bg": "#e5f1fb", "menu_sel_fg": "#1b1b1b",
    "tip_bg": "#ffffff", "tip_fg": "#1b1b1b", "tip_border": "#d1d1d1",
}

_DEVTOOL = {
    "window_bg": "#1e1e1e", "card_bg": "#252526", "border": "#3c3c3c",
    "text": "#e0e0e0", "muted": "#9aa4b2",
    "accent": "#4daafc", "accent_text": "#4daafc",
    "accent_soft": "rgba(14,99,156,0.16)",
    "primary_bg": "#0e639c", "primary_hover": "#1177bb",
    "primary_pressed": "#0a4d7a",
    "success": "#6fcf7f", "success_soft": "rgba(111,207,127,0.14)",
    "danger": "#f48771", "danger_soft": "rgba(244,135,113,0.12)",
    "danger_border": "rgba(244,135,113,0.45)",
    "danger_hover": "rgba(244,135,113,0.22)",
    "warn": "#e8b454", "warn_soft": "rgba(232,180,84,0.12)",
    "warn_border": "rgba(232,180,84,0.42)",
    "warn_hover": "rgba(232,180,84,0.22)",
    "muted_soft": "rgba(154,164,178,0.14)", "badge_fg": "#b8c0cc",
    "btn_bg": "#2d2d30", "btn_border": "#3c3c3c", "btn_hover": "#37373d",
    "btn_pressed": "#2f3236", "btn_dis_bg": "#2a2a2a",
    "btn_dis_fg": "#6b6b6b", "btn_dis_border": "#3c3c3c",
    "ctl_bg": "#2d2d30", "ctl_border": "#3c3c3c",
    "ind_bg": "#2d2d30", "ind_border": "#9a9a9a",
    "table_alt": "#2d2d30", "table_sel_bg": "#094771",
    "table_sel_fg": "#ffffff", "table_grid": "#333333",
    "head_bg": "#2d2d30", "head_fg": "#cccccc",
    "prog_bg": "#3c3c3c", "prog_chunk": "#007acc",
    "log_bg": "#1b1b1b", "log_fg": "#d4d4d4", "log_border": "#3c3c3c",
    "log_ts": "#9aa4b2", "log_success": "#4ec9b0",
    "log_warn": "#dcdcaa", "log_error": "#f44747",
    "sb_handle": "#4a4a4a", "sb_hover": "#5a5a5a",
    "menu_bg": "#252526", "menu_border": "#454545",
    "menu_sel_bg": "#094771", "menu_sel_fg": "#ffffff",
    "tip_bg": "#252526", "tip_fg": "#cccccc", "tip_border": "#454545",
}

_TOKENS = {"fluent": _FLUENT, "devtool": _DEVTOOL}
_CURRENT = {"theme": DEFAULT_THEME}

# ---------------------------------------------------------------------------
# QSS: one template, token substitution. Qt style sheets do not support
# variables, so every colour is a $placeholder.
# ---------------------------------------------------------------------------
_QSS = Template("""
QMainWindow, QDialog { background: $window_bg; }
QWidget {
    color: $text;
    font-family: "Microsoft YaHei UI";
    font-size: 9.5pt;
}
QLabel { background: transparent; }
QFrame { background: transparent; }
QStackedWidget, QScrollArea { background: transparent; }
QScrollArea#settingsScroll { border: none; background: transparent; }
QWidget#settingsHost { background: transparent; }

QFrame#card {
    background: $card_bg;
    border: 1px solid $border;
    border-radius: 8px;
}
QLabel#appTitle { font-size: 18px; font-weight: 700; color: $accent_text; }
QLabel#appSubtitle { font-size: 11px; color: $muted; }
QLabel#cardTitle { font-size: 14px; font-weight: 600; color: $text; }
QLabel#cardHint { font-size: 11px; color: $muted; }
QLabel#fieldLabel { font-size: 12px; color: $muted; }
QLabel#noteLabel { font-size: 11px; color: $muted; }
QLabel#navVersion { font-size: 11px; color: $muted; }
QLabel#statValue { font-size: 20px; font-weight: 700; color: $text; }
QLabel#statValue[tone="success"] { color: $success; }
QLabel#statLabel { font-size: 11px; color: $muted; }
QLabel#jobName { font-size: 12px; font-weight: 600; color: $text; }
QLabel#jobPath { font-family: Consolas, "Cascadia Mono", monospace; font-size: 10px; color: $muted; }
QLabel#jobOut { font-family: Consolas, "Cascadia Mono", monospace; font-size: 10px; color: $muted; }
QLabel#jobPct { font-size: 11px; color: $muted; }
QLabel#emptyOverlay { font-size: 12px; color: $muted; }
QLabel#aboutTitle { font-size: 15px; font-weight: 700; color: $text; }

QPushButton {
    background: $btn_bg;
    border: 1px solid $btn_border;
    border-radius: 4px;
    padding: 5px 12px;
    color: $text;
    min-height: 24px;
}
QPushButton:hover { background: $btn_hover; }
QPushButton:pressed { background: $btn_pressed; }
QPushButton:disabled {
    background: $btn_dis_bg; color: $btn_dis_fg; border-color: $btn_dis_border;
}
QPushButton#primary {
    background: $primary_bg; color: #ffffff;
    border: 1px solid $primary_bg; font-weight: 600;
}
QPushButton#primary:hover { background: $primary_hover; border-color: $primary_hover; }
QPushButton#primary:pressed { background: $primary_pressed; }
QPushButton#primary:disabled {
    background: $btn_dis_bg; color: $btn_dis_fg; border-color: $btn_dis_border;
}
QPushButton#danger {
    background: $danger_soft; color: $danger;
    border: 1px solid $danger_border; font-weight: 600;
}
QPushButton#danger:hover { background: $danger_hover; }
QPushButton#danger:disabled {
    background: $btn_dis_bg; color: $btn_dis_fg; border-color: $btn_dis_border;
}
QPushButton#pause {
    background: $warn_soft; color: $warn;
    border: 1px solid $warn_border; font-weight: 600;
}
QPushButton#pause:hover { background: $warn_hover; }
QPushButton#pause:disabled {
    background: $btn_dis_bg; color: $btn_dis_fg; border-color: $btn_dis_border;
}
QPushButton#ghost { background: transparent; border: 1px solid transparent; color: $text; }
QPushButton#ghost:hover { background: $btn_hover; }
QPushButton#ghost:disabled { background: transparent; color: $btn_dis_fg; }
QPushButton#ghostSm {
    background: transparent; border: 1px solid transparent; color: $muted;
    padding: 2px 8px; min-height: 20px; font-size: 11px;
}
QPushButton#ghostSm:hover { background: $btn_hover; color: $text; }
QPushButton#themeButton {
    background: transparent; border: 1px solid transparent;
    border-radius: 16px; font-size: 16px; color: $text; padding: 0;
    min-width: 32px; max-width: 32px; min-height: 32px; max-height: 32px;
}
QPushButton#themeButton:hover { background: $btn_hover; border-color: $border; }

QLineEdit, QSpinBox, QComboBox {
    background: $ctl_bg; border: 1px solid $ctl_border; border-radius: 4px;
    padding: 4px 8px; min-height: 20px; color: $text;
    selection-background-color: $primary_bg; selection-color: #ffffff;
}
QLineEdit:focus, QSpinBox:focus, QComboBox:focus, QComboBox:on {
    border: 1px solid $accent;
}
QSpinBox { min-width: 84px; }
QComboBox { min-width: 150px; }
QComboBox QAbstractItemView {
    background: $menu_bg; border: 1px solid $menu_border; color: $text;
    selection-background-color: $menu_sel_bg; selection-color: $menu_sel_fg;
    outline: none;
}
QCheckBox { spacing: 7px; color: $text; }

QProgressBar {
    background: $prog_bg; border: none; border-radius: 4px;
    min-height: 6px; max-height: 8px;
}
QProgressBar::chunk { background: $prog_chunk; border-radius: 4px; }
QProgressBar#jobProg { min-height: 6px; max-height: 6px; border-radius: 3px; }
QProgressBar#jobProg::chunk { border-radius: 3px; }
QProgressBar#thinProg { min-height: 5px; max-height: 5px; border-radius: 2px; }
QProgressBar#thinProg::chunk { border-radius: 2px; }

QTableWidget#jobTable {
    background: $card_bg; border: none; color: $text;
    alternate-background-color: $table_alt;
    selection-background-color: $table_sel_bg; selection-color: $table_sel_fg;
    gridline-color: $table_grid; outline: none;
}
QTableWidget#jobTable::item { border-bottom: 1px solid $table_grid; padding: 0 6px; }
QTableWidget#jobTable::item:selected {
    background: $table_sel_bg; color: $table_sel_fg;
}
QHeaderView::section {
    background: $head_bg; color: $head_fg; font-weight: 600;
    border: none; border-bottom: 1px solid $border;
    padding: 6px 8px; font-size: 11px;
}
QTableCornerButton::section { background: $head_bg; border: none; }

QTextEdit#logText {
    background: $log_bg; color: $log_fg; border: 1px solid $log_border;
    border-radius: 6px; padding: 6px;
    font-family: Consolas, "Cascadia Mono", monospace; font-size: 9pt;
}
QLabel#liveDot { font-size: 13px; }

QFrame#statusBar { background: $window_bg; border-top: 1px solid $border; }
QLabel#statusText { font-size: 12px; color: $text; }
QLabel#statusDot { font-size: 11px; }
QLabel#statusRight { font-size: 11px; color: $muted; }

QFrame#navBar { background: transparent; border-bottom: 1px solid $border; }
QPushButton#navTab {
    background: transparent; border: none;
    border-bottom: 2px solid transparent; border-radius: 0;
    padding: 0; color: $muted; font-size: 13px; min-height: 44px;
}
QPushButton#navTab:hover { color: $text; }
QPushButton#navTab[active="true"] {
    color: $accent_text; border-bottom: 2px solid $accent_text; font-weight: 600;
}
QPushButton#navTab[active="false"] {
    color: $muted; border-bottom: 2px solid transparent;
}
QPushButton#navTab[active="true"] QLabel { color: $accent_text; font-weight: 600; }
QPushButton#navTab[active="false"] QLabel { color: $muted; }
QLabel#navBadge {
    background: $muted_soft; color: $badge_fg; border: 1px solid $border;
    border-radius: 999px; padding: 0 7px; font-size: 10px; font-weight: 600;
}

QFrame#dropZone {
    background: $card_bg; border: 1px dashed $border; border-radius: 10px;
}
QFrame#dropZone:hover, QFrame#dropZone[hover="true"] {
    background: $accent_soft; border-color: $accent;
}
QLabel#dropTitle { font-size: 14px; font-weight: 600; color: $text; }
QLabel#dropSubtitle { font-size: 11px; color: $muted; }
QFrame#sampleDropZone {
    background: $card_bg; border: 1px dashed $warn_border; border-radius: 10px;
}
QFrame#sampleDropZone:hover, QFrame#sampleDropZone[hover="true"] {
    background: $warn_soft; border-color: $warn;
}
QLabel#sampleTitle { font-size: 12px; font-weight: 600; color: $warn; }
QLabel#sampleSubtitle { font-size: 10px; color: $muted; }

QFrame#segBox {
    background: $ctl_bg; border: 1px solid $ctl_border; border-radius: 4px;
}
QPushButton#segItem {
    background: transparent; border: none; border-radius: 3px;
    padding: 3px 10px; color: $muted; font-size: 11px; min-height: 20px;
}
QPushButton#segItem:hover { background: $btn_hover; color: $text; }
QPushButton#segItem[active="true"] {
    background: $accent_soft; color: $accent_text; font-weight: 600;
}

QLabel#statusPill {
    border-radius: 9px; padding: 1px 9px; font-size: 11px; font-weight: 600;
}
QLabel#statusPill[tone="wait"] { color: $muted; background: $muted_soft; }
QLabel#statusPill[tone="running"] { color: $accent_text; background: $accent_soft; }
QLabel#statusPill[tone="done"] { color: $success; background: $success_soft; }
QLabel#statusPill[tone="stopped"] { color: $warn; background: $warn_soft; }
QLabel#statusPill[tone="failed"] { color: $danger; background: $danger_soft; }

QSplitter::handle { background: transparent; }
QSplitter::handle:vertical { height: 8px; }
QSplitter::handle:horizontal { width: 8px; }

QMenu {
    background: $menu_bg; border: 1px solid $menu_border; padding: 4px;
}
QMenu::item { padding: 6px 20px; border-radius: 4px; }
QMenu::item:selected { background: $menu_sel_bg; color: $menu_sel_fg; }
QMenu::item:disabled { color: $btn_dis_fg; }
QMenu::separator { height: 1px; background: $menu_border; margin: 4px 6px; }

QToolTip {
    background: $tip_bg; color: $tip_fg; border: 1px solid $tip_border;
    border-radius: 4px; padding: 4px 6px;
}
QLabel#toastBubble {
    background: $text; color: $window_bg;
    border-radius: 8px; padding: 9px 16px; font-size: 12px;
}

QScrollBar:vertical {
    background: transparent; border: none; margin: 0; width: 10px;
}
QScrollBar::handle:vertical {
    background: $sb_handle; border-radius: 5px; min-height: 24px;
}
QScrollBar::handle:vertical:hover { background: $sb_hover; }
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {
    height: 0; background: transparent; border: none;
}
QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical { background: transparent; }
QScrollBar:horizontal {
    background: transparent; border: none; margin: 0; height: 10px;
}
QScrollBar::handle:horizontal {
    background: $sb_handle; border-radius: 5px; min-width: 24px;
}
QScrollBar::handle:horizontal:hover { background: $sb_hover; }
QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal {
    width: 0; background: transparent; border: none;
}
QScrollBar::add-page:horizontal, QScrollBar::sub-page:horizontal { background: transparent; }
""")


def tokens(theme=None):
    """Return the token dict for *theme* (default: currently applied theme)."""
    return _TOKENS.get(str(theme or current_theme()).lower(), _FLUENT)


def build_qss(theme=DEFAULT_THEME):
    """Render the shared QSS with one theme's tokens."""
    tk = _TOKENS.get(str(theme or "").lower(), _FLUENT)
    return _QSS.substitute(**tk)


def detect_system_theme():
    """Read HKCU AppsUseLightTheme; fall back to light on any error."""
    try:
        import winreg
        with winreg.OpenKey(
                winreg.HKEY_CURRENT_USER,
                r"Software\Microsoft\Windows\CurrentVersion\Themes\Personalize") as k:
            value, _ = winreg.QueryValueEx(k, "AppsUseLightTheme")
        return "fluent" if int(value) else "devtool"
    except Exception:
        return DEFAULT_THEME


def resolve_theme(pref):
    """Resolve a stored preference (auto/fluent/devtool) to a concrete theme."""
    p = str(pref or "auto").strip().lower()
    if p in ("light", "fluent"):
        return "fluent"
    if p in ("dark", "devtool"):
        return "devtool"
    return detect_system_theme()


def current_theme():
    """Name of the theme most recently applied."""
    return _CURRENT["theme"]


def shadow_alpha(theme=None):
    """Drop-shadow alpha for card effects (heavier in the dark theme)."""
    return 110 if str(theme or current_theme()).lower() == "devtool" else 24


def qcolor(spec, fallback="#000000"):
    """QColor from a token string, including ``rgba(r,g,b,a)`` notation."""
    s = str(spec or "").strip()
    try:
        if s.startswith("rgba(") and s.endswith(")"):
            parts = [p.strip() for p in s[5:-1].split(",")]
            if len(parts) == 4:
                r, g, b = (int(round(float(p))) for p in parts[:3])
                a = float(parts[3])
                if a <= 1.0:
                    a = int(round(a * 255))
                return QColor(max(0, min(255, r)), max(0, min(255, g)),
                              max(0, min(255, b)), max(0, min(255, int(a))))
        return QColor(s)
    except Exception:
        return QColor(fallback)


def _palette(theme):
    tk = tokens(theme)
    dark = str(theme).lower() == "devtool"
    pal = QPalette()
    pal.setColor(QPalette.Window, qcolor(tk["window_bg"]))
    pal.setColor(QPalette.WindowText, qcolor(tk["text"]))
    pal.setColor(QPalette.Base, qcolor(tk["card_bg"]))
    pal.setColor(QPalette.AlternateBase, qcolor(tk["table_alt"]))
    pal.setColor(QPalette.Text, qcolor(tk["text"]))
    pal.setColor(QPalette.Button, qcolor(tk["btn_bg"]))
    pal.setColor(QPalette.ButtonText, qcolor(tk["text"]))
    pal.setColor(QPalette.Highlight, qcolor(tk["table_sel_bg"]))
    pal.setColor(QPalette.HighlightedText, qcolor(tk["table_sel_fg"]))
    pal.setColor(QPalette.ToolTipBase, qcolor(tk["tip_bg"]))
    pal.setColor(QPalette.ToolTipText, qcolor(tk["tip_fg"]))
    pal.setColor(QPalette.PlaceholderText, qcolor(tk["muted"]))
    pal.setColor(QPalette.BrightText, QColor("#ff5555"))
    pal.setColor(QPalette.Link, qcolor(tk["accent"]))
    for role in (QPalette.Text, QPalette.ButtonText, QPalette.WindowText):
        pal.setColor(QPalette.Disabled, role, qcolor(tk["btn_dis_fg"]))
    pal.setColor(QPalette.Disabled, QPalette.Base, qcolor(tk["btn_dis_bg"]))
    pal.setColor(QPalette.Disabled, QPalette.Button, qcolor(tk["btn_dis_bg"]))
    if not dark:
        pal.setColor(QPalette.Disabled, QPalette.Highlight, qcolor("#e5e5e5"))
    return pal


def _check_icon_path(theme_name):
    """Generate (once) a checked-indicator pixmap so the tick has a filled box."""
    try:
        directory = os.path.join(tempfile.gettempdir(), "mangacompress_ui_assets")
        os.makedirs(directory, exist_ok=True)
        path = os.path.join(directory, "check_%s.png" % theme_name)
        if os.path.exists(path):
            return path.replace("\\", "/")
        tk = tokens(theme_name)
        size = 30
        pixmap = QPixmap(size, size)
        pixmap.fill(Qt.transparent)
        painter = QPainter(pixmap)
        try:
            painter.setRenderHint(QPainter.Antialiasing, True)
            painter.setPen(Qt.NoPen)
            painter.setBrush(qcolor(tk["primary_bg"]))
            painter.drawRoundedRect(QRectF(1, 1, size - 2, size - 2), 6, 6)
            pen = QPen(QColor("#ffffff"))
            pen.setWidthF(4.0)
            pen.setCapStyle(Qt.RoundCap)
            pen.setJoinStyle(Qt.RoundJoin)
            painter.setPen(pen)
            painter.setBrush(Qt.NoBrush)
            mark = QPainterPath()
            mark.moveTo(7, 15)
            mark.lineTo(QPointF(13, 21))
            mark.lineTo(QPointF(23, 9))
            painter.drawPath(mark)
        finally:
            painter.end()
        if not pixmap.save(path, "PNG"):
            return ""
        return path.replace("\\", "/")
    except Exception:
        return ""


def apply_theme(app, theme):
    """Apply *theme* (Fusion + palette + QSS + font) to *app*."""
    name = str(theme or "").lower()
    if name not in THEMES:
        name = DEFAULT_THEME
    if app is None:
        app = QApplication.instance()
    if app is None:
        return name
    app.setStyle("Fusion")
    app.setPalette(_palette(name))
    font = QFont("Microsoft YaHei UI")
    font.setPointSizeF(9.5)
    app.setFont(font)
    qss = build_qss(name)
    check_icon = _check_icon_path(name)
    if check_icon:
        qss += (
            '\nQCheckBox::indicator:checked {'
            ' width: 15px; height: 15px; border: none;'
            ' background: transparent; image: url("%s"); }\n' % check_icon
        )
    app.setStyleSheet(qss)
    _CURRENT["theme"] = name
    return name


def repolish(widget):
    """Re-evaluate dynamic-property selectors after setProperty()."""
    try:
        widget.style().unpolish(widget)
        widget.style().polish(widget)
        widget.update()
    except Exception:
        pass


def repolish_tree(widget):
    """Repolish a widget and all its QLabel children (descendant rules)."""
    from PyQt5.QtWidgets import QLabel
    repolish(widget)
    try:
        for child in widget.findChildren(QLabel):
            repolish(child)
    except Exception:
        pass
