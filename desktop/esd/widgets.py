"""界面部件：卡片、键帽、状态点、线性图标、指标卡、结果卡。

排版语言沿用命令行版（编辑器风）：「含义 / 原因 / 修复 / 注意」分段，
修复步骤带 01/02/03 编号。视觉上只留三件事：中性卡片 + 1px 细线、安静的等宽小字、
有含义时才出现的状态点。颜色一律「用到时再读 theme.X」，切换深浅模式不用重建部件。

字号只用六档：12 元信息 / 13 正文 / 14 导航与按钮 / 16 卡片标题 / 22 页面标题 /
28 指标数字。圆角分三档：键帽 6、控件 8、卡片 16。
"""

from __future__ import annotations

import html
import math
import re

from PySide6.QtCore import QRectF, Qt, QTimer, Signal
from PySide6.QtGui import QColor, QGuiApplication, QIcon, QPainter, QPen, QPixmap
from PySide6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from . import theme

_CODE_RE = re.compile(r"`([^`]+)`")

# 结果卡默认只列这么多条原因 / 修复，其余折叠。词库里中位各 4 条，
# 一次全铺出来就是一大段字；想看全的按「展开全部」。
精简条数 = 2

透明 = "background:transparent; border:none;"


# ------------------------------------------------------------------ 小部件


def inline_html(text: str, 底色: str | None = None) -> str:
    """把 `命令` 渲染成行内代码块，其余文本转义。"""
    parts: list[str] = []
    last = 0
    bg = 底色 or theme.CODE_BG
    for m in _CODE_RE.finditer(text):
        parts.append(html.escape(text[last : m.start()]).replace("\n", "<br>"))
        code = html.escape(m.group(1))
        parts.append(
            f'<span style="background:{bg}; color:{theme.CODE_FG};'
            f'font-family:{theme.MONO_FONT}; padding:1px 5px; border-radius:5px;">'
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

    def mousePressEvent(self, event) -> None:  # noqa: N802
        if event.button() == Qt.LeftButton:
            self.clicked.emit()
        super().mousePressEvent(event)


class MetricCard(QFrame):
    """指标小卡：弱标签 + 大数字。"""

    def __init__(self, name: str, value: str) -> None:
        super().__init__()
        self.setStyleSheet(
            f"background:{theme.PANEL}; border:1px solid {theme.BORDER}; "
            f"border-radius:16px;"
        )
        布局 = QVBoxLayout(self)
        布局.setContentsMargins(16, 16, 16, 16)
        布局.setSpacing(4)
        布局.addWidget(label(name, size=12, color="TEXT_DIM"))
        self._value = label(value, size=28, color="TEXT", bold=600)
        布局.addWidget(self._value)

    def update_values(self, value: str) -> None:
        self._value.setText(value)


# ------------------------------------------------------------------ 结果卡


def _commands_of(entry) -> list[str]:
    """词条里可以直接执行的命令；旧版 errsplain 没有这个方法时返回空。"""
    取 = getattr(entry, "runnable_commands", None)
    return list(取()) if callable(取) else []


def _小按钮样式() -> str:
    """复制类小按钮的统一样式（用到时再读 theme，深浅模式都不用重建）。"""
    return (
        f"QPushButton {{ background:{theme.BTN_BG}; color:{theme.TEXT_SOFT}; "
        f"border:1px solid {theme.BTN_BORDER}; border-radius:8px; "
        f"padding:0 12px; font-size:12px; }}"
        f"QPushButton:hover {{ background:{theme.BTN_HOVER}; }}"
        f"QPushButton:pressed {{ background:{theme.BTN_PRESSED}; }}"
    )


def _plain_text(entry) -> str:
    """一条结果的纯文本版本，供复制 / 写回剪贴板。纯拼装，不碰 Qt 控件。"""
    lines = [entry.title, "", f"含义：{entry.meaning}"]
    if entry.causes:
        lines += ["", "原因："] + [f"· {c}" for c in entry.causes]
    if entry.fixes:
        lines += ["", "修复："] + [
            f"{i}. {f}" for i, f in enumerate(entry.fixes, start=1)
        ]
    # 只补词条里显式写的命令：从「修法」抽出来的命令正文里已经有了，重复一遍没意义
    显式命令 = list(getattr(entry, "commands", ()) or ())
    if 显式命令:
        lines += ["", "命令："] + 显式命令
    if entry.note:
        lines += ["", f"注意：{entry.note}"]
    return "\n".join(lines)


def _confidence_kind(confidence: str) -> str:
    return {"高": "ok", "中": "warn", "低": "danger"}.get(confidence, "accent")


def _confidence_color(confidence: str) -> str:
    """置信度只用一个状态点表示颜色，文字保持弱档。"""
    return {
        "高": theme.OK,
        "中": theme.WARN,
        "低": theme.DANGER,
    }.get(confidence, theme.TEXT_DIM)


class ResultCard(QFrame):
    """一条匹配结果的完整卡片。"""

    def __init__(self, match, *, rank: int = 0, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._match = match
        entry = match.entry

        self.setStyleSheet(
            f"background:{theme.PANEL}; border:1px solid {theme.BORDER}; "
            f"border-radius:16px;"
        )
        outer = QVBoxLayout(self)
        outer.setContentsMargins(24, 20, 24, 20)
        outer.setSpacing(12)

        # ---- 顶部：分类 + 首选 + 置信度（状态点 + 安静小字）
        top = QHBoxLayout()
        top.setSpacing(8)
        top.addWidget(tag(entry.category))
        if rank == 0:
            top.addWidget(tag("首选", mono=False))
        top.addStretch(1)
        top.addWidget(dot(_confidence_color(match.confidence)))
        top.addWidget(
            label(f"{match.confidence} {match.score:.2f}", size=12, color="TEXT_DIM", mono=True)
        )
        outer.addLayout(top)

        # ---- 标题
        outer.addWidget(label(entry.title, size=16, color="TEXT", bold=600, wrap=True))

        # ---- 分段正文：含义 / 原因 / 修复，段与段之间一条细线
        # 默认只给「含义 + 2 条原因 + 2 条修复」，其余折叠在「展开全部」后面：
        # 词库里原因和修复中位各 4 条，一次全铺出来就是一大段字。
        段落: list[tuple[str, str]] = []   # 精简, 完整

        含义文本 = inline_html(entry.meaning)
        段落.append((含义文本, 含义文本))

        if entry.causes:
            def 原因文本(条数: int) -> str:
                return "<br>".join(
                    f'<span style="color:{theme.TEXT_DIM};">•</span>&nbsp;&nbsp;'
                    f"{inline_html(c)}"
                    for c in entry.causes[:条数]
                )

            段落.append((原因文本(精简条数), 原因文本(len(entry.causes))))

        if entry.fixes:
            def 修复文本(条数: int) -> str:
                return "<br>".join(
                    f'<span style="color:{theme.TEXT_DIM}; font-family:{theme.MONO_FONT};">'
                    f"{i:02d}</span>&nbsp;&nbsp;{inline_html(fix)}"
                    for i, fix in enumerate(entry.fixes[:条数], start=1)
                )

            段落.append((修复文本(精简条数), 修复文本(len(entry.fixes))))

        self._可折叠: list[tuple[QLabel, str, str]] = []
        命令列表 = _commands_of(entry)
        for 序, (精简, 完整) in enumerate(段落):
            块 = QVBoxLayout()
            块.setSpacing(6)
            正文 = label(精简, wrap=True, rich=True)
            正文.setStyleSheet(
                f"{透明} color:{theme.TEXT_SOFT}; font-size:13px; line-height:155%;"
            )
            块.addWidget(正文)
            outer.addLayout(块)
            if 精简 != 完整:
                self._可折叠.append((正文, 精简, 完整))
            if 序 < len(段落) - 1 or entry.note or 命令列表:
                outer.addWidget(divider())

        # ---- 命令：一条一行 + 复制按钮，复制出去就是命令本身
        for 命令 in 命令列表:
            行 = QHBoxLayout()
            行.setSpacing(8)
            行.addWidget(label(命令, size=12, color="TEXT_SOFT", mono=True, wrap=True), 1)
            按钮 = QPushButton("复制")
            按钮.setFixedHeight(28)
            按钮.setCursor(Qt.PointingHandCursor)
            按钮.setStyleSheet(_小按钮样式())
            按钮.clicked.connect(
                lambda _=False, c=命令, b=按钮: self._copy_command(c, b)
            )
            行.addWidget(按钮)
            outer.addLayout(行)
        if 命令列表 and entry.note:
            outer.addWidget(divider())

        if entry.note:
            注意条 = QFrame()
            注意条.setStyleSheet(
                f"background:{theme.WARN_TINT}; border:none; border-radius:8px;"
            )
            注意布局 = QHBoxLayout(注意条)
            注意布局.setContentsMargins(16, 12, 16, 12)
            注意文本 = label(inline_html(entry.note), wrap=True, rich=True)
            注意文本.setStyleSheet(
                f"{透明} color:{theme.WARN}; font-size:13px; line-height:155%;"
            )
            注意布局.addWidget(注意文本)
            outer.addWidget(注意条)

        # ---- 底部：展开全部 + 复制
        foot = QHBoxLayout()
        foot.setSpacing(8)
        foot.addStretch(1)
        if self._可折叠:
            self._expanded = False
            self._toggle_btn = QPushButton("展开全部")
            self._toggle_btn.setFixedHeight(32)
            self._toggle_btn.setCursor(Qt.PointingHandCursor)
            self._toggle_btn.setStyleSheet(_小按钮样式())
            self._toggle_btn.clicked.connect(self._toggle)
            foot.addWidget(self._toggle_btn)
        self._copy_btn = QPushButton("复制")
        self._copy_btn.setFixedHeight(32)
        self._copy_btn.setCursor(Qt.PointingHandCursor)
        self._copy_btn.setStyleSheet(_小按钮样式())
        self._copy_btn.clicked.connect(self._copy)
        foot.addWidget(self._copy_btn)
        outer.addLayout(foot)

    # ------------------------------------------------------------------
    def _toggle(self) -> None:
        """精简 / 完整 两种正文切换。"""
        self._expanded = not self._expanded
        for 控件, 精简, 完整 in self._可折叠:
            控件.setText(完整 if self._expanded else 精简)
        self._toggle_btn.setText("收起" if self._expanded else "展开全部")

    def plain_text(self) -> str:
        """纯文本版本，供复制 / 写回剪贴板。"""
        return _plain_text(self._match.entry)

    def _copy_command(self, 命令: str, 按钮: QPushButton) -> None:
        """复制单条命令：复制出去就是命令本身，不带反引号和多余空格。"""
        QGuiApplication.clipboard().setText(命令)
        按钮.setText("✓")
        按钮.setEnabled(False)
        QTimer.singleShot(1200, lambda: (按钮.setText("复制"), 按钮.setEnabled(True)))

    def _copy(self) -> None:
        QGuiApplication.clipboard().setText(self.plain_text())
        # 复制成功给个明确反馈：按钮变绿，1.2 秒后复原
        btn = self._copy_btn
        btn.setText("✓ 已复制")
        btn.setEnabled(False)
        btn.setStyleSheet(
            f"QPushButton {{ background:{theme.OK_TINT}; color:{theme.OK}; "
            f"border:1px solid {theme.OK}; border-radius:8px; "
            f"padding:0 12px; font-size:12px; }}"
        )
        QTimer.singleShot(
            1200,
            lambda: (
                btn.setText("复制"),
                btn.setEnabled(True),
                btn.setStyleSheet(_小按钮样式()),
            ),
        )
