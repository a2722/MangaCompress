# -*- coding: utf-8 -*-
"""Reusable Fluent/devtool widgets for the MangaCompress window."""
import html
import os
import time

from PyQt5.QtCore import (Qt, QTimer, QPropertyAnimation, QEasingCurve,
                          QPointF, QRectF, pyqtSignal)
from PyQt5.QtGui import (QColor, QIcon, QPainter, QPainterPath, QPen,
                         QPixmap, QTextCursor)
from PyQt5.QtWidgets import (QWidget, QFrame, QLabel, QPushButton, QVBoxLayout,
                             QHBoxLayout, QProgressBar, QTableWidget,
                             QTableWidgetItem, QHeaderView, QAbstractItemView,
                             QMenu, QSizePolicy, QApplication,
                             QGraphicsDropShadowEffect, QGraphicsOpacityEffect,
                             QTextEdit, QLineEdit, QCheckBox)

from .. import config
from . import theme

_IMAGE_EXTS = set(config.IMG_EXT)


def _image_paths(mime):
    """Local image paths in a drop payload (folders/non-images are ignored)."""
    try:
        return [u.toLocalFile() for u in mime.urls()
                if u.isLocalFile()
                and os.path.splitext(u.toLocalFile())[1].lower() in _IMAGE_EXTS]
    except Exception:
        return []

_STATUS_TONE = {
    "等待": "wait", "压缩中": "running", "完成": "done",
    "已停止": "stopped", "失败": "failed",
}


def _clear_layout(layout):
    while layout.count():
        item = layout.takeAt(0)
        widget = item.widget() if item is not None else None
        if widget is not None:
            widget.setParent(None)
            widget.deleteLater()


def _passthrough(widget):
    """Let mouse events fall through a table cell widget to the table itself."""
    widget.setAttribute(Qt.WA_TransparentForMouseEvents, True)
    for child in widget.findChildren(QWidget):
        child.setAttribute(Qt.WA_TransparentForMouseEvents, True)


class ElidedLabel(QLabel):
    """QLabel that elides its full text on resize and exposes the full tooltip."""

    def __init__(self, text="", mode=Qt.ElideMiddle, parent=None):
        super().__init__("", parent)
        self._full = str(text or "")
        self._mode = mode
        self.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Preferred)
        self.setToolTip(self._full)
        self._apply()

    def set_full_text(self, text):
        self._full = str(text or "")
        self.setToolTip(self._full)
        self._apply()

    def full_text(self):
        return self._full

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self._apply()

    def changeEvent(self, event):
        super().changeEvent(event)
        self._apply()

    def _apply(self):
        width = max(0, self.width() - 2)
        if width <= 0:
            return
        self.setText(self.fontMetrics().elidedText(self._full, self._mode, width))


class DropIcon(QWidget):
    """Small painted circle icon used by the drop zones."""

    def __init__(self, kind="download", role="accent", size=46, parent=None):
        super().__init__(parent)
        self.kind = kind
        self.role = role
        self.setFixedSize(size, size)
        self.setAttribute(Qt.WA_TransparentForMouseEvents, True)

    def paintEvent(self, event):
        tk = theme.tokens()
        color = theme.qcolor(tk.get(self.role, tk["accent"]))
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing, True)
        size = float(min(self.width(), self.height()))
        bg = QColor(color)
        bg.setAlpha(30)
        painter.setPen(Qt.NoPen)
        painter.setBrush(bg)
        painter.drawEllipse(QRectF(1, 1, size - 2, size - 2))
        pen = QPen(color)
        pen.setWidthF(2.0)
        pen.setCapStyle(Qt.RoundCap)
        pen.setJoinStyle(Qt.RoundJoin)
        painter.setPen(pen)
        painter.setBrush(Qt.NoBrush)
        s = size
        if self.kind == "image":
            painter.drawRoundedRect(
                QRectF(s * 0.28, s * 0.31, s * 0.44, s * 0.34), 2, 2)
            painter.drawEllipse(QPointF(s * 0.38, s * 0.41), s * 0.035, s * 0.035)
            path = QPainterPath()
            path.moveTo(s * 0.31, s * 0.63)
            path.lineTo(s * 0.43, s * 0.49)
            path.lineTo(s * 0.52, s * 0.58)
            path.lineTo(s * 0.61, s * 0.51)
            path.lineTo(s * 0.69, s * 0.63)
            painter.drawPath(path)
        elif self.kind == "plus":
            painter.drawLine(QPointF(s * 0.5, s * 0.30),
                             QPointF(s * 0.5, s * 0.70))
            painter.drawLine(QPointF(s * 0.30, s * 0.5),
                             QPointF(s * 0.70, s * 0.5))
        else:
            painter.drawLine(QPointF(s * 0.5, s * 0.28),
                             QPointF(s * 0.5, s * 0.66))
            painter.drawLine(QPointF(s * 0.36, s * 0.52),
                             QPointF(s * 0.5, s * 0.66))
            painter.drawLine(QPointF(s * 0.64, s * 0.52),
                             QPointF(s * 0.5, s * 0.66))
            painter.drawLine(QPointF(s * 0.32, s * 0.76),
                             QPointF(s * 0.68, s * 0.76))
        painter.end()


def app_icon(size=64):
    """Window/taskbar icon drawn in code (no external image asset)."""
    pm = QPixmap(size, size)
    pm.fill(Qt.transparent)
    painter = QPainter(pm)
    painter.setRenderHint(QPainter.Antialiasing, True)
    rect = QRectF(1.5, 1.5, size - 3.0, size - 3.0)
    painter.setPen(Qt.NoPen)
    painter.setBrush(theme.qcolor(theme.tokens()["accent"]))
    painter.drawRoundedRect(rect, size * 0.22, size * 0.22)
    pen = QPen(QColor("#ffffff"))
    pen.setWidthF(size * 0.085)
    pen.setCapStyle(Qt.RoundCap)
    pen.setJoinStyle(Qt.RoundJoin)
    painter.setPen(pen)
    painter.setBrush(Qt.NoBrush)
    w = h = float(size)
    path = QPainterPath()
    path.moveTo(w * 0.28, h * 0.72)
    path.lineTo(w * 0.28, h * 0.30)
    path.lineTo(w * 0.50, h * 0.56)
    path.lineTo(w * 0.72, h * 0.30)
    path.lineTo(w * 0.72, h * 0.72)
    painter.drawPath(path)
    painter.end()
    return QIcon(pm)


class LogoMark(QWidget):
    """28px rounded accent square with a white M glyph."""

    def __init__(self, size=28, parent=None):
        super().__init__(parent)
        self.setFixedSize(size, size)
        self.setAttribute(Qt.WA_TransparentForMouseEvents, True)

    def paintEvent(self, event):
        tk = theme.tokens()
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing, True)
        rect = QRectF(0.5, 0.5, self.width() - 1, self.height() - 1)
        painter.setPen(Qt.NoPen)
        painter.setBrush(theme.qcolor(tk["accent"]))
        painter.drawRoundedRect(rect, 8, 8)
        pen = QPen(QColor("#ffffff"))
        pen.setWidthF(2.4)
        pen.setCapStyle(Qt.RoundCap)
        pen.setJoinStyle(Qt.RoundJoin)
        painter.setPen(pen)
        painter.setBrush(Qt.NoBrush)
        w, h = float(self.width()), float(self.height())
        path = QPainterPath()
        path.moveTo(w * 0.28, h * 0.72)
        path.lineTo(w * 0.28, h * 0.30)
        path.lineTo(w * 0.50, h * 0.56)
        path.lineTo(w * 0.72, h * 0.30)
        path.lineTo(w * 0.72, h * 0.72)
        painter.drawPath(path)
        painter.end()


class ThemeButton(QPushButton):
    """32px circular theme toggle with a half-filled accent circle."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("themeButton")
        self.setFixedSize(32, 32)
        self.setCursor(Qt.PointingHandCursor)

    def paintEvent(self, event):
        super().paintEvent(event)
        tk = theme.tokens()
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing, True)
        rect = QRectF(8.5, 8.5, 15.0, 15.0)
        path = QPainterPath()
        path.addEllipse(rect)
        painter.save()
        painter.setClipPath(path)
        painter.setPen(Qt.NoPen)
        painter.setBrush(theme.qcolor(tk["accent"]))
        painter.drawRect(QRectF(8.5, 8.5, 7.5, 15.0))
        painter.restore()
        painter.setBrush(Qt.NoBrush)
        painter.setPen(QPen(theme.qcolor(tk["text"]), 1.4))
        painter.drawEllipse(rect)
        painter.end()

    def refresh_theme(self):
        self.update()


class Card(QFrame):
    """Rounded surface; an optional very subtle drop shadow."""

    def __init__(self, parent=None, shadow=True):
        super().__init__(parent)
        self.setObjectName("card")
        self._shadow = bool(shadow)
        self._effect = None
        self.refresh_theme()

    def refresh_theme(self):
        if not self._shadow:
            return
        if self._effect is None:
            self._effect = QGraphicsDropShadowEffect(self)
            self.setGraphicsEffect(self._effect)
        self._effect.setBlurRadius(24)
        self._effect.setOffset(0, 5)
        self._effect.setColor(QColor(0, 0, 0, theme.shadow_alpha()))


class StatusPill(QLabel):
    def __init__(self, text="等待", parent=None):
        super().__init__(parent)
        self.setObjectName("statusPill")
        self.setAlignment(Qt.AlignCenter)
        self.setFixedHeight(20)
        self.setSizePolicy(QSizePolicy.Fixed, QSizePolicy.Fixed)
        self.set_status(text)

    def set_status(self, text, tone=None):
        tone = tone or _STATUS_TONE.get(str(text), "wait")
        if self.text() == str(text) and self.property("tone") == tone:
            return
        self.setText(str(text))
        self.setProperty("tone", tone)
        theme.repolish(self)


class StatCard(Card):
    def __init__(self, caption, parent=None):
        super().__init__(parent)
        self.setMinimumHeight(76)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 12, 16, 12)
        layout.setSpacing(2)
        self.value = QLabel("0")
        self.value.setObjectName("statValue")
        self.caption = QLabel(str(caption))
        self.caption.setObjectName("statLabel")
        layout.addWidget(self.value)
        layout.addWidget(self.caption)

    def set_value(self, text, tone="normal"):
        self.value.setText(str(text))
        self.value.setProperty("tone", "success" if tone == "success" else "normal")
        theme.repolish(self.value)


class DropZone(QFrame):
    """Folder/image drop zone; the whole surface is clickable."""

    pathsDropped = pyqtSignal(list)
    chooseRequested = pyqtSignal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("dropZone")
        self.setAcceptDrops(True)
        self.setCursor(Qt.PointingHandCursor)
        self.setMinimumHeight(96)
        self.setProperty("hover", False)

        layout = QHBoxLayout(self)
        layout.setContentsMargins(20, 12, 20, 12)
        layout.setSpacing(16)
        self.icon = DropIcon("download", "accent", 46, self)
        layout.addWidget(self.icon)
        text_col = QVBoxLayout()
        text_col.setContentsMargins(0, 0, 0, 0)
        text_col.setSpacing(3)
        self.title = QLabel("把漫画文件夹拖进来，自动开始压缩")
        self.title.setObjectName("dropTitle")
        self.subtitle = QLabel("支持多文件夹排队 · 原目录不改动 · 输出到同级 *_compressed")
        self.subtitle.setObjectName("dropSubtitle")
        self.title.setAttribute(Qt.WA_TransparentForMouseEvents, True)
        self.subtitle.setAttribute(Qt.WA_TransparentForMouseEvents, True)
        text_col.addWidget(self.title)
        text_col.addWidget(self.subtitle)
        layout.addLayout(text_col, 1)
        self.choose_btn = QPushButton("选择文件夹")
        self.choose_btn.setObjectName("primary")
        self.choose_btn.setCursor(Qt.PointingHandCursor)
        self.choose_btn.setToolTip("选择漫画文件夹并自动开始（Ctrl+O）")
        self.choose_btn.clicked.connect(self.chooseRequested.emit)
        layout.addWidget(self.choose_btn)

    def _set_hover(self, flag):
        self.setProperty("hover", bool(flag))
        theme.repolish(self)

    def dragEnterEvent(self, event):
        mime = event.mimeData()
        if mime.hasUrls() and any(u.isLocalFile() for u in mime.urls()):
            self._set_hover(True)
            event.acceptProposedAction()
        else:
            event.ignore()

    def dragLeaveEvent(self, event):
        self._set_hover(False)
        super().dragLeaveEvent(event)

    def dropEvent(self, event):
        paths = [u.toLocalFile() for u in event.mimeData().urls() if u.isLocalFile()]
        self._set_hover(False)
        if paths:
            event.acceptProposedAction()
            self.pathsDropped.emit(paths)
        else:
            event.ignore()

    def mouseReleaseEvent(self, event):
        if event.button() == Qt.LeftButton and self.rect().contains(event.pos()):
            self.chooseRequested.emit()
        super().mouseReleaseEvent(event)

    def refresh_theme(self):
        self.icon.update()


class SampleDropZone(QFrame):
    """Amber drop zone for ad-sample images."""

    pathsDropped = pyqtSignal(list)
    clicked = pyqtSignal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("sampleDropZone")
        self.setAcceptDrops(True)
        self.setCursor(Qt.PointingHandCursor)
        self.setMinimumHeight(72)
        self.setProperty("hover", False)
        layout = QHBoxLayout(self)
        layout.setContentsMargins(16, 8, 16, 8)
        layout.setSpacing(12)
        self.icon = DropIcon("image", "warn", 38, self)
        layout.addWidget(self.icon)
        text_col = QVBoxLayout()
        text_col.setContentsMargins(0, 0, 0, 0)
        text_col.setSpacing(2)
        self.title = QLabel("把广告样图拖到这里（可多张）")
        self.title.setObjectName("sampleTitle")
        self.subtitle = QLabel("自动计算 dHash + pHash，之后可跨文件夹复用")
        self.subtitle.setObjectName("sampleSubtitle")
        self.title.setAttribute(Qt.WA_TransparentForMouseEvents, True)
        self.subtitle.setAttribute(Qt.WA_TransparentForMouseEvents, True)
        text_col.addWidget(self.title)
        text_col.addWidget(self.subtitle)
        layout.addLayout(text_col, 1)

    def _set_hover(self, flag):
        self.setProperty("hover", bool(flag))
        theme.repolish(self)

    def dragEnterEvent(self, event):
        if _image_paths(event.mimeData()):
            self._set_hover(True)
            event.acceptProposedAction()
        else:
            event.ignore()

    def dragLeaveEvent(self, event):
        self._set_hover(False)
        super().dragLeaveEvent(event)

    def dropEvent(self, event):
        paths = _image_paths(event.mimeData())
        self._set_hover(False)
        if paths:
            event.acceptProposedAction()
            self.pathsDropped.emit(paths)
        else:
            event.ignore()

    def mouseReleaseEvent(self, event):
        if event.button() == Qt.LeftButton:
            self.clicked.emit()
        super().mouseReleaseEvent(event)

    def refresh_theme(self):
        self.icon.update()


class NavTab(QPushButton):
    def __init__(self, key, label, parent=None):
        super().__init__(parent)
        self.key = str(key)
        self.setObjectName("navTab")
        self.setCursor(Qt.PointingHandCursor)
        self.setProperty("active", False)
        self.setMinimumWidth(82)
        layout = QHBoxLayout(self)
        layout.setContentsMargins(13, 0, 13, 0)
        layout.setSpacing(6)
        self.label = QLabel(str(label))
        self.label.setAlignment(Qt.AlignLeft | Qt.AlignVCenter)
        self.label.setAttribute(Qt.WA_TransparentForMouseEvents, True)
        self.badge = QLabel("")
        self.badge.setObjectName("navBadge")
        self.badge.setAlignment(Qt.AlignCenter)
        self.badge.setSizePolicy(QSizePolicy.Fixed, QSizePolicy.Fixed)
        self.badge.setAttribute(Qt.WA_TransparentForMouseEvents, True)
        self.badge.hide()
        layout.addWidget(self.label, 0, Qt.AlignVCenter)
        layout.addWidget(self.badge, 0, Qt.AlignVCenter)

    def set_active(self, flag):
        self.setProperty("active", bool(flag))
        theme.repolish_tree(self)

    def set_badge(self, count):
        try:
            count = int(count)
        except Exception:
            count = 0
        self.badge.setText(str(count))
        self.badge.setVisible(count > 0)

    def badge_count(self):
        try:
            return int(self.badge.text() or 0)
        except Exception:
            return 0


class NavTabs(QWidget):
    currentChanged = pyqtSignal(str)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setFixedHeight(46)
        self._tabs = []
        self._current = None
        self._layout = QHBoxLayout(self)
        self._layout.setContentsMargins(0, 0, 0, 0)
        self._layout.setSpacing(2)
        self._layout.addStretch(1)

    def set_tabs(self, items):
        for tab in self._tabs:
            self._layout.removeWidget(tab)
            tab.setParent(None)
            tab.deleteLater()
        self._tabs = []
        for index, (key, label) in enumerate(items or []):
            tab = NavTab(key, label, self)
            tab.clicked.connect(lambda _=False, k=str(key): self._select(k))
            self._layout.insertWidget(index, tab)
            self._tabs.append(tab)
        keys = [t.key for t in self._tabs]
        if self._current not in keys:
            self._current = keys[0] if keys else None
        for tab in self._tabs:
            tab.set_active(tab.key == self._current)

    def _select(self, key):
        if key == self._current:
            return
        self.set_current(key)
        self.currentChanged.emit(key)

    def set_current(self, key):
        key = str(key)
        if key not in [t.key for t in self._tabs]:
            return
        self._current = key
        for tab in self._tabs:
            tab.set_active(tab.key == key)

    def current(self):
        return self._current

    def set_badge(self, key, count):
        for tab in self._tabs:
            if tab.key == str(key):
                tab.set_badge(count)
                return

    def tabs(self):
        return list(self._tabs)


class SegmentedControl(QFrame):
    currentChanged = pyqtSignal(str)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("segBox")
        self._buttons = {}
        self._order = []
        self._current = None
        self._layout = QHBoxLayout(self)
        self._layout.setContentsMargins(2, 2, 2, 2)
        self._layout.setSpacing(0)

    def set_items(self, items):
        _clear_layout(self._layout)
        self._buttons = {}
        self._order = []
        for key, label in (items or []):
            self._add(str(key), str(label))
        keys = [k for k in self._order]
        if self._current not in keys:
            self._current = keys[0] if keys else None
        self._apply_active()

    def _add(self, key, label):
        button = QPushButton(label)
        button.setObjectName("segItem")
        button.setCursor(Qt.PointingHandCursor)
        button.setProperty("active", False)
        button.clicked.connect(lambda _=False, k=key: self._select(k))
        self._layout.addWidget(button)
        self._buttons[key] = button
        self._order.append(key)

    def _select(self, key):
        if key == self._current:
            return
        self._current = key
        self._apply_active()
        self.currentChanged.emit(key)

    def _apply_active(self):
        for key, button in self._buttons.items():
            button.setProperty("active", key == self._current)
            theme.repolish(button)

    def set_current(self, key):
        key = str(key)
        if key not in self._buttons:
            return
        self._current = key
        self._apply_active()

    def current(self):
        return self._current

    def set_label(self, key, text):
        button = self._buttons.get(str(key))
        if button is not None:
            button.setText(str(text))


class JobTable(QTableWidget):
    """Task table with two-line folder cells, pills and progress bars."""

    openOutputRequested = pyqtSignal(str)
    actionRequested = pyqtSignal(str, str)
    selectionUpdated = pyqtSignal()

    COL_STATUS, COL_FOLDER, COL_PROGRESS, COL_SIZE, COL_OUTPUT, COL_ELAPSED = range(6)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("jobTable")
        self._rows = {}
        self._iids = []
        self._jobs = {}
        self._pill = {}
        self._progress = {}
        self._percent = {}
        self._output = {}
        self.setColumnCount(6)
        self.setHorizontalHeaderLabels(["状态", "文件夹", "进度", "大小", "输出", "用时"])
        for col, align in ((0, Qt.AlignLeft), (1, Qt.AlignLeft),
                           (2, Qt.AlignLeft), (3, Qt.AlignLeft),
                           (4, Qt.AlignLeft), (5, Qt.AlignLeft)):
            item = self.horizontalHeaderItem(col)
            if item is not None:
                item.setTextAlignment(int(align | Qt.AlignVCenter))
        self.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.setSelectionMode(QAbstractItemView.ExtendedSelection)
        self.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.setShowGrid(False)
        self.setAlternatingRowColors(True)
        self.setWordWrap(False)
        self.setFocusPolicy(Qt.StrongFocus)
        self.verticalHeader().setVisible(False)
        self.verticalHeader().setDefaultSectionSize(48)
        header = self.horizontalHeader()
        header.setHighlightSections(False)
        header.setStretchLastSection(False)
        header.setSectionResizeMode(self.COL_STATUS, QHeaderView.Fixed)
        header.setSectionResizeMode(self.COL_FOLDER, QHeaderView.Stretch)
        for col, width in ((self.COL_STATUS, 92), (self.COL_PROGRESS, 170),
                           (self.COL_SIZE, 90), (self.COL_OUTPUT, 220),
                           (self.COL_ELAPSED, 80)):
            header.setSectionResizeMode(col, QHeaderView.Fixed)
            self.setColumnWidth(col, width)
        self.horizontalHeader().setFixedHeight(36)

        self._empty = QLabel(
            "还没有任务 · 把漫画文件夹拖到上方，或点「添加文件夹」", self.viewport())
        self._empty.setObjectName("emptyOverlay")
        self._empty.setAlignment(Qt.AlignCenter)
        self._empty.setWordWrap(True)
        self._empty.setAttribute(Qt.WA_TransparentForMouseEvents, True)
        self._empty.hide()

        self.cellDoubleClicked.connect(self._on_double_click)
        self.setContextMenuPolicy(Qt.CustomContextMenu)
        self.customContextMenuRequested.connect(self._show_menu)
        model = self.selectionModel()
        if model is not None:
            model.selectionChanged.connect(
                lambda *_args: self.selectionUpdated.emit())
        self._sync_empty()

    # ---------------------------------------------------------- row helpers
    def _item(self, iid, text="", align=Qt.AlignLeft):
        item = QTableWidgetItem(text)
        item.setData(Qt.UserRole, iid)
        item.setFlags(Qt.ItemIsEnabled | Qt.ItemIsSelectable)
        item.setTextAlignment(int(align | Qt.AlignVCenter))
        return item

    def _create_row(self, row, job):
        iid = job["iid"]
        for col in range(6):
            self.setItem(row, col, self._item(iid))
        for col in (self.COL_SIZE, self.COL_ELAPSED):
            item = self.item(row, col)
            if item is not None:
                item.setTextAlignment(int(Qt.AlignLeft | Qt.AlignVCenter))

        status_host = QWidget()
        status_layout = QHBoxLayout(status_host)
        status_layout.setContentsMargins(8, 0, 4, 0)
        status_layout.setSpacing(0)
        pill = StatusPill(job.get("status", "等待"))
        status_layout.addWidget(pill, 0, Qt.AlignVCenter)
        status_layout.addStretch(1)
        _passthrough(status_host)
        self.setCellWidget(row, self.COL_STATUS, status_host)
        self._pill[iid] = pill

        folder_host = QWidget()
        folder_layout = QVBoxLayout(folder_host)
        folder_layout.setContentsMargins(8, 3, 8, 3)
        folder_layout.setSpacing(0)
        name = ElidedLabel(os.path.basename(job.get("src", "")), Qt.ElideMiddle)
        name.setObjectName("jobName")
        path = ElidedLabel(job.get("src", ""), Qt.ElideMiddle)
        path.setObjectName("jobPath")
        folder_layout.addWidget(name)
        folder_layout.addWidget(path)
        _passthrough(folder_host)
        self.setCellWidget(row, self.COL_FOLDER, folder_host)

        progress_host = QWidget()
        progress_layout = QHBoxLayout(progress_host)
        progress_layout.setContentsMargins(8, 0, 8, 0)
        progress_layout.setSpacing(8)
        bar = QProgressBar()
        bar.setObjectName("jobProg")
        bar.setRange(0, 100)
        bar.setTextVisible(False)
        bar.setFixedHeight(6)
        bar.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        pct = QLabel("—")
        pct.setObjectName("jobPct")
        pct.setFixedWidth(36)
        pct.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
        progress_layout.addWidget(bar, 1)
        progress_layout.addWidget(pct, 0)
        _passthrough(progress_host)
        self.setCellWidget(row, self.COL_PROGRESS, progress_host)
        self._progress[iid] = bar
        self._percent[iid] = pct

        output_host = QWidget()
        output_layout = QHBoxLayout(output_host)
        output_layout.setContentsMargins(8, 0, 8, 0)
        output_layout.setSpacing(0)
        output = ElidedLabel(job.get("out", ""), Qt.ElideMiddle)
        output.setObjectName("jobOut")
        output_layout.addWidget(output)
        _passthrough(output_host)
        self.setCellWidget(row, self.COL_OUTPUT, output_host)
        self._output[iid] = output

        self._update_row(row, job)

    def _update_row(self, row, job):
        iid = job["iid"]
        status = str(job.get("status", "等待"))
        pill = self._pill.get(iid)
        if pill is not None:
            pill.set_status(status)
        try:
            progress = int(round(float(job.get("progress") or 0)))
        except Exception:
            progress = 0
        if status == "完成":
            progress = 100
        progress = max(0, min(100, progress))
        bar = self._progress.get(iid)
        if bar is not None:
            bar.setValue(progress)
        pct = self._percent.get(iid)
        if pct is not None:
            pct.setText("—" if status == "等待" else "%d%%" % progress)
        size_item = self.item(row, self.COL_SIZE)
        if size_item is not None:
            size_item.setText(str(job.get("size") or "—"))
        elapsed_item = self.item(row, self.COL_ELAPSED)
        if elapsed_item is not None:
            elapsed_item.setText(str(job.get("elapsed_text") or "—"))
        output = self._output.get(iid)
        if output is not None:
            output.set_full_text(job.get("out", ""))
        status_item = self.item(row, self.COL_STATUS)
        if status_item is not None:
            status_item.setToolTip(status)
        folder_item = self.item(row, self.COL_FOLDER)
        if folder_item is not None:
            folder_item.setToolTip(str(job.get("src", "")))
        output_item = self.item(row, self.COL_OUTPUT)
        if output_item is not None:
            output_item.setToolTip(str(job.get("out", "")))

    # ---------------------------------------------------------- public API
    def upsert_job(self, job):
        iid = str(job.get("iid") or "")
        if not iid:
            return
        self._jobs[iid] = dict(job)
        row = self._rows.get(iid)
        if row is None:
            row = self.rowCount()
            self.insertRow(row)
            self._rows[iid] = row
            self._iids.append(iid)
            self._create_row(row, job)
        else:
            self._update_row(row, job)
        self._sync_empty()

    def remove_job(self, iid):
        iid = str(iid or "")
        if iid not in self._rows:
            return
        index = self._iids.index(iid)
        self.removeRow(index)
        self._iids.pop(index)
        self._rows = {key: pos for pos, key in enumerate(self._iids)}
        self._jobs.pop(iid, None)
        self._pill.pop(iid, None)
        self._progress.pop(iid, None)
        self._percent.pop(iid, None)
        self._output.pop(iid, None)
        self._sync_empty()

    def clear_jobs(self):
        self.setRowCount(0)
        self._rows.clear()
        self._iids = []
        self._jobs.clear()
        self._pill.clear()
        self._progress.clear()
        self._percent.clear()
        self._output.clear()
        self._sync_empty()

    def update_elapsed(self, iid, text):
        job = self._jobs.get(str(iid))
        if job is not None:
            job["elapsed_text"] = str(text)
        row = self._rows.get(str(iid))
        if row is not None:
            item = self.item(row, self.COL_ELAPSED)
            if item is not None:
                item.setText(str(text))

    def selected_iids(self):
        try:
            rows = sorted({index.row() for index in
                           self.selectionModel().selectedRows()})
        except Exception:
            return []
        result = []
        for row in rows:
            iid = self.iid_at_row(row)
            if iid:
                result.append(iid)
        return result

    def iid_at_row(self, row):
        item = self.item(int(row), 0)
        if item is None:
            return None
        iid = item.data(Qt.UserRole)
        return str(iid) if iid else None

    def job_at_row(self, row):
        iid = self.iid_at_row(row)
        return dict(self._jobs.get(iid, {})) if iid else {}

    # ---------------------------------------------------------- events
    def resizeEvent(self, event):
        super().resizeEvent(event)
        self._position_empty()

    def _sync_empty(self):
        self._empty.setVisible(self.rowCount() == 0)
        self._position_empty()

    def _position_empty(self):
        self._empty.setGeometry(self.viewport().rect())
        if self._empty.isVisible():
            self._empty.raise_()

    def _on_double_click(self, row, _column):
        iid = self.iid_at_row(row)
        if iid:
            self.openOutputRequested.emit(iid)

    def _show_menu(self, pos):
        index = self.indexAt(pos)
        if not index.isValid():
            return
        row = index.row()
        iid = self.iid_at_row(row)
        if not iid:
            return
        if row not in {i.row() for i in self.selectionModel().selectedRows()}:
            self.selectRow(row)
        job = self._jobs.get(iid, {})
        status = job.get("status")
        menu = QMenu(self)
        act_open = menu.addAction("打开输出目录")
        act_reveal = menu.addAction("在资源管理器中显示")
        act_retry = menu.addAction("重试")
        act_remove = menu.addAction("移除")
        menu.addSeparator()
        act_copy = menu.addAction("复制路径")
        act_retry.setEnabled(status in ("失败", "已停止"))
        act_remove.setEnabled(status != "压缩中")
        chosen = menu.exec_(self.viewport().mapToGlobal(pos))
        if chosen is None:
            return
        mapping = {act_open: "open", act_reveal: "reveal", act_retry: "retry",
                   act_remove: "remove", act_copy: "copy"}
        action = mapping.get(chosen)
        if action:
            self.actionRequested.emit(iid, action)


class LogView(Card):
    """In-memory log with level filter, search, copy, clear and auto-scroll."""

    statusMessage = pyqtSignal(str)
    MAX_ENTRIES = 3000

    def __init__(self, parent=None):
        super().__init__(parent, shadow=False)
        self._entries = []
        self._filter = "all"
        self._running = False
        self._auto_scroll = True

        root = QVBoxLayout(self)
        root.setContentsMargins(14, 10, 14, 12)
        root.setSpacing(8)

        header = QHBoxLayout()
        header.setContentsMargins(0, 0, 0, 0)
        header.setSpacing(8)
        self._dot = QLabel("●")
        self._dot.setObjectName("liveDot")
        self._dot.setToolTip("运行状态")
        header.addWidget(self._dot)
        title = QLabel("运行日志")
        title.setObjectName("cardTitle")
        header.addWidget(title)
        header.addStretch(1)

        self.seg = SegmentedControl(self)
        self.seg.set_items([("all", "全部"), ("info", "信息"),
                            ("warning", "警告"), ("error", "错误")])
        self.seg.set_current("all")
        self.seg.currentChanged.connect(self._on_filter)
        header.addWidget(self.seg)

        self.search = QLineEdit(self)
        self.search.setPlaceholderText("搜索日志…")
        self.search.setClearButtonEnabled(True)
        self.search.setFixedWidth(156)
        self.search.setToolTip("搜索日志（Ctrl+L）")
        self.search.setAcceptDrops(False)
        self.search.textChanged.connect(self._on_search)
        header.addWidget(self.search)

        self.auto = QCheckBox("自动滚动", self)
        self.auto.setChecked(True)
        self.auto.toggled.connect(self.set_auto_scroll)
        header.addWidget(self.auto)

        copy_btn = QPushButton("复制", self)
        copy_btn.setObjectName("ghostSm")
        copy_btn.setCursor(Qt.PointingHandCursor)
        copy_btn.setToolTip("复制当前可见日志（Ctrl+Shift+C）")
        copy_btn.clicked.connect(self.copy_visible)
        header.addWidget(copy_btn)

        clear_btn = QPushButton("清空", self)
        clear_btn.setObjectName("ghostSm")
        clear_btn.setCursor(Qt.PointingHandCursor)
        clear_btn.setToolTip("清空运行日志")
        clear_btn.clicked.connect(self.clear_log)
        header.addWidget(clear_btn)
        root.addLayout(header)

        self.text = QTextEdit(self)
        self.text.setObjectName("logText")
        self.text.setReadOnly(True)
        self.text.setAcceptRichText(True)
        self.text.setLineWrapMode(QTextEdit.WidgetWidth)
        # QSS padding applies to the frame, not the document viewport; keep the
        # first log line from touching the rounded top edge.
        self.text.document().setDocumentMargin(8)
        self.text.setAcceptDrops(False)
        self.text.viewport().setAcceptDrops(False)
        root.addWidget(self.text, 1)

        self._search_timer = QTimer(self)
        self._search_timer.setSingleShot(True)
        self._search_timer.setInterval(160)
        self._search_timer.timeout.connect(self._render_all)

        self._apply_dot()

    # ---------------------------------------------------------- logging
    def append(self, text, level="info"):
        entry = {"ts": time.strftime("%H:%M:%S"),
                 "level": str(level or "info"), "text": str(text)}
        self._entries.append(entry)
        if len(self._entries) > self.MAX_ENTRIES:
            del self._entries[:len(self._entries) - self.MAX_ENTRIES]
            self._render_all()
            return
        if self._visible(entry):
            self._append_html(entry)
            if self._auto_scroll:
                self._scroll_bottom()

    def _visible(self, entry):
        level = entry["level"]
        if self._filter == "info":
            if level not in ("info", "success"):
                return False
        elif self._filter in ("warning", "error") and level != self._filter:
            return False
        query = self.search.text().strip().lower()
        if query and query not in entry["text"].lower() and query not in entry["ts"]:
            return False
        return True

    def _color(self, level):
        tk = theme.tokens()
        return {
            "success": tk["log_success"],
            "warning": tk["log_warn"],
            "error": tk["log_error"],
        }.get(level, tk["log_fg"])

    def _append_html(self, entry):
        tk = theme.tokens()
        body = html.escape(entry["text"]).replace("\n", "<br>")
        markup = (
            '<span style="color:%s">[%s]</span> '
            '<span style="color:%s">%s</span>'
            % (tk["log_ts"], entry["ts"], self._color(entry["level"]), body)
        )
        cursor = self.text.textCursor()
        cursor.movePosition(QTextCursor.End)
        if self.text.document().characterCount() > 1:
            cursor.insertBlock()
        cursor.insertHtml(markup)
        self.text.setTextCursor(cursor)

    def _render_all(self):
        self.text.clear()
        self.text.setUpdatesEnabled(False)
        try:
            for entry in self._entries:
                if self._visible(entry):
                    self._append_html(entry)
        finally:
            self.text.setUpdatesEnabled(True)
        if self._auto_scroll:
            self._scroll_bottom()

    def _scroll_bottom(self):
        bar = self.text.verticalScrollBar()
        bar.setValue(bar.maximum())

    # ---------------------------------------------------------- controls
    def _on_filter(self, key):
        self._filter = key
        self._render_all()

    def _on_search(self, _text):
        self._search_timer.start()

    def set_auto_scroll(self, flag):
        self._auto_scroll = bool(flag)
        if self.auto.isChecked() != self._auto_scroll:
            self.auto.blockSignals(True)
            self.auto.setChecked(self._auto_scroll)
            self.auto.blockSignals(False)
        if self._auto_scroll:
            self._scroll_bottom()

    def auto_scroll(self):
        return self._auto_scroll

    def copy_visible(self):
        lines = ["[%s] %s" % (e["ts"], e["text"])
                 for e in self._entries if self._visible(e)]
        QApplication.clipboard().setText("\n".join(lines))
        self.statusMessage.emit("已复制日志")

    def clear_log(self):
        self._entries = []
        self.text.clear()
        self.statusMessage.emit("已清空日志")

    def set_running(self, running):
        self._running = bool(running)
        self._apply_dot()

    def _apply_dot(self):
        dot = getattr(self, "_dot", None)
        if dot is None:
            return
        tk = theme.tokens()
        color = tk["success"] if getattr(self, "_running", False) else tk["muted"]
        dot.setStyleSheet("color: %s;" % color)

    def focus_search(self):
        self.search.setFocus(Qt.ShortcutFocusReason)
        self.search.selectAll()

    def visible_text(self):
        return self.text.toPlainText()

    def refresh_theme(self):
        super().refresh_theme()
        self._apply_dot()
        if getattr(self, "text", None) is not None:
            self._render_all()


class _Toast(QLabel):
    def __init__(self, parent, text, msec=2400):
        super().__init__(parent)
        self.setObjectName("toastBubble")
        self.setText(str(text))
        self.setAlignment(Qt.AlignCenter)
        self.setAttribute(Qt.WA_TransparentForMouseEvents, True)
        self._closed = False
        self._fade = None
        self.adjustSize()
        if self.width() > 460:
            self.setWordWrap(True)
            self.setFixedWidth(440)
            self.adjustSize()
        self._effect = QGraphicsOpacityEffect(self)
        self._effect.setOpacity(0.0)
        self.setGraphicsEffect(self._effect)
        self._place()
        self.show()
        self.raise_()
        self._enter = QPropertyAnimation(self._effect, b"opacity", self)
        self._enter.setDuration(130)
        self._enter.setStartValue(0.0)
        self._enter.setEndValue(1.0)
        self._enter.setEasingCurve(QEasingCurve.OutCubic)
        self._enter.start()
        self._timer = QTimer(self)
        self._timer.setSingleShot(True)
        self._timer.setInterval(max(500, int(msec)))
        self._timer.timeout.connect(self.fade_out)
        self._timer.start()

    def _place(self):
        window = self.parentWidget()
        if window is None:
            return
        margin = 22
        bottom = 56
        x = max(8, window.width() - self.width() - margin)
        y = max(8, window.height() - self.height() - bottom)
        self.move(x, y)

    def fade_out(self):
        if self._closed:
            return
        self._fade = QPropertyAnimation(self._effect, b"opacity", self)
        self._fade.setDuration(180)
        self._fade.setStartValue(1.0)
        self._fade.setEndValue(0.0)
        self._fade.setEasingCurve(QEasingCurve.InCubic)
        self._fade.finished.connect(self.close_toast)
        self._fade.start()

    def close_toast(self):
        if self._closed:
            return
        self._closed = True
        try:
            self._timer.stop()
        except Exception:
            pass
        parent = self.parentWidget()
        if parent is not None:
            active = getattr(parent, "_active_toasts", None)
            if active is not None and self in active:
                active.remove(self)
        self.hide()
        self.deleteLater()


def show_toast(anchor, text, msec=2400):
    """Show a bottom-right fading toast on the anchor's top-level window."""
    try:
        window = anchor.window() if isinstance(anchor, QWidget) else None
        if window is None:
            return None
        active = getattr(window, "_active_toasts", None)
        if active is None:
            active = []
            window._active_toasts = active
        for old in list(active):
            try:
                old.close_toast()
            except Exception:
                pass
        toast = _Toast(window, text, msec)
        active.append(toast)
        return toast
    except Exception:
        return None


class StatusBar(QFrame):
    """Bottom bar: status dot + text, overall progress, right-side detail."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("statusBar")
        self.setFixedHeight(36)
        self._tone = "muted"
        layout = QHBoxLayout(self)
        layout.setContentsMargins(16, 0, 16, 0)
        layout.setSpacing(8)
        self.dot = QLabel("●")
        self.dot.setObjectName("statusDot")
        self.dot.setFixedWidth(14)
        self.dot.setAlignment(Qt.AlignCenter)
        layout.addWidget(self.dot)
        self.text = QLabel("就绪 · 拖入文件夹自动开始")
        self.text.setObjectName("statusText")
        layout.addWidget(self.text)
        layout.addStretch(1)
        self.progress = QProgressBar()
        self.progress.setObjectName("thinProg")
        self.progress.setRange(0, 100)
        self.progress.setTextVisible(False)
        self.progress.setFixedWidth(180)
        layout.addWidget(self.progress)
        self.right = QLabel("")
        self.right.setObjectName("statusRight")
        self.right.setMinimumWidth(150)
        self.right.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
        layout.addWidget(self.right)
        self._apply_dot()

    def set_status(self, text, tone="muted"):
        self.text.setText(str(text))
        self._tone = str(tone or "muted")
        self._apply_dot()

    def set_progress(self, value):
        try:
            value = int(round(float(value)))
        except Exception:
            value = 0
        self.progress.setValue(max(0, min(100, value)))

    def set_right(self, text):
        self.right.setText(str(text or ""))

    def _apply_dot(self):
        tk = theme.tokens()
        color = {
            "running": tk["accent"], "success": tk["success"],
            "warn": tk["warn"], "warning": tk["warn"],
            "danger": tk["danger"], "error": tk["danger"],
        }.get(self._tone, tk["muted"])
        self.dot.setStyleSheet("color: %s;" % color)

    def refresh_theme(self):
        self._apply_dot()
