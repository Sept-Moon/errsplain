"""通用界面部件：卡片、按钮、键帽、状态点、线性图标、自适应输入框。

排版语言沿用命令行版（编辑器风）：中性卡片 + 1px 细线、安静的等宽小字、
有含义时才出现的状态点。结果卡与结果列表在 result_card.py。

字号只用六档：12 元信息 / 13 正文 / 14 导航与按钮 / 16 卡片标题 / 22 页面标题 /
28 指标数字。圆角分三档：键帽 6、控件 8、卡片 16。
"""

from __future__ import annotations

import html
import math
import re

from PySide6.QtCore import QRectF, Qt, Signal
from PySide6.QtGui import QColor, QIcon, QPainter, QPen, QPixmap
from PySide6.QtWidgets import (
    QFrame,
    QLabel,
    QPlainTextEdit,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from . import theme

_CODE_RE = re.compile(r"`([^`]+)`")

透明 = "background:transparent; border:none;"


# ------------------------------------------------------------------ 小部件


def inline_html(text: str, 底色: str | None = None) -> str:
    """把 `命令` 渲染成行内代码块，其余文本转义。

    行内代码只保留很淡的底色 + 等宽字体，避免一段话里出现好几个灰色色块，
    真正要复制的命令交给下方终端条。
    """
    parts: list[str] = []
    last = 0
    bg = 底色 or theme.INLINE_BG
    for m in _CODE_RE.finditer(text):
        parts.append(html.escape(text[last : m.start()]).replace("\n", "<br>"))
        code = html.escape(m.group(1))
        parts.append(
            f'<span style="background:{bg}; color:{theme.INLINE_FG};'
            f'font-family:{theme.MONO_FONT}; padding:1px 5px; border-radius:4px;">'
            f"{code}</span>"
        )
        last = m.end()
    parts.append(html.escape(text[last:]).replace("\n", "<br>"))
    return "".join(parts)


def label(
    text: str,
    *,
    size: int = 13,
    color: str = "TEXT_SOFT",
    bold: int = 400,
    wrap: bool = False,
    mono: bool = False,
    rich: bool = False,
) -> QLabel:
    """一个纯文字标签。字号必须显式给：全局样式表不写字号，控件自己说了算。"""
    lab = QLabel(text)
    if wrap:
        lab.setWordWrap(True)
    if rich:
        lab.setTextFormat(Qt.RichText)
    字体 = f"font-family:{theme.MONO_FONT}; " if mono else ""
    lab.setStyleSheet(
        f"{透明} color:{getattr(theme, color)}; font-size:{size}px; "
        f"font-weight:{bold}; {字体}"
    )
    return lab


def tag(text: str, *, mono: bool = True, color: str = "TEXT_DIM") -> QLabel:
    """安静的小字标签：分类、来源、耗时这类元信息，不再是发光胶囊。"""
    return label(text, size=12, color=color, mono=mono)


def dot(color: str, size: int = 6) -> QLabel:
    """状态点：颜色只在有含义的时候出现（绿=可用 / 橙=注意 / 红=出错）。"""
    色 = color if color.startswith("#") else getattr(theme, color)
    点 = QLabel()
    点.setFixedSize(size, size)
    点.setStyleSheet(
        f"background:{色}; border:none; border-radius:{size // 2}px;"
    )
    return 点


def keycap(text: str) -> QLabel:
    """键帽：把 Ctrl + Alt + E 画成三个按键，比一行灰字好认。"""
    lab = QLabel(text)
    lab.setStyleSheet(
        f"background:{theme.BTN_BG}; color:{theme.TEXT_SOFT}; "
        f"border:1px solid {theme.BTN_BORDER}; border-radius:6px; "
        f"padding:2px 8px; font-family:{theme.MONO_FONT}; font-size:12px;"
    )
    return lab


def divider() -> QFrame:
    线 = QFrame()
    线.setFixedHeight(1)
    线.setStyleSheet(f"background:{theme.LINE}; border:none;")
    return 线


def card(
    margins: tuple[int, int, int, int] = (20, 20, 20, 20),
    spacing: int = 12,
    radius: int = 16,
) -> tuple[QFrame, QVBoxLayout]:
    """卡片 + 1px 细线。注意样式表不写选择器，只作用于卡片自身，不会传给子控件。"""
    卡片 = QFrame()
    卡片.setStyleSheet(
        f"background:{theme.PANEL}; border:1px solid {theme.BORDER}; "
        f"border-radius:{radius}px;"
    )
    布局 = QVBoxLayout(卡片)
    布局.setContentsMargins(*margins)
    布局.setSpacing(spacing)
    return 卡片, 布局


def primary_button(text: str) -> QPushButton:
    """主按钮：中性填充（深色米白底深字 / 浅色墨底白字），不抢内容的颜色。"""
    btn = QPushButton(text)
    btn.setFixedHeight(36)
    btn.setCursor(Qt.PointingHandCursor)
    btn.setStyleSheet(
        f"QPushButton {{ background:{theme.BTN_PRIMARY_BG}; color:{theme.BTN_PRIMARY_FG}; "
        f"border:none; border-radius:8px; padding:0 20px; font-size:14px; "
        f"font-weight:600; }}"
        f"QPushButton:hover {{ background:{theme.BTN_PRIMARY_HOVER}; }}"
        f"QPushButton:pressed {{ background:{theme.BTN_PRIMARY_PRESSED}; }}"
        f"QPushButton:disabled {{ background:{theme.BTN_BG}; color:{theme.TEXT_DIM}; "
        f"border:1px solid {theme.BTN_BORDER}; }}"
    )
    return btn


def ghost_button(text: str) -> QPushButton:
    btn = QPushButton(text)
    btn.setFixedHeight(36)
    btn.setCursor(Qt.PointingHandCursor)
    btn.setStyleSheet(
        f"QPushButton {{ background:{theme.BTN_BG}; color:{theme.TEXT}; "
        f"border:1px solid {theme.BTN_BORDER}; border-radius:8px; "
        f"padding:0 16px; font-size:13px; }}"
        f"QPushButton:hover {{ background:{theme.BTN_HOVER}; }}"
        f"QPushButton:pressed {{ background:{theme.BTN_PRESSED}; }}"
        f"QPushButton:disabled {{ color:{theme.TEXT_DIM}; }}"
    )
    return btn


def link_button(text: str) -> QPushButton:
    """低权重文字按钮：用于「清空」这类低频、带破坏性的操作，不和主操作抢注意力。"""
    btn = QPushButton(text)
    btn.setFixedHeight(24)
    btn.setCursor(Qt.PointingHandCursor)
    btn.setStyleSheet(
        f"QPushButton {{ background:transparent; color:{theme.TEXT_DIM}; "
        f"border:none; padding:0 4px; font-size:12px; }}"
        f"QPushButton:hover {{ color:{theme.TEXT}; }}"
    )
    return btn


class AutoTextEdit(QPlainTextEdit):
    """随内容行数自适应高度的多行输入框：一行时不空一大块，贴长日志时再长高。"""

    def __init__(self, min_height: int = 88, max_height: int = 168) -> None:
        super().__init__()
        self._min_height = max(20, min_height)
        self._max_height = max(self._min_height, max_height)
        self.setFixedHeight(self._min_height)
        self.textChanged.connect(self._fit_height)

    def _fit_height(self) -> None:
        # QPlainTextDocumentLayout 的 documentSize() 单位是「行」不是像素，
        # 要逐块累加 blockBoundingRect 才是真实像素高度。
        文档 = self.document()
        布局 = 文档.documentLayout()
        # 超过上限对应的高度后不用再往下累加：贴几百行日志时省掉一轮全量遍历
        预算 = self._max_height - 30 - 2 * 文档.documentMargin()
        总高 = 0.0
        块 = 文档.begin()
        while 块.isValid():
            总高 += 布局.blockBoundingRect(块).height()
            if 总高 >= 预算:
                if self.height() != self._max_height:
                    self.setFixedHeight(self._max_height)
                return
            块 = 块.next()
        # 上下 padding 各 13px（见样式表 QPlainTextEdit padding: 12px 16px），
        # 再加文档自带上下边距（默认各 4px）和 2px 边框余量，避免刚好差几像素冒出滚动条
        目标 = int(math.ceil(总高 + 2 * 文档.documentMargin())) + 30
        目标 = max(self._min_height, min(self._max_height, 目标))
        if 目标 != self.height():
            self.setFixedHeight(目标)

    def resizeEvent(self, event) -> None:  # noqa: N802
        super().resizeEvent(event)
        self._fit_height()


def make_icon(kind: str, color: str) -> QIcon:
    """自绘 18x18 线性小图标：线宽、线帽、圆角统一，避免字符符号大小不一。"""
    图 = QPixmap(18, 18)
    图.fill(Qt.transparent)
    画笔 = QPainter(图)
    画笔.setRenderHint(QPainter.Antialiasing)
    笔 = QPen(QColor(color))
    笔.setWidthF(1.5)
    笔.setCapStyle(Qt.RoundCap)
    笔.setJoinStyle(Qt.RoundJoin)
    画笔.setPen(笔)

    if kind == "translate":      # 对话气泡
        画笔.drawRoundedRect(QRectF(2.5, 2.5, 13, 9.5), 3, 3)
        画笔.drawLine(5.5, 6.2, 12.5, 6.2)
        画笔.drawLine(5.5, 9.0, 10.5, 9.0)
    elif kind == "capture":      # 四角裁剪框
        画笔.drawLine(2.5, 6.0, 2.5, 2.5)
        画笔.drawLine(2.5, 2.5, 6.0, 2.5)
        画笔.drawLine(12.0, 2.5, 15.5, 2.5)
        画笔.drawLine(15.5, 2.5, 15.5, 6.0)
        画笔.drawLine(2.5, 12.0, 2.5, 15.5)
        画笔.drawLine(2.5, 15.5, 6.0, 15.5)
        画笔.drawLine(12.0, 15.5, 15.5, 15.5)
        画笔.drawLine(15.5, 15.5, 15.5, 12.0)
    elif kind == "history":      # 时钟
        画笔.drawEllipse(QRectF(2.5, 2.5, 13, 13))
        画笔.drawLine(9, 9, 9, 5.5)
        画笔.drawLine(9, 9, 11.5, 10.5)
    elif kind == "settings":     # 齿轮
        for 序 in range(6):
            角 = math.radians(序 * 60)
            画笔.drawLine(
                9 + 7.0 * math.cos(角), 9 + 7.0 * math.sin(角),
                9 + 9.0 * math.cos(角), 9 + 9.0 * math.sin(角),
            )
        画笔.drawEllipse(QRectF(4.5, 4.5, 9, 9))
        画笔.drawEllipse(QRectF(7.2, 7.2, 3.6, 3.6))
    elif kind == "chevron":      # 右箭头（列表行尾）
        画笔.drawLine(7.0, 4.5, 11.5, 9.0)
        画笔.drawLine(11.5, 9.0, 7.0, 13.5)
    画笔.end()
    return QIcon(图)


def icon_label(kind: str, color: str = "TEXT_DIM") -> QLabel:
    """把线性图标放进一个固定 18x18 的框里，保证每行图标占位一致。"""
    lab = QLabel()
    lab.setFixedSize(18, 18)
    lab.setPixmap(make_icon(kind, getattr(theme, color)).pixmap(18, 18))
    lab.setStyleSheet(透明)
    return lab


class ClickableFrame(QFrame):
    """能点的一行。Qt 里给实例赋 mousePressEvent 不生效，必须继承重写。"""

    clicked = Signal()

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setCursor(Qt.PointingHandCursor)
        # 可被 Tab 聚焦并用 Enter/Space 激活，键盘用户/读屏用户也能打开历史条目
        self.setFocusPolicy(Qt.StrongFocus)

    def mousePressEvent(self, event) -> None:  # noqa: N802
        if event.button() == Qt.LeftButton:
            self.clicked.emit()
        super().mousePressEvent(event)

    def keyPressEvent(self, event) -> None:  # noqa: N802
        if event.key() in (Qt.Key_Return, Qt.Key_Enter, Qt.Key_Space):
            self.clicked.emit()
            event.accept()
            return
        super().keyPressEvent(event)
