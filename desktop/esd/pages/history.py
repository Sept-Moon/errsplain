"""历史页：最近 30 条，支持按关键词过滤，点一条重新打开。"""

from __future__ import annotations

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QHBoxLayout,
    QLineEdit,
    QScrollArea,
    QVBoxLayout,
    QWidget,
)

from .. import theme
from ..widgets import ClickableFrame, dot, icon_label, label, tag
from .common import page_header


def _filter_items(items: list[dict], 关键字: str) -> list[tuple[int, dict]]:
    """按关键词过滤历史条目，返回 (原始序号, 条目)；纯函数便于单测。"""
    关键字 = 关键字.strip().lower()
    结果: list[tuple[int, dict]] = []
    for 序号, 条目 in enumerate(items):
        文本 = f"{条目.get('query', '')} {条目.get('title', '')}".lower()
        if not 关键字 or 关键字 in 文本:
            结果.append((序号, 条目))
    return 结果


class HistoryPage(QWidget):
    open_requested = Signal(object)

    def __init__(self) -> None:
        super().__init__()
        layout = QVBoxLayout(self)
        layout.setContentsMargins(28, 24, 28, 24)
        layout.setSpacing(16)

        page_header(layout, "历史", "最近翻译过的 30 条记录")

        self._items: list[dict] = []

        self.search = QLineEdit()
        self.search.setPlaceholderText("搜索历史")
        self.search.textChanged.connect(self._render)
        layout.addWidget(self.search)

        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.host = QWidget()
        self.list_layout = QVBoxLayout(self.host)
        self.list_layout.setContentsMargins(0, 4, 8, 4)
        self.list_layout.setSpacing(8)
        self.list_layout.addStretch(1)
        self.scroll.setWidget(self.host)
        layout.addWidget(self.scroll, 1)

    # ------------------------------------------------------------------
    def _filtered(self) -> list[tuple[int, dict]]:
        return _filter_items(self._items, self.search.text())

    def _row(self, 序号: int, 条目: dict) -> QWidget:
        来源 = 条目.get("source", "") or "输入"
        点色 = {
            "划词": theme.ACCENT,
            "截图": theme.WARN,
            "输入": theme.TEXT_DIM,
        }.get(来源, theme.TEXT_DIM)

        行 = ClickableFrame()
        行.setObjectName("HistoryRow")
        行.setStyleSheet(
            f"#HistoryRow {{ background:{theme.PANEL}; "
            f"border:1px solid {theme.BORDER}; border-radius:12px; }}"
            f"#HistoryRow:hover {{ background:{theme.PANEL_HOVER}; "
            f"border:1px solid {theme.BORDER}; }}"
        )
        布局 = QHBoxLayout(行)
        布局.setContentsMargins(16, 12, 16, 12)
        布局.setSpacing(8)
        布局.addWidget(dot(点色))
        布局.addWidget(tag(来源, mono=False))

        文字块 = QVBoxLayout()
        文字块.setSpacing(4)
        标题 = 条目.get("title") or 条目.get("query", "")[:60]
        文字块.addWidget(label(标题, size=14, color="TEXT"))
        片段 = " ".join(条目.get("query", "").split())[:80]
        if 片段:
            文字块.addWidget(label(片段, size=12, color="TEXT_DIM", mono=True))
        布局.addLayout(文字块, 1)

        布局.addSpacing(4)
        布局.addWidget(label(条目.get("time", ""), size=12, color="TEXT_DIM", mono=True))
        布局.addWidget(icon_label("chevron", "TEXT_DIM"))
        行.clicked.connect(lambda i=序号: self.open_requested.emit(i))
        return 行

    def _render(self) -> None:
        while self.list_layout.count() > 1:
            item = self.list_layout.takeAt(0)
            widget = item.widget()
            if widget is not None:
                widget.setParent(None)
                widget.deleteLater()

        for 序号, 条目 in self._filtered():
            self.list_layout.insertWidget(self.list_layout.count() - 1, self._row(序号, 条目))

    def set_items(self, items: list[dict]) -> None:
        self._items = items
        self._render()
