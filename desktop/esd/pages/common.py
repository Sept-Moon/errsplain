"""页面共用的小部件、图标与后台线程。

各页面模块只从这里取公共件，不再反向依赖主窗口；主窗口在 `app.py` 装配。
"""

from __future__ import annotations

import ctypes
from functools import lru_cache

from PySide6.QtCore import QObject, QThread, Qt, Signal
from PySide6.QtGui import QColor, QFont, QIcon, QPainter, QPixmap
from PySide6.QtWidgets import QHBoxLayout, QLabel, QVBoxLayout, QWidget

from .. import theme
from ..resources import resource_path
from ..widgets import label
from errsplain import __version__ as errsplain_version

APP_NAME = "报错翻译"
APP_VERSION = errsplain_version

透明 = "background:transparent; border:none;"


def apply_title_bar(widget: QWidget, dark: bool) -> None:
    """让 Windows 自带的标题栏跟随深浅模式（Win10 1809+ 支持）。"""
    try:
        hwnd = int(widget.winId())
        value = ctypes.c_int(1 if dark else 0)
        ctypes.WinDLL("dwmapi").DwmSetWindowAttribute(
            ctypes.c_void_p(hwnd), 20, ctypes.byref(value), ctypes.sizeof(value)
        )
        # 运行中切换时，DWM 改了属性但不会立刻重画非客户区：
        # 不强制刷新的话标题栏会停在上一套配色里（深色标题栏 + 浅色内容）。
        刷新 = ctypes.WinDLL("user32").SetWindowPos
        刷新.argtypes = [
            ctypes.c_void_p,
            ctypes.c_void_p,
            ctypes.c_int,
            ctypes.c_int,
            ctypes.c_int,
            ctypes.c_int,
            ctypes.c_uint,
        ]
        刷新.restype = ctypes.c_bool
        刷新(ctypes.c_void_p(hwnd), None, 0, 0, 0, 0, 0x0037)
    except Exception:
        pass


def app_icon() -> QIcon:
    """优先使用 docs/logo.png；文件缺失或无法加载时，退回代码画的简化图标。"""
    logo = resource_path("docs", "logo.png")
    if logo.is_file():
        icon = QIcon(str(logo))
        if not icon.isNull():
            return icon
    pixmap = QPixmap(64, 64)
    pixmap.fill(Qt.transparent)
    painter = QPainter(pixmap)
    painter.setRenderHint(QPainter.Antialiasing)
    painter.setBrush(QColor(theme.ACCENT))
    painter.setPen(Qt.NoPen)
    painter.drawRoundedRect(2, 2, 60, 60, 14, 14)
    painter.setPen(QColor("#FFFFFF"))
    font = QFont(theme.MONO_FONT, 30, QFont.Bold)
    painter.setFont(font)
    painter.drawText(pixmap.rect(), Qt.AlignCenter, "E!")
    painter.end()
    return QIcon(pixmap)


@lru_cache(maxsize=8)
def _header_logo(size: int) -> QPixmap | None:
    """页头 logo 只读盘、缩放一次；切主题重建四个页面时复用同一张 pixmap。"""
    图 = QPixmap(str(resource_path("docs", "logo.png")))
    if 图.isNull():
        return None
    return 图.scaled(size, size, Qt.KeepAspectRatio, Qt.SmoothTransformation)


def page_header(layout: QVBoxLayout, title: str, subtitle: str = "") -> None:
    """页头：logo 小标 + 大标题 + 一句弱副标题，不额外增加一行高度。"""
    行 = QHBoxLayout()
    行.setSpacing(10)

    标志 = QLabel()
    标志.setFixedSize(30, 30)
    标志.setAlignment(Qt.AlignCenter)
    品牌图 = _header_logo(30)
    if 品牌图 is not None:
        标志.setPixmap(品牌图)
    else:
        标志.setText("e")
        标志.setStyleSheet(
            f"background:{theme.ACCENT}; color:#FFFFFF; border:none; border-radius:8px; "
            f"font-family:{theme.MONO_FONT}; font-size:18px; font-weight:700;"
        )
    行.addWidget(标志)

    文字 = QVBoxLayout()
    文字.setSpacing(1)
    文字.addWidget(label(title, size=22, color="TEXT", bold=700))
    if subtitle:
        文字.addWidget(label(subtitle, size=12, color="TEXT_DIM"))
    行.addLayout(文字)
    行.addStretch(1)
    layout.addLayout(行)


def clear_layout(layout) -> None:
    """把一个布局里的控件清空（重建胶囊行时用）。"""
    while layout.count():
        item = layout.takeAt(0)
        widget = item.widget()
        if widget is not None:
            widget.setParent(None)
            widget.deleteLater()


class Worker(QThread):
    """把可能卡住的动作（OCR）丢到后台，结果回界面线程。"""

    done = Signal(object)
    failed = Signal(str)

    def __init__(self, func, parent: QObject | None = None) -> None:
        super().__init__(parent)
        self._func = func

    def run(self) -> None:
        try:
            self.done.emit(self._func())
        except Exception as exc:  # 这里必须兜住，否则线程崩了界面不知道
            self.failed.emit(str(exc))
