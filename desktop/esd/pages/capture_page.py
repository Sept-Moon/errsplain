"""截图翻译页：框选屏幕 → 离线 OCR → 结果列表。"""

from __future__ import annotations

from html import escape as html_escape

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QLabel,
    QScrollArea,
    QVBoxLayout,
    QWidget,
)

from .. import engine, ocr, theme
from ..widgets import ResultCard, card, dot, keycap, label, primary_button, tag
from .common import 透明, clear_layout, page_header


class CapturePage(QWidget):
    capture_requested = Signal()

    def __init__(self) -> None:
        super().__init__()
        self.last_payload: tuple | None = None   # (analysis, 识别文本, 耗时)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(28, 24, 28, 24)
        layout.setSpacing(16)

        page_header(layout, "截图翻译")

        # ---- 操作卡：主按钮 + 键帽 + 引擎状态条
        操作卡, 操作布局 = card()
        按钮行 = QHBoxLayout()
        按钮行.setSpacing(8)
        self.btn = primary_button("框选屏幕区域")
        self.btn.clicked.connect(self.capture_requested.emit)
        按钮行.addWidget(self.btn)
        按钮行.addSpacing(4)
        for 键 in ("Ctrl", "Alt", "S"):
            按钮行.addWidget(keycap(键))
        按钮行.addStretch(1)
        操作布局.addLayout(按钮行)

        self.engine_hint = QFrame()
        self.engine_hint.setStyleSheet(
            f"background:{theme.OK_TINT}; border:none; border-radius:8px;"
        )
        引擎布局 = QHBoxLayout(self.engine_hint)
        引擎布局.setContentsMargins(12, 8, 12, 8)
        引擎布局.setSpacing(8)
        self.engine_dot = dot("OK")
        self.engine_text = label("", size=13, color="OK", wrap=True)
        引擎布局.addWidget(self.engine_dot, alignment=Qt.AlignTop)
        引擎布局.addWidget(self.engine_text, 1)
        操作布局.addWidget(self.engine_hint)
        layout.addWidget(操作卡)

        # ---- 识别原文卡：识别完才出现
        识别卡, 识别布局 = card(margins=(20, 16, 20, 16), spacing=10)
        识别头 = QHBoxLayout()
        识别头.setSpacing(8)
        self.ocr_chips = QHBoxLayout()
        self.ocr_chips.setSpacing(6)
        识别头.addLayout(self.ocr_chips)
        识别头.addStretch(1)
        识别布局.addLayout(识别头)

        代码框 = QFrame()
        代码框.setStyleSheet(
            f"background:{theme.CODE_BG}; border:none; border-radius:8px;"
        )
        代码布局 = QVBoxLayout(代码框)
        代码布局.setContentsMargins(16, 12, 16, 12)
        self.ocr_text = QLabel("")
        self.ocr_text.setWordWrap(True)
        self.ocr_text.setTextFormat(Qt.RichText)
        self.ocr_text.setStyleSheet(
            f"{透明} color:{theme.TEXT_SOFT}; font-family:{theme.MONO_FONT}; "
            f"font-size:13px; line-height:165%;"
        )
        代码布局.addWidget(self.ocr_text)
        识别布局.addWidget(代码框)
        self.ocr_card = 识别卡
        self.ocr_card.hide()
        layout.addWidget(self.ocr_card)

        # ---- 结果区
        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        host = QWidget()
        self.results = QVBoxLayout(host)
        self.results.setContentsMargins(0, 4, 8, 4)
        self.results.setSpacing(12)
        self.results.addStretch(1)
        self.scroll.setWidget(host)
        layout.addWidget(self.scroll, 1)

        self.set_ocr_state(ocr.available(), self._engine_name())

    def _engine_name(self) -> str:
        try:
            from winrt.windows.media.ocr import OcrEngine

            tags = [lang.language_tag for lang in OcrEngine.available_recognizer_languages]
            return "、".join(tags) if tags else "无"
        except Exception:
            return "不可用"

    def set_ocr_state(self, ok: bool, name: str) -> None:
        # 引擎正常时不显示这条状态条（少一行小字）；只有识别不可用才把原因摆出来。
        self.engine_hint.setVisible(not ok)
        底色, 字色 = (
            (theme.OK_TINT, theme.OK) if ok else (theme.WARN_TINT, theme.WARN)
        )
        self.engine_hint.setStyleSheet(
            f"background:{底色}; border:none; border-radius:8px;"
        )
        self.engine_dot.setStyleSheet(
            f"background:{字色}; border:none; border-radius:3px;"
        )
        self.engine_text.setStyleSheet(f"{透明} color:{字色}; font-size:13px;")
        self.engine_text.setText(
            "识别引擎：本机离线 · 图片不出这台电脑 · 英文误认可自动纠正"
            if ok
            else "这台电脑上没有可用的识别引擎，截图翻译暂时不可用。"
        )
        self.btn.setEnabled(ok)

    def _render_ocr(self) -> None:
        if self.last_payload is None:
            return
        _, recognized, millis = self.last_payload
        # 只露前三行：OCR 原文常常带着界面上的按钮字，全列出来反而看不清重点。
        # 这里显示的是纠错后的文本 —— 也就是真正拿去匹配的那一份。
        lines = [ln.strip() for ln in recognized.splitlines() if ln.strip()]
        clear_layout(self.ocr_chips)
        self.ocr_chips.addWidget(tag(f"{len(lines)} 行 · {millis} ms", mono=True))
        预览 = "<br>".join(html_escape(ln) for ln in lines[:3])
        if len(lines) > 3:
            预览 += f'<br><span style="color:{theme.TEXT_DIM};">…… 其余 {len(lines) - 3} 行</span>'
        self.ocr_text.setText(预览)
        self.ocr_card.show()

    def show_captured(self, analysis: engine.Analysis, recognized: str, millis: int) -> None:
        self.last_payload = (analysis, recognized, millis)
        self._render_ocr()

        while self.results.count() > 1:
            item = self.results.takeAt(0)
            widget = item.widget()
            if widget is not None:
                widget.deleteLater()

        for i, match in enumerate(analysis.matches or analysis.weak):
            self.results.insertWidget(i, ResultCard(match, rank=i))
