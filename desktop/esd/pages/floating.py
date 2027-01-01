"""贴在鼠标旁边的结果卡：不抢焦点、不说话、几秒后自己走。"""

from __future__ import annotations

from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QColor
from PySide6.QtWidgets import (
    QApplication,
    QFrame,
    QGraphicsDropShadowEffect,
    QGraphicsOpacityEffect,
    QHBoxLayout,
    QVBoxLayout,
    QWidget,
)

from .. import engine, theme
from ..result_card import plain_text
from ..widgets import inline_html, label, tag
from .common import 透明


def _shorten(text: str, limit: int) -> str:
    """悬浮卡空间小，只留最靠前的一句：到第一个句号/分号就收，太长再硬截。"""
    text = text.strip()
    if limit <= 0 or not text:
        return ""
    for mark in ("。", "；", "; "):
        cut = text.find(mark)
        # cut 是标点下标；cut + 1 才是含标点的长度，必须不超过 limit
        if 0 < cut < limit:
            return text[: cut + 1]
    if len(text) <= limit:
        return text
    return text[:limit].rstrip("，,、 ") + "…"


def _place_near_cursor(
    pos: tuple[int, int],
    size: tuple[int, int],
    area: tuple[int, int, int, int],
    *,
    margin: int = 8,
) -> tuple[int, int]:
    """把悬浮卡摆在鼠标附近，并保证完整落在屏幕可用区域内。"""
    px, py = pos
    width, height = size
    left, top, right, bottom = area
    max_x = max(left + margin, right - width - margin)
    x = min(max(left + margin, px + 18), max_x)
    y = py + 20
    if y + height > bottom - margin:
        y = py - height - 20
    min_y = top + margin
    max_y = max(min_y, bottom - height - margin)
    y = min(max(min_y, y), max_y)
    return x, y


class FloatingCard(QWidget):
    """贴在鼠标旁边的结果卡，不抢焦点、不说话、几秒后自己走。"""

    停留毫秒 = 9000
    卡片宽 = 432
    提示卡宽 = 360

    def __init__(
        self,
        analysis: engine.Analysis | None = None,
        *,
        title: str = "",
        detail: str = "",
    ) -> None:
        super().__init__(None, Qt.ToolTip | Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint)
        self.setAttribute(Qt.WA_ShowWithoutActivating, True)
        self.setAttribute(Qt.WA_TranslucentBackground, True)  # 让投影能透出来
        self._analysis = analysis
        self._elapsed = 0
        self._timer: QTimer | None = None

        外框 = QVBoxLayout(self)
        # 四周留出投影的位置：模糊半径 28 + 向下偏移 8
        外框.setContentsMargins(24, 16, 24, 32)
        外框.setSpacing(0)

        卡片 = QFrame()
        卡片.setFixedWidth(self.卡片宽 if analysis is not None else self.提示卡宽)
        卡片.setStyleSheet(
            f"background:{theme.PANEL}; border:1px solid {theme.BORDER}; "
            f"border-radius:16px;"
        )
        阴影 = QGraphicsDropShadowEffect(卡片)
        阴影.setBlurRadius(28)
        阴影.setOffset(0, 8)
        阴影颜色 = QColor(theme.SHADOW)
        阴影颜色.setAlpha(120 if theme.is_dark() else 42)
        阴影.setColor(阴影颜色)
        卡片.setGraphicsEffect(阴影)
        外框.addWidget(卡片)

        布局 = QVBoxLayout(卡片)
        布局.setContentsMargins(20, 16, 20, 16)
        布局.setSpacing(8)

        if analysis is None:
            # 单纯的一句话提示（比如「没有选中文字」），不做完整卡片
            布局.addWidget(label(title, size=13, color="ACCENT", bold=600))
            布局.addWidget(label(detail, size=13, wrap=True))
            self.adjustSize()
            return

        best = analysis.best
        顶行 = QHBoxLayout()
        顶行.setSpacing(8)
        if best is not None:
            顶行.addWidget(tag(best.entry.category))
        else:
            顶行.addWidget(tag("未匹配", mono=False))
        顶行.addStretch(1)
        布局.addLayout(顶行)

        if best is None:
            布局.addWidget(label("没有匹配到词条", size=16, color="TEXT", bold=600))
        else:
            布局.addWidget(
                label(best.entry.title, size=16, color="TEXT", bold=600, wrap=True)
            )
            含义 = label(
                inline_html(_shorten(best.entry.meaning, 56)), wrap=True, rich=True
            )
            含义.setStyleSheet(
                f"{透明} color:{theme.TEXT_SOFT}; font-size:13px; line-height:160%;"
            )
            布局.addWidget(含义)

            if best.entry.fixes:
                修复条 = QFrame()
                修复条.setStyleSheet(
                    f"background:{theme.CODE_BG}; border:none; border-radius:8px;"
                )
                修复布局 = QHBoxLayout(修复条)
                修复布局.setContentsMargins(12, 8, 12, 8)
                修复布局.setSpacing(8)
                修复文本 = label(
                    inline_html(_shorten(best.entry.fixes[0], 34)), wrap=True, rich=True
                )
                修复文本.setStyleSheet(
                    f"{透明} color:{theme.CODE_FG}; font-size:13px;"
                )
                修复布局.addWidget(修复文本, 1)
                布局.addWidget(修复条)

        布局.addSpacing(4)

        # 倒计时：整条细线由亮到暗（只动透明度，不动宽度，避免布局抖动）
        进度槽 = QFrame()
        进度槽.setFixedHeight(2)
        进度槽.setStyleSheet(
            f"background:{theme.LINE}; border:none; border-radius:1px;"
        )
        进度布局 = QHBoxLayout(进度槽)
        进度布局.setContentsMargins(0, 0, 0, 0)
        进度布局.setSpacing(0)
        self._进度条 = QFrame()
        self._进度条.setStyleSheet(
            f"background:{theme.ACCENT}; border:none; border-radius:1px;"
        )
        self._进度效果 = QGraphicsOpacityEffect(self._进度条)
        self._进度条.setGraphicsEffect(self._进度效果)
        进度布局.addWidget(self._进度条, 1)
        布局.addWidget(进度槽)

        self._timer = QTimer(self)
        self._timer.setInterval(100)
        self._timer.timeout.connect(self._tick)
        self.adjustSize()

    # ------------------------------------------------------------------
    def _tick(self) -> None:
        self._elapsed += 100
        比例 = max(0.0, 1 - self._elapsed / self.停留毫秒)
        self._进度效果.setOpacity(比例)
        if self._elapsed >= self.停留毫秒:
            self._stop()
            self.close()

    def _stop(self) -> None:
        if self._timer is not None:
            self._timer.stop()

    def show_near_cursor(self) -> None:
        from PySide6.QtGui import QCursor

        pos = QCursor.pos()
        screen = QApplication.screenAt(pos) or QApplication.primaryScreen()
        area = screen.availableGeometry()
        x, y = _place_near_cursor(
            (pos.x(), pos.y()),
            (self.width(), self.height()),
            (area.left(), area.top(), area.right(), area.bottom()),
        )
        self.move(x, y)
        self.show()
        if self._timer is not None:
            self._elapsed = 0
            self._进度效果.setOpacity(1.0)
            self._timer.start()
        else:
            QTimer.singleShot(self.停留毫秒, self.close)

    def keyPressEvent(self, event) -> None:  # noqa: N802
        if event.key() == Qt.Key_Escape:
            self._stop()
            self.close()

    def mousePressEvent(self, event) -> None:  # noqa: N802
        # 点一下就把结果留在剪贴板里，然后收起
        if self._analysis is not None and self._analysis.best is not None:
            QApplication.clipboard().setText(plain_text(self._analysis.best.entry))
        self._stop()
        self.close()
