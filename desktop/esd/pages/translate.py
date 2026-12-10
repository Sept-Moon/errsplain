"""报错翻译页：贴文本 → 指标行 + 结果列表。"""

from __future__ import annotations

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QKeySequence, QShortcut
from PySide6.QtWidgets import (
    QApplication,
    QHBoxLayout,
    QPlainTextEdit,
    QScrollArea,
    QVBoxLayout,
    QWidget,
)

from .. import engine
from ..widgets import (
    MetricCard,
    ResultCard,
    card,
    ghost_button,
    primary_button,
)
from .common import page_header


class TranslatePage(QWidget):
    analyze_requested = Signal(str, str)   # 文本, 来源

    def __init__(self) -> None:
        super().__init__()
        self.last_analysis: engine.Analysis | None = None

        layout = QVBoxLayout(self)
        layout.setContentsMargins(28, 24, 28, 24)
        layout.setSpacing(16)

        page_header(layout, "报错翻译")

        # ---- 输入卡
        输入卡, 输入布局 = card()
        self.input = QPlainTextEdit()
        self.input.setFixedHeight(132)
        self.input.setPlaceholderText("ModuleNotFoundError: No module named 'requests'")
        输入布局.addWidget(self.input)

        行 = QHBoxLayout()
        行.setSpacing(8)
        self.btn_analyze = primary_button("分析")
        self.btn_analyze.setToolTip("Ctrl+Enter")
        self.btn_analyze.clicked.connect(self._submit)
        行.addWidget(self.btn_analyze)
        self.btn_paste = ghost_button("粘贴剪贴板")
        self.btn_paste.clicked.connect(self._paste)
        行.addWidget(self.btn_paste)
        self.btn_clear = ghost_button("清空")
        self.btn_clear.clicked.connect(self._clear)
        行.addWidget(self.btn_clear)
        行.addStretch(1)
        输入布局.addLayout(行)
        layout.addWidget(输入卡)

        # ---- 指标行：有结果才出现。三张卡不等宽，避免「等宽同类卡」的模板感。
        self.metrics = QWidget()
        指标布局 = QHBoxLayout(self.metrics)
        指标布局.setContentsMargins(0, 0, 0, 0)
        指标布局.setSpacing(12)
        self.metric_hits = MetricCard("命中词条", "0")
        self.metric_millis = MetricCard("匹配耗时", "0 ms")
        self.metric_score = MetricCard("置信度", "—")
        指标布局.addWidget(self.metric_hits, 2)
        指标布局.addWidget(self.metric_millis, 1)
        指标布局.addWidget(self.metric_score, 1)
        self.metrics.hide()
        layout.addWidget(self.metrics)

        # ---- 结果区
        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.results_host = QWidget()
        self.results = QVBoxLayout(self.results_host)
        self.results.setContentsMargins(0, 4, 8, 4)
        self.results.setSpacing(12)
        self.results.addStretch(1)
        self.scroll.setWidget(self.results_host)
        layout.addWidget(self.scroll, 1)

        shortcut = QShortcut(QKeySequence("Ctrl+Return"), self.input)
        shortcut.activated.connect(self._submit)

    # ------------------------------------------------------------------
    def _clear_results(self) -> None:
        while self.results.count() > 1:
            item = self.results.takeAt(0)
            widget = item.widget()
            if widget is not None:
                widget.deleteLater()

    def _submit(self) -> None:
        text = self.input.toPlainText().strip()
        if not text:
            return
        self.analyze_requested.emit(text, "输入")

    def _paste(self) -> None:
        text = QApplication.clipboard().text().strip()
        if not text:
            return
        self.input.setPlainText(text)
        self._submit()

    def _clear(self) -> None:
        self.input.clear()
        self._clear_results()
        self.metrics.hide()
        self.last_analysis = None

    def show_analysis(self, analysis: engine.Analysis) -> None:
        self.last_analysis = analysis
        self._clear_results()

        best = analysis.best
        self.metric_hits.update_values(str(len(analysis.matches)))
        self.metric_millis.update_values(f"{analysis.millis} ms")
        # 指标卡给档位（高/中/低）并附对应百分比；分数明细在各结果卡顶部
        if best is not None:
            百分比 = round(best.score * 100)
            self.metric_score.update_values(f"{best.confidence}（{百分比}%）")
        else:
            self.metric_score.update_values("—")
        self.metrics.show()

        for i, match in enumerate(analysis.matches or analysis.weak):
            self.results.insertWidget(i, ResultCard(match, rank=i))
        self.scroll.verticalScrollBar().setValue(0)

    def load(self, analysis: engine.Analysis) -> None:
        self.input.setPlainText(analysis.query)
        self.show_analysis(analysis)
