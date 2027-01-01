"""报错翻译页：贴文本 → 一行轻量信息条 + 结果列表。"""

from __future__ import annotations

from PySide6.QtCore import Signal
from PySide6.QtGui import QKeySequence, QShortcut
from PySide6.QtWidgets import (
    QApplication,
    QHBoxLayout,
    QVBoxLayout,
    QWidget,
)

from .. import engine
from ..result_card import ResultList
from ..widgets import (
    AutoTextEdit,
    card,
    ghost_button,
    keycap,
    label,
    link_button,
    primary_button,
)
from .common import page_header


class TranslatePage(QWidget):
    analyze_requested = Signal(str, str)   # 文本, 来源

    def __init__(self) -> None:
        super().__init__()
        self.last_analysis: engine.Analysis | None = None

        layout = QVBoxLayout(self)
        layout.setContentsMargins(28, 22, 28, 22)
        layout.setSpacing(12)

        page_header(layout, "报错翻译", "离线 · 把报错翻译成人话")

        # ---- 输入卡
        输入卡, 输入布局 = card(margins=(18, 14, 18, 14), spacing=10)

        字段行 = QHBoxLayout()
        字段行.setSpacing(8)
        字段行.addWidget(label("报错原文", size=12, color="TEXT_DIM"))
        字段行.addStretch(1)
        self.btn_clear = link_button("清空")
        self.btn_clear.setToolTip("清空输入和结果")
        self.btn_clear.clicked.connect(self._clear)
        字段行.addWidget(self.btn_clear)
        输入布局.addLayout(字段行)

        self.input = AutoTextEdit()
        self.input.setPlaceholderText(
            "把报错原文贴到这里，比如 ModuleNotFoundError: No module named 'requests'"
        )
        输入布局.addWidget(self.input)

        行 = QHBoxLayout()
        行.setSpacing(8)
        self.btn_analyze = primary_button("分析")
        self.btn_analyze.setToolTip("Ctrl+Enter")
        self.btn_analyze.clicked.connect(lambda: self._submit())
        行.addWidget(self.btn_analyze)
        self.btn_paste = ghost_button("粘贴剪贴板")
        self.btn_paste.clicked.connect(self._paste)
        行.addWidget(self.btn_paste)
        行.addStretch(1)
        行.addWidget(keycap("Ctrl"))
        行.addWidget(keycap("Enter"))
        行.addWidget(label("触发分析", size=12, color="TEXT_DIM"))
        输入布局.addLayout(行)
        layout.addWidget(输入卡)

        # ---- 一行轻量信息条：命中数 / 首选置信度 / 耗时（替代原来的三张大数字卡）
        self.meta = label("", size=12, color="TEXT_DIM", wrap=True)
        self.meta.hide()
        layout.addWidget(self.meta)

        # ---- 结果区（和截图页共用 ResultList）
        self.result_list = ResultList(
            empty_hint=(
                "这段文字和词库里的条目都不太沾边，换一段更完整的报错原文再试试"
                "（带上错误类型和提示语）。"
            )
        )
        layout.addWidget(self.result_list, 1)

        shortcut = QShortcut(QKeySequence("Ctrl+Return"), self.input)
        shortcut.activated.connect(lambda: self._submit())
        enter_shortcut = QShortcut(QKeySequence("Ctrl+Enter"), self.input)
        enter_shortcut.activated.connect(lambda: self._submit())

    # ------------------------------------------------------------------
    def _hint(self, message: str) -> None:
        """在信息条里给出即时反馈，避免点了按钮却没有任何响应。"""
        self.meta.setText(message)
        self.meta.show()

    def _submit(self, source: str = "输入") -> None:
        text = self.input.toPlainText().strip()
        if not text:
            self._hint("先粘贴或输入一段报错原文，再按 Ctrl+Enter 分析。")
            self.input.setFocus()
            return
        self.analyze_requested.emit(text, source)

    def _paste(self) -> None:
        text = QApplication.clipboard().text().strip()
        if not text:
            self._hint("剪贴板里没有可粘贴的文本。")
            return
        self.input.setPlainText(text)
        self._submit("剪贴板")

    def _clear(self) -> None:
        self.input.clear()
        self.input.setFocus()
        self.result_list.clear()
        self.meta.hide()
        self.last_analysis = None

    def show_analysis(self, analysis: engine.Analysis) -> None:
        self.last_analysis = analysis

        best = analysis.best
        weak = not analysis.matches and bool(analysis.weak)
        if best is not None:
            self.meta.setText(
                f"找到 {len(analysis.matches)} 条解释 · 首选置信度 "
                f"{best.confidence} · {round(best.confidence_score * 100)}% · {analysis.millis} ms"
            )
        elif weak:
            self.meta.setText(
                f"没认出来，下面是 {len(analysis.weak)} 条最接近的（仅供参考）"
                f" · {analysis.millis} ms"
            )
        else:
            self.meta.setText(f"没认出来 · {analysis.millis} ms")
        self.meta.show()

        self.result_list.show_analysis(analysis)

    def load(self, analysis: engine.Analysis) -> None:
        self.input.setPlainText(analysis.query)
        self.show_analysis(analysis)