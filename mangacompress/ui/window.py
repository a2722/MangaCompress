# -*- coding: utf-8 -*-
"""Main window: header, navigation tabs, pages, status bar, DnD and shortcuts."""
from PyQt5.QtCore import Qt, QPoint, QByteArray, pyqtSignal
from PyQt5.QtGui import QKeySequence
from PyQt5.QtWidgets import (QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
                             QFrame, QLabel, QPushButton, QStackedWidget,
                             QShortcut, QMenu, QApplication)

from .. import __version__
from .widgets import LogoMark, NavTabs, StatusBar, ThemeButton, app_icon
from .pages import TaskPage, SettingsPage

_THEME_LABELS = {"auto": "跟随系统", "fluent": "浅色", "devtool": "深色"}


class MainWindow(QMainWindow):
    addFolderRequested = pyqtSignal()
    openOutputRequested = pyqtSignal()
    themeSelected = pyqtSignal(str)
    pathsDropped = pyqtSignal(list)

    def __init__(self, settings, on_close=None, parent=None):
        super().__init__(parent)
        self.settings = dict(settings or {})
        self._on_close = on_close
        self.setWindowTitle("MangaCompress · 漫画批量压缩")
        self.setWindowIcon(app_icon())
        self.setMinimumSize(1000, 680)
        self.setAcceptDrops(True)
        self._restore_geometry(self.settings.get("window_geometry"))
        self._build_ui()
        self.task_page.restore_splitter_sizes(self.settings.get("splitter_sizes"))
        self.set_theme_pref(self.settings.get("ui_theme", "auto"))
        self._install_shortcuts()

    # ---------------------------------------------------------- layout
    def _build_ui(self):
        central = QWidget()
        root = QVBoxLayout(central)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        header = QFrame()
        header.setObjectName("header")
        header.setFixedHeight(64)
        header_layout = QHBoxLayout(header)
        header_layout.setContentsMargins(20, 0, 20, 0)
        header_layout.setSpacing(12)

        self.logo = LogoMark(28, header)
        header_layout.addWidget(self.logo)

        title_box = QWidget(header)
        title_layout = QVBoxLayout(title_box)
        title_layout.setContentsMargins(0, 0, 0, 0)
        title_layout.setSpacing(0)
        title = QLabel("MangaCompress")
        title.setObjectName("appTitle")
        subtitle = QLabel("漫画批量压缩 · 拖入即压")
        subtitle.setObjectName("appSubtitle")
        title_layout.addWidget(title)
        title_layout.addWidget(subtitle)
        header_layout.addWidget(title_box)
        header_layout.addStretch(1)

        self.theme_button = ThemeButton(header)
        self.theme_button.clicked.connect(self._show_theme_menu)
        header_layout.addWidget(self.theme_button)

        open_btn = QPushButton("打开输出", header)
        open_btn.setObjectName("ghost")
        open_btn.setCursor(Qt.PointingHandCursor)
        open_btn.setToolTip("打开最近一次输出目录")
        open_btn.clicked.connect(self.openOutputRequested.emit)
        header_layout.addWidget(open_btn)

        add_btn = QPushButton("＋ 添加文件夹", header)
        add_btn.setObjectName("primary")
        add_btn.setCursor(Qt.PointingHandCursor)
        add_btn.setToolTip("添加文件夹并自动开始（Ctrl+O）")
        add_btn.clicked.connect(self.addFolderRequested.emit)
        header_layout.addWidget(add_btn)
        root.addWidget(header)

        nav_bar = QFrame()
        nav_bar.setObjectName("navBar")
        nav_bar.setFixedHeight(46)
        nav_layout = QHBoxLayout(nav_bar)
        nav_layout.setContentsMargins(18, 0, 18, 0)
        nav_layout.setSpacing(0)
        self.nav = NavTabs(nav_bar)
        self.nav.set_tabs([("tasks", "任务"), ("settings", "设置")])
        self.nav.currentChanged.connect(self._on_nav)
        nav_layout.addWidget(self.nav)
        nav_layout.addStretch(1)
        version = QLabel("v%s" % __version__)
        version.setObjectName("navVersion")
        nav_layout.addWidget(version)
        root.addWidget(nav_bar)

        self.pages = QStackedWidget()
        self.task_page = TaskPage(self.pages)
        self.settings_page = SettingsPage(self.settings, self.pages)
        self.pages.addWidget(self.task_page)
        self.pages.addWidget(self.settings_page)
        root.addWidget(self.pages, 1)

        self.status = StatusBar(self)
        root.addWidget(self.status)

        self.setCentralWidget(central)

    def _install_shortcuts(self):
        QShortcut(QKeySequence("Ctrl+O"), self).activated.connect(
            self.addFolderRequested.emit)
        delete_shortcut = QShortcut(QKeySequence("Delete"),
                                    self.task_page.table)
        delete_shortcut.setContext(Qt.WidgetWithChildrenShortcut)
        delete_shortcut.activated.connect(
            self.task_page.removeSelectedRequested.emit)
        QShortcut(QKeySequence("Ctrl+1"), self).activated.connect(
            lambda: self.show_page(0))
        QShortcut(QKeySequence("Ctrl+2"), self).activated.connect(
            lambda: self.show_page(1))
        QShortcut(QKeySequence("Ctrl+L"), self).activated.connect(
            self.task_page.focus_log_search)
        QShortcut(QKeySequence("Ctrl+Shift+C"), self).activated.connect(
            self.task_page.copy_visible_log)

    # ---------------------------------------------------------- navigation
    def _on_nav(self, key):
        self.pages.setCurrentIndex(0 if key == "tasks" else 1)

    def show_page(self, index):
        index = 0 if int(index) <= 0 else 1
        self.nav.set_current("tasks" if index == 0 else "settings")
        self.pages.setCurrentIndex(index)

    def set_nav_badge(self, count):
        self.nav.set_badge("tasks", count)

    # ---------------------------------------------------------- theme
    def _show_theme_menu(self):
        current = self.settings_page.theme_value()
        menu = QMenu(self)
        for pref in ("auto", "fluent", "devtool"):
            action = menu.addAction(_THEME_LABELS[pref])
            action.setCheckable(True)
            action.setChecked(pref == current)
            action.triggered.connect(
                lambda _checked=False, p=pref: self.themeSelected.emit(p))
        menu.exec_(self.theme_button.mapToGlobal(
            QPoint(0, self.theme_button.height() + 4)))

    def set_theme_pref(self, pref):
        pref = str(pref or "auto")
        self.theme_button.setToolTip(
            "主题：%s（点击切换）" % _THEME_LABELS.get(pref, _THEME_LABELS["auto"]))
        self.settings_page.set_theme_value(pref)

    # ---------------------------------------------------------- status
    def set_status(self, text, tone="muted"):
        self.status.set_status(text, tone)

    def set_progress(self, value):
        self.status.set_progress(value)

    def set_right(self, text):
        self.status.set_right(text)

    # ---------------------------------------------------------- drag/drop
    def dragEnterEvent(self, event):
        mime = event.mimeData()
        if mime.hasUrls() and any(u.isLocalFile() for u in mime.urls()):
            event.acceptProposedAction()
        else:
            event.ignore()

    def dropEvent(self, event):
        paths = [u.toLocalFile() for u in event.mimeData().urls()
                 if u.isLocalFile()]
        if paths:
            event.acceptProposedAction()
            self.pathsDropped.emit(paths)
        else:
            event.ignore()

    # ---------------------------------------------------------- geometry / close
    def _restore_geometry(self, raw):
        restored = False
        if raw:
            try:
                data = QByteArray.fromBase64(str(raw).encode("ascii"))
                restored = bool(self.restoreGeometry(data))
            except Exception:
                restored = False
        screen = QApplication.primaryScreen()
        area = screen.availableGeometry() if screen is not None else None
        if not restored:
            if area is not None:
                width = min(1180, max(1000, area.width() - 80))
                height = min(820, max(680, area.height() - 80))
                self.resize(width, height)
                self.move(area.x() + (area.width() - width) // 2,
                          area.y() + (area.height() - height) // 2)
            else:
                self.resize(1180, 820)
        elif area is not None:
            # A saved geometry from another monitor/DPI can be off-screen or
            # larger than the current desktop; clamp it before the first show.
            width = min(self.width(), area.width())
            height = min(self.height(), area.height())
            width = max(width, min(1000, area.width()))
            height = max(height, min(680, area.height()))
            self.resize(width, height)
            x = min(max(self.x(), area.left()), area.right() - width + 1)
            y = min(max(self.y(), area.top()), area.bottom() - height + 1)
            self.move(x, y)

    def geometry_b64(self):
        try:
            return self.saveGeometry().toBase64().data().decode("ascii")
        except Exception:
            return ""

    def splitter_sizes(self):
        return self.task_page.splitter_sizes()

    def closeEvent(self, event):
        if self._on_close is not None:
            self._on_close(self, event)
        else:
            event.accept()
        if event.isAccepted():
            super().closeEvent(event)

    # ---------------------------------------------------------- theme refresh
    def refresh_theme(self, theme_name=None):
        self.logo.update()
        self.theme_button.refresh_theme()
        self.task_page.refresh_theme()
        self.settings_page.refresh_theme()
        self.status.refresh_theme()
        self.update()
