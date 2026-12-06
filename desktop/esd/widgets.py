"""结果卡片等界面部件。

卡片的排版语言沿用命令行版（编辑器风）：左栏标签「含义 / 原因 / 修复 / 注意」，
右栏内容，步骤带 01/02/03 编号。这样两边看起来是同一个产品。
"""

from __future__ import annotations

import html
import re

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QGuiApplication
from PySide6.QtWidgets import (
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)

from . import theme

_CODE_RE = re.compile(r"`([^`]+)`")

_CONFIDENCE_COLOR = {"高": theme.OK, "中": theme.WARN, "低": theme.TEXT_DIM}


def inline_html(text: str) -> str:
    """把 `命令` 渲染成行内代码块，其余文本转义。"""
    parts: list[str] = []
    last = 0
    for m in _CODE_RE.finditer(text):
        parts.append(html.escape(text[last : m.start()]).replace("\n", "<br>"))
        code = html.escape(m.group(1))
        parts.append(
            f'<span style="background:{theme.CODE_BG}; color:{theme.CODE_FG};'
            f'font-family:{theme.MONO_FONT};">&nbsp;{code}&nbsp;</span>'
        )
        last = m.end()
    parts.append(html.escape(text[last:]).replace("\n", "<br>"))
    return "".join(parts)


def _label(text: str, name: str, *, size: int | None = None) -> QLabel:
    lab = QLabel(text)
    lab.setObjectName(name)
    lab.setWordWrap(True)
    lab.setTextFormat(Qt.RichText)
    lab.setSizePolicy(QSizePolicy.Preferred, QSizePolicy.Minimum)
    if size:
        lab.setStyleSheet(f"font-size:{size}px;")
    return lab


class Badge(QLabel):
    """分类徽章：深底彩字，跟命令行版一致。"""

    def __init__(self, text: str, color: str) -> None:
        super().__init__(text.upper())
        self.setStyleSheet(
            f"background:{color}22; color:{color}; border:1px solid {color}44;"
            f'border-radius:4px; padding:2px 7px; font-size:10px;'
            f'letter-spacing:0.8px; font-family:"{theme.MONO_FONT}";'
        )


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


class ResultCard(QFrame):
    """一条匹配结果的完整卡片。"""

    def __init__(self, match, *, rank: int = 0, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setObjectName("Card")
        self._match = match
        entry = match.entry

        outer = QVBoxLayout(self)
        outer.setContentsMargins(16, 14, 16, 14)
        outer.setSpacing(10)

        # ---- 顶部：分类徽章 + 置信度
        top = QHBoxLayout()
        top.setSpacing(8)
        color = theme.CATEGORY_COLORS.get(entry.category.lower(), theme.CATEGORY_COLORS["general"])
        top.addWidget(Badge(entry.category, color))
        if rank == 0:
            first = QLabel("首选")
            first.setStyleSheet(
                f"color:{theme.ACCENT}; font-size:10px; border:1px solid {theme.ACCENT_SOFT};"
                "border-radius:4px; padding:2px 6px; letter-spacing:0.8px;"
            )
            top.addWidget(first)
        top.addStretch(1)
        conf = QLabel(f"置信度 {match.confidence}")
        conf.setStyleSheet(
            f"color:{_CONFIDENCE_COLOR.get(match.confidence, theme.TEXT_DIM)}; font-size:11px;"
        )
        top.addWidget(conf)
        score = QLabel(f"{match.score:.2f}")
        score.setObjectName("Meta")
        top.addWidget(score)
        outer.addLayout(top)

        # ---- 标题
        title = _label(entry.title, "CardTitle")
        outer.addWidget(title)

        # ---- 分段正文
        grid = QGridLayout()
        grid.setContentsMargins(0, 2, 0, 0)
        grid.setHorizontalSpacing(12)
        grid.setVerticalSpacing(7)
        grid.setColumnMinimumWidth(0, 34)
        grid.setColumnStretch(1, 1)
        row = 0

        def section(name: str, widget: QWidget) -> None:
            nonlocal row
            lab = QLabel(name)
            lab.setObjectName("SectionLabel")
            lab.setAlignment(Qt.AlignTop | Qt.AlignLeft)
            grid.addWidget(lab, row, 0)
            grid.addWidget(widget, row, 1)
            row += 1

        section("含义", _label(inline_html(entry.meaning), "CardBody"))

        if entry.causes:
            causes = "<br>".join(
                f'<span style="color:{theme.TEXT_FAINT};">—</span>&nbsp;{inline_html(c)}'
                for c in entry.causes[:3]
            )
            section("原因", _label(causes, "CardBody"))

        if entry.fixes:
            steps = []
            for i, fix in enumerate(entry.fixes[:5], start=1):
                steps.append(
                    f'<span style="color:{theme.ACCENT}; font-family:{theme.MONO_FONT};">'
                    f"{i:02d}</span>&nbsp;&nbsp;{inline_html(fix)}"
                )
            section("修复", _label("<br>".join(steps), "CardBody"))

        if entry.note:
            section(
                "注意",
                _label(
                    f'<span style="color:{theme.WARN};">{inline_html(entry.note)}</span>',
                    "CardBody",
                ),
            )

        outer.addLayout(grid)

        # ---- 底部：命中理由 + 复制
        foot = QHBoxLayout()
        foot.setSpacing(6)
        reasons = QLabel("匹配依据：" + " · ".join(match.reasons))
        reasons.setObjectName("Meta")
        reasons.setWordWrap(True)
        foot.addWidget(reasons, 1)
        copy_btn = QPushButton("复制")
        copy_btn.setObjectName("Ghost")
        copy_btn.setFixedHeight(26)
        copy_btn.setCursor(Qt.PointingHandCursor)
        copy_btn.clicked.connect(self._copy)
        foot.addWidget(copy_btn)
        outer.addLayout(foot)

    # ------------------------------------------------------------------
    def plain_text(self) -> str:
        """纯文本版本，供复制 / 写回剪贴板。"""
        e = self._match.entry
        lines = [e.title, "", f"含义：{e.meaning}"]
        if e.causes:
            lines += ["", "原因："] + [f"· {c}" for c in e.causes]
        if e.fixes:
            lines += ["", "修复："] + [
                f"{i}. {f}" for i, f in enumerate(e.fixes, start=1)
            ]
        if e.note:
            lines += ["", f"注意：{e.note}"]
        return "\n".join(lines)

    def _copy(self) -> None:
        QGuiApplication.clipboard().setText(self.plain_text())
        btn = self.sender()
        if isinstance(btn, QPushButton):
            btn.setText("已复制")
            btn.setEnabled(False)
            from PySide6.QtCore import QTimer

            QTimer.singleShot(1200, lambda: (btn.setText("复制"), btn.setEnabled(True)))
