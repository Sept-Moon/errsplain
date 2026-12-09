"""桌面版主窗口。

结构：
    侧栏（4 个页面）  |  内容区
    报错翻译 / 截图翻译 / 历史 / 设置

两条全局热键是从任何程序里都能召唤的入口：
    Ctrl+Alt+E  划词翻译（选中一段字，按下就翻）
    Ctrl+Alt+S  框选截图（圈住画面上的报错，识别后翻）
两条都不需要打开这个窗口，结果用悬浮卡贴在鼠标旁边显示。

外观：深色默认，浅色压暗，可在「设置」里切换；切换时整块界面重建，
所以部件里只管「用到时读 theme.X」，不用各自维护刷新逻辑。
"""

from __future__ import annotations

import ctypes
import json
import os
from datetime import datetime, timedelta
from html import escape as html_escape
from pathlib import Path

from PySide6.QtCore import QObject, QSize, Qt, QThread, QTimer, Signal
from PySide6.QtGui import (
    QAction,
    QColor,
    QFont,
    QIcon,
    QKeySequence,
    QPainter,
    QPixmap,
    QShortcut,
)
from PySide6.QtWidgets import (
    QApplication,
    QFrame,
    QGraphicsDropShadowEffect,
    QHBoxLayout,
    QLabel,
    QMenu,
    QPlainTextEdit,
    QPushButton,
    QScrollArea,
    QStackedWidget,
    QSystemTrayIcon,
    QVBoxLayout,
    QWidget,
)

from . import capture, engine, hotkey, ocr, selection, theme
from errsplain import __version__ as errsplain_version
from .widgets import (
    ClickableFrame,
    MetricCard,
    ResultCard,
    card,
    chip,
    divider,
    ghost_button,
    inline_html,
    keycap,
    label,
    make_icon,
    primary_button,
    status_badge,
)

APP_NAME = "报错翻译"
APP_VERSION = errsplain_version
HISTORY_FILE = Path.home() / ".errsplain" / "desktop_history.json"

透明 = "background:transparent; border:none;"


# ---------------------------------------------------------------------- 工具


def apply_title_bar(widget: QWidget, dark: bool) -> None:
    """让 Windows 自带的标题栏跟随深浅模式（Win10 1809+ 支持）。"""
    try:
        hwnd = int(widget.winId())
        value = ctypes.c_int(1 if dark else 0)
        ctypes.WinDLL("dwmapi").DwmSetWindowAttribute(
            ctypes.c_void_p(hwnd), 20, ctypes.byref(value), ctypes.sizeof(value)
        )
    except Exception:
        pass


def app_icon() -> QIcon:
    """代码画一个图标，不依赖外部图片文件。"""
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


def page_header(layout: QVBoxLayout, title: str, desc: str, right: QWidget | None = None) -> None:
    """页头：大标题 + 一行说明，右上角可以挂一个状态徽章。"""
    行 = QHBoxLayout()
    文字块 = QVBoxLayout()
    文字块.setSpacing(4)
    文字块.addWidget(label(title, size=22, color="TEXT", bold=700))
    文字块.addWidget(label(desc, size=13, color="TEXT_DIM"))
    行.addLayout(文字块, 1)
    if right is not None:
        行.addWidget(right, alignment=Qt.AlignTop)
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


# ---------------------------------------------------------------------- 悬浮卡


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
        外框.setContentsMargins(24, 18, 24, 30)
        外框.setSpacing(0)

        卡片 = QFrame()
        卡片.setFixedWidth(self.卡片宽 if analysis is not None else self.提示卡宽)
        卡片.setStyleSheet(
            f"background:{theme.PANEL}; border:1px solid {theme.BORDER}; "
            f"border-radius:14px;"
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
        布局.setContentsMargins(18, 16, 18, 12)
        布局.setSpacing(10)

        if analysis is None:
            # 单纯的一句话提示（比如「没有选中文字」），不做完整卡片
            布局.addWidget(label(title, size=13, color="ACCENT", bold=600))
            布局.addWidget(label(detail, size=12, wrap=True))
            self.adjustSize()
            return

        best = analysis.best
        顶行 = QHBoxLayout()
        顶行.setSpacing(8)
        if best is not None:
            顶行.addWidget(chip(best.entry.category, theme.ACCENT_TINT, theme.ACCENT))
        else:
            顶行.addWidget(
                chip("未匹配", theme.LINE, theme.TEXT_DIM, mono=False, upper=False)
            )
        顶行.addStretch(1)
        顶行.addWidget(label(analysis.source, size=10, color="TEXT_DIM"))
        布局.addLayout(顶行)

        if best is None:
            布局.addWidget(label("没有匹配到词条", size=14, color="TEXT", bold=600))
            布局.addWidget(
                label("换一两行完整的报错再试，或把报错贴进主窗口。", size=12, wrap=True)
            )
        else:
            布局.addWidget(
                label(best.entry.title, size=15, color="TEXT", bold=600, wrap=True)
            )
            含义 = label(
                inline_html(_shorten(best.entry.meaning, 56)), wrap=True, rich=True
            )
            含义.setStyleSheet(
                f"{透明} color:{theme.TEXT_SOFT}; font-size:12px; line-height:160%;"
            )
            布局.addWidget(含义)

            if best.entry.fixes:
                修复条 = QFrame()
                修复条.setStyleSheet(
                    f"background:{theme.CODE_BG}; border:none; border-radius:9px;"
                )
                修复布局 = QHBoxLayout(修复条)
                修复布局.setContentsMargins(10, 8, 10, 8)
                修复布局.setSpacing(8)
                修复布局.addWidget(
                    label("修复 01", size=11, color="ACCENT", bold=600),
                    alignment=Qt.AlignTop,
                )
                修复文本 = label(
                    inline_html(_shorten(best.entry.fixes[0], 34)), wrap=True, rich=True
                )
                修复文本.setStyleSheet(
                    f"{透明} color:{theme.CODE_FG}; font-size:12px;"
                )
                修复布局.addWidget(修复文本, 1)
                布局.addWidget(修复条)

        布局.addSpacing(2)
        布局.addWidget(divider())

        底栏 = QHBoxLayout()
        底栏.addWidget(label("点击卡片复制全文", size=10, color="TEXT_DIM"))
        底栏.addStretch(1)
        底栏.addWidget(label("9 秒后自动消失", size=10, color="TEXT_FAINT"))
        布局.addLayout(底栏)

        # 倒计时进度条：还剩多久一眼看得到
        进度槽 = QFrame()
        进度槽.setFixedHeight(2)
        进度槽.setStyleSheet(
            f"background:{theme.LINE}; border:none; border-radius:1px;"
        )
        进度布局 = QHBoxLayout(进度槽)
        进度布局.setContentsMargins(0, 0, 0, 0)
        进度布局.setSpacing(0)
        self._进度条 = QFrame()
        self._进度条.setFixedWidth(self.卡片宽 - 36)
        self._进度条.setStyleSheet(
            f"background:{theme.ACCENT}; border:none; border-radius:1px;"
        )
        进度布局.addWidget(self._进度条)
        进度布局.addStretch(1)
        布局.addWidget(进度槽)

        self._timer = QTimer(self)
        self._timer.setInterval(100)
        self._timer.timeout.connect(self._tick)
        self.adjustSize()

    # ------------------------------------------------------------------
    def _tick(self) -> None:
        self._elapsed += 100
        比例 = max(0.0, 1 - self._elapsed / self.停留毫秒)
        self._进度条.setFixedWidth(int((self.卡片宽 - 36) * 比例))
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
        width, height = self.width(), self.height()
        x = min(max(area.left() + 8, pos.x() + 18), area.right() - width - 8)
        y = pos.y() + 20
        if y + height > area.bottom():
            y = pos.y() - height - 20
        self.move(x, y)
        self.show()
        if self._timer is not None:
            self._elapsed = 0
            self._进度条.setFixedWidth(self.卡片宽 - 36)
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
            QApplication.clipboard().setText(_plain(self._analysis.best))
        self._stop()
        self.close()


def _shorten(text: str, limit: int) -> str:
    """悬浮卡空间小，只留最靠前的一句：到第一个句号/分号就收，太长再硬截。"""
    text = text.strip()
    for mark in ("。", "；", "; "):
        cut = text.find(mark)
        if 0 < cut <= limit:
            return text[: cut + 1]
    if len(text) <= limit:
        return text
    return text[:limit].rstrip("，,、 ") + "…"


def _plain(match) -> str:
    e = match.entry
    lines = [e.title, "", f"含义：{e.meaning}"]
    if e.causes:
        lines += ["", "原因："] + [f"· {c}" for c in e.causes]
    if e.fixes:
        lines += ["", "修复："] + [f"{i}. {f}" for i, f in enumerate(e.fixes, start=1)]
    if e.note:
        lines += ["", f"注意：{e.note}"]
    return "\n".join(lines)


# ---------------------------------------------------------------------- 页面


class TranslatePage(QWidget):
    analyze_requested = Signal(str, str)   # 文本, 来源

    def __init__(self) -> None:
        super().__init__()
        self.last_analysis: engine.Analysis | None = None

        layout = QVBoxLayout(self)
        layout.setContentsMargins(28, 26, 28, 26)
        layout.setSpacing(16)

        page_header(
            layout,
            "报错翻译",
            "贴一段报错进来，多行堆栈会自动挑出最关键的那一行。",
            status_badge("● 离线可用", "ok"),
        )

        # ---- 输入卡
        输入卡, 输入布局 = card()
        输入布局.addWidget(label("报错原文 · 自动识别", size=11, color="TEXT_DIM"))
        self.input = QPlainTextEdit()
        self.input.setPlaceholderText(
            "粘贴报错…\n\n例：\nModuleNotFoundError: No module named 'requests'\n\nCtrl+Enter 分析"
        )
        self.input.setFixedHeight(132)
        输入布局.addWidget(self.input)

        行 = QHBoxLayout()
        行.setSpacing(10)
        self.btn_analyze = primary_button("分析")
        self.btn_analyze.clicked.connect(self._submit)
        行.addWidget(self.btn_analyze)
        self.btn_paste = ghost_button("粘贴剪贴板")
        self.btn_paste.clicked.connect(self._paste)
        行.addWidget(self.btn_paste)
        self.btn_clear = ghost_button("清空")
        self.btn_clear.clicked.connect(self._clear)
        行.addWidget(self.btn_clear)
        行.addStretch(1)
        self.status = label("", size=12, color="TEXT_DIM")
        行.addWidget(self.status)
        输入布局.addLayout(行)
        layout.addWidget(输入卡)

        # ---- 指标行：有结果才出现
        self.metrics = QWidget()
        指标布局 = QHBoxLayout(self.metrics)
        指标布局.setContentsMargins(0, 0, 0, 0)
        指标布局.setSpacing(14)
        self.metric_hits = MetricCard("命中词条", "0", "—")
        self.metric_millis = MetricCard("匹配耗时", "0 ms", "本地离线计算")
        self.metric_score = MetricCard("置信度", "—", "—")
        for 指标 in (self.metric_hits, self.metric_millis, self.metric_score):
            指标布局.addWidget(指标)
        self.metrics.hide()
        layout.addWidget(self.metrics)

        # ---- 结果区
        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.results_host = QWidget()
        self.results = QVBoxLayout(self.results_host)
        self.results.setContentsMargins(0, 2, 6, 2)
        self.results.setSpacing(12)
        self.results.addStretch(1)
        self.scroll.setWidget(self.results_host)
        layout.addWidget(self.scroll, 1)

        self._show_empty()

        shortcut = QShortcut(QKeySequence("Ctrl+Return"), self.input)
        shortcut.activated.connect(self._submit)

    # ------------------------------------------------------------------
    def _show_empty(self) -> None:
        empty = label(
            "还没有结果。贴一段报错，或者按 Ctrl+Alt+E 在任何程序里划词翻译。",
            size=13,
            color="TEXT_DIM",
        )
        empty.setAlignment(Qt.AlignCenter)
        self.results.insertWidget(0, empty)

    def _clear_results(self) -> None:
        while self.results.count() > 1:
            item = self.results.takeAt(0)
            widget = item.widget()
            if widget is not None:
                widget.deleteLater()

    def _submit(self) -> None:
        text = self.input.toPlainText().strip()
        if not text:
            self.status.setText("先贴一段报错")
            return
        self.status.setText("分析中…")
        self.analyze_requested.emit(text, "输入")

    def _paste(self) -> None:
        text = QApplication.clipboard().text().strip()
        if not text:
            self.status.setText("剪贴板是空的")
            return
        self.input.setPlainText(text)
        self._submit()

    def _clear(self) -> None:
        self.input.clear()
        self._clear_results()
        self._show_empty()
        self.status.clear()
        self.metrics.hide()
        self.last_analysis = None

    def show_analysis(self, analysis: engine.Analysis) -> None:
        self.last_analysis = analysis
        self._clear_results()
        self.status.setText(
            f"{analysis.source} · {analysis.millis} ms · 命中 {len(analysis.matches)} 条"
        )

        best = analysis.best
        self.metric_hits.update_values(
            str(len(analysis.matches)),
            f"输入 {analysis.raw_lines or 1} 行",
        )
        self.metric_millis.update_values(f"{analysis.millis} ms", "本地离线计算")
        if best is not None:
            self.metric_score.update_values(
                f"{best.score:.2f}", f"{best.confidence} · 首选词条"
            )
        else:
            self.metric_score.update_values("—", "没有命中词条")
        self.metrics.show()

        if not analysis.matches:
            empty = label(
                "没有匹配到词条。换个更完整的一行试试（带错误类型名的那行最有用）。",
                size=13,
                color="TEXT_DIM",
                wrap=True,
            )
            empty.setAlignment(Qt.AlignCenter)
            self.results.insertWidget(0, empty)
            return
        for i, match in enumerate(analysis.matches):
            self.results.insertWidget(i, ResultCard(match, rank=i))
        self.scroll.verticalScrollBar().setValue(0)

    def load(self, analysis: engine.Analysis) -> None:
        self.input.setPlainText(analysis.query)
        self.show_analysis(analysis)


class CapturePage(QWidget):
    capture_requested = Signal()

    def __init__(self) -> None:
        super().__init__()
        self.last_payload: tuple | None = None   # (analysis, 识别文本, 耗时)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(28, 26, 28, 26)
        layout.setSpacing(16)

        page_header(
            layout,
            "截图翻译",
            "拖一个框圈住画面上的报错。文字在本机识别，图片不出这台电脑。",
            status_badge("● 离线识别", "ok"),
        )

        # ---- 操作卡：主按钮 + 键帽 + 引擎状态条
        操作卡, 操作布局 = card()
        按钮行 = QHBoxLayout()
        按钮行.setSpacing(10)
        self.btn = primary_button("框选屏幕区域")
        self.btn.clicked.connect(self.capture_requested.emit)
        按钮行.addWidget(self.btn)
        按钮行.addSpacing(4)
        for 序, 键 in enumerate(("Ctrl", "Alt", "S")):
            if 序:
                按钮行.addWidget(label("+", size=12, color="TEXT_DIM"))
            按钮行.addWidget(keycap(键))
        按钮行.addSpacing(6)
        按钮行.addWidget(
            label("不用打开本窗口 · Esc 取消", size=12, color="TEXT_DIM")
        )
        按钮行.addStretch(1)
        操作布局.addLayout(按钮行)

        self.engine_hint = QFrame()
        self.engine_hint.setStyleSheet(
            f"background:{theme.OK_TINT}; border:none; border-radius:10px;"
        )
        引擎布局 = QHBoxLayout(self.engine_hint)
        引擎布局.setContentsMargins(12, 9, 12, 9)
        引擎布局.setSpacing(8)
        self.engine_dot = label("●", size=10, color="OK")
        self.engine_text = label("", size=12, color="OK", wrap=True)
        引擎布局.addWidget(self.engine_dot, alignment=Qt.AlignTop)
        引擎布局.addWidget(self.engine_text, 1)
        操作布局.addWidget(self.engine_hint)
        layout.addWidget(操作卡)

        # ---- 识别原文卡：识别完才出现
        识别卡, 识别布局 = card(margins=(20, 16, 20, 16), spacing=10)
        识别头 = QHBoxLayout()
        识别头.setSpacing(8)
        识别头.addWidget(label("识别到的报错", size=12, color="TEXT_SOFT", bold=600))
        self.ocr_chips = QHBoxLayout()
        self.ocr_chips.setSpacing(6)
        识别头.addLayout(self.ocr_chips)
        识别头.addStretch(1)
        识别头.addWidget(label("英文误认已自动纠正", size=11, color="TEXT_DIM"))
        识别布局.addLayout(识别头)

        代码框 = QFrame()
        代码框.setStyleSheet(
            f"background:{theme.CODE_BG}; border:none; border-radius:12px;"
        )
        代码布局 = QVBoxLayout(代码框)
        代码布局.setContentsMargins(14, 12, 14, 12)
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
        self.results.setContentsMargins(0, 2, 6, 2)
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
        if ok:
            self.engine_hint.setStyleSheet(
                f"background:{theme.OK_TINT}; border:none; border-radius:10px;"
            )
            self.engine_dot.setStyleSheet(f"{透明} color:{theme.OK}; font-size:10px;")
            self.engine_text.setStyleSheet(
                f"{透明} color:{theme.OK}; font-size:12px;"
            )
            self.engine_text.setText(
                "识别引擎：本机离线 · 图片不出这台电脑 · 英文误认可自动纠正"
            )
            self.btn.setEnabled(True)
        else:
            self.engine_hint.setStyleSheet(
                f"background:{theme.WARN_TINT}; border:none; border-radius:10px;"
            )
            self.engine_dot.setStyleSheet(f"{透明} color:{theme.WARN}; font-size:10px;")
            self.engine_text.setStyleSheet(
                f"{透明} color:{theme.WARN}; font-size:12px;"
            )
            self.engine_text.setText(
                "这台电脑上没有可用的识别引擎，截图翻译暂时不可用。"
            )
            self.btn.setEnabled(False)

    def _render_ocr(self) -> None:
        if self.last_payload is None:
            return
        _, recognized, millis = self.last_payload
        # 只露前三行：OCR 原文常常带着界面上的按钮字，全列出来反而看不清重点。
        # 这里显示的是纠错后的文本 —— 也就是真正拿去匹配的那一份。
        lines = [ln.strip() for ln in recognized.splitlines() if ln.strip()]
        clear_layout(self.ocr_chips)
        self.ocr_chips.addWidget(
            chip(f"{len(lines)} 行", theme.ACCENT_TINT, theme.ACCENT, mono=False, upper=False)
        )
        self.ocr_chips.addWidget(
            chip(f"{millis} ms", theme.ACCENT_TINT, theme.ACCENT, mono=False, upper=False)
        )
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

        if not analysis.matches:
            empty = label(
                "框里的文字没匹配到词条。试试只框住报错那一两行。",
                size=13,
                color="TEXT_DIM",
            )
            empty.setAlignment(Qt.AlignCenter)
            self.results.insertWidget(0, empty)
            return
        for i, match in enumerate(analysis.matches):
            self.results.insertWidget(i, ResultCard(match, rank=i))


class HistoryPage(QWidget):
    open_requested = Signal(object)

    def __init__(self) -> None:
        super().__init__()
        layout = QVBoxLayout(self)
        layout.setContentsMargins(28, 26, 28, 26)
        layout.setSpacing(14)

        页头行 = QHBoxLayout()
        文字块 = QVBoxLayout()
        文字块.setSpacing(4)
        文字块.addWidget(label("历史", size=22, color="TEXT", bold=700))
        文字块.addWidget(
            label("最近分析过的 30 条，点一条重新打开。", size=13, color="TEXT_DIM")
        )
        页头行.addLayout(文字块, 1)
        self.count_badge = status_badge("共 0 条 · 上限 30", "accent")
        页头行.addWidget(self.count_badge, alignment=Qt.AlignTop)
        layout.addLayout(页头行)

        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.host = QWidget()
        self.list_layout = QVBoxLayout(self.host)
        self.list_layout.setContentsMargins(0, 2, 6, 2)
        self.list_layout.setSpacing(8)
        self.list_layout.addStretch(1)
        self.scroll.setWidget(self.host)
        layout.addWidget(self.scroll, 1)

    # ------------------------------------------------------------------
    def _row(self, item: dict, index: int) -> QWidget:
        来源 = item.get("source", "") or "输入"
        底色, 字色 = {
            "划词": (theme.ACCENT_TINT, theme.ACCENT),
            "截图": (theme.WARN_TINT, theme.WARN),
            "输入": (theme.LINE, theme.TEXT_DIM),
        }.get(来源, (theme.LINE, theme.TEXT_DIM))

        行 = ClickableFrame()
        行.setObjectName("HistoryRow")
        行.setStyleSheet(
            f"#HistoryRow {{ background:{theme.PANEL}; "
            f"border:1px solid {theme.BORDER}; border-radius:12px; }}"
            f"#HistoryRow:hover {{ background:{theme.PANEL_HOVER}; "
            f"border:1px solid {theme.ACCENT_SOFT}; }}"
        )
        布局 = QHBoxLayout(行)
        布局.setContentsMargins(14, 11, 14, 11)
        布局.setSpacing(12)
        布局.addWidget(chip(来源, 底色, 字色, mono=False, upper=False))

        文字块 = QVBoxLayout()
        文字块.setSpacing(3)
        标题 = item.get("title") or item.get("query", "")[:60]
        文字块.addWidget(label(标题, size=13, color="TEXT"))
        片段 = " ".join(item.get("query", "").split())[:80]
        if 片段:
            文字块.addWidget(label(片段, size=11, color="TEXT_DIM", mono=True))
        布局.addLayout(文字块, 1)

        布局.addWidget(label(item.get("time", ""), size=12, color="TEXT_DIM", mono=True))
        布局.addWidget(label("›", size=16, color="TEXT_FAINT"))
        行.clicked.connect(lambda i=index: self.open_requested.emit(i))
        return 行

    def set_items(self, items: list[dict]) -> None:
        while self.list_layout.count() > 1:
            item = self.list_layout.takeAt(0)
            widget = item.widget()
            if widget is not None:
                widget.setParent(None)
                widget.deleteLater()

        self.count_badge.setText(f"共 {len(items)} 条 · 上限 30")

        if not items:
            empty = label("还没有记录。", size=13, color="TEXT_DIM")
            empty.setAlignment(Qt.AlignCenter)
            self.list_layout.insertWidget(0, empty)
            return

        # 按天分组：今天 / 昨天 / 更早。旧记录没有日期字段，统一归到「更早」。
        今天 = datetime.now().strftime("%Y-%m-%d")
        昨天 = (datetime.now() - timedelta(days=1)).strftime("%Y-%m-%d")
        分组: dict[str, list[tuple[int, dict]]] = {}
        for index, item in enumerate(items):
            日期 = str(item.get("date", ""))
            组名 = "今天" if 日期 == 今天 else "昨天" if 日期 == 昨天 else "更早"
            分组.setdefault(组名, []).append((index, item))

        位置 = 0
        for 组名 in ("今天", "昨天", "更早"):
            条目 = 分组.get(组名)
            if not 条目:
                continue
            self.list_layout.insertWidget(
                位置, label(f"{组名} · {len(条目)} 条", size=11, color="TEXT_DIM", bold=600)
            )
            位置 += 1
            for index, item in 条目:
                self.list_layout.insertWidget(位置, self._row(item, index))
                位置 += 1


class SettingsPage(QWidget):
    theme_requested = Signal(str)

    def __init__(self, hotkey_ok: bool, hotkey_msg: str) -> None:
        super().__init__()
        layout = QVBoxLayout(self)
        layout.setContentsMargins(28, 26, 28, 26)
        layout.setSpacing(14)

        page_header(
            layout,
            "设置",
            "这个程序没有云服务，所有判断都在这台电脑上完成。",
            status_badge("● 全部离线", "ok"),
        )

        self._hotkey_dot: QLabel | None = None
        self._hotkey_badge: QLabel | None = None

        def 小节(名称: str) -> None:
            layout.addWidget(label(名称, size=11, color="TEXT_DIM", bold=600))

        def 行(名称: str, *, 值: str | None = None, 键帽组=None, 状态: str | None = None):
            行布局 = QHBoxLayout()
            行布局.setSpacing(12)
            名 = label(名称, size=12, color="TEXT_DIM")
            名.setFixedWidth(72)
            行布局.addWidget(名)
            if 键帽组 is not None:
                for 序, 键 in enumerate(键帽组):
                    if 序:
                        行布局.addWidget(label("+", size=12, color="TEXT_DIM"))
                    行布局.addWidget(keycap(键))
                行布局.addSpacing(4)
            if 值 is not None:
                值标签 = QLabel(值)
                值标签.setTextFormat(Qt.RichText)
                值标签.setWordWrap(True)
                值标签.setStyleSheet(f"{透明} color:{theme.TEXT_SOFT}; font-size:13px;")
                行布局.addWidget(值标签, 1)
            if 状态 is not None:
                self._hotkey_dot = label("●", size=10, color="OK")
                self._hotkey_badge = status_badge(状态, "ok")
                行布局.addWidget(self._hotkey_dot)
                行布局.addWidget(self._hotkey_badge)
                行布局.addStretch(1)
            return 行布局

        # ---- 外观
        小节("外观")
        外观卡, 外观布局 = card(margins=(20, 16, 20, 16), spacing=12)
        外观行 = QHBoxLayout()
        外观行.setSpacing(12)
        外观名 = label("外观", size=12, color="TEXT_DIM")
        外观名.setFixedWidth(72)
        外观行.addWidget(外观名)

        分段 = QFrame()
        分段.setStyleSheet(
            f"background:{theme.BTN_BG}; border:1px solid {theme.BTN_BORDER}; "
            f"border-radius:9px;"
        )
        分段布局 = QHBoxLayout(分段)
        分段布局.setContentsMargins(3, 3, 3, 3)
        分段布局.setSpacing(3)
        for 文本, 模式 in (("深色", "dark"), ("浅色", "light")):
            按钮 = QPushButton(文本)
            按钮.setCheckable(True)
            按钮.setAutoExclusive(True)  # 点已选中的那个不会把它取消
            按钮.setChecked(theme.mode() == 模式)
            按钮.setFixedHeight(28)
            按钮.setCursor(Qt.PointingHandCursor)
            按钮.setStyleSheet(
                f"QPushButton {{ background:transparent; color:{theme.TEXT_SOFT}; "
                f"border:none; border-radius:7px; padding:0 16px; font-size:12px; }}"
                f"QPushButton:hover {{ background:{theme.BTN_HOVER}; }}"
                f"QPushButton:checked {{ background:{theme.ACCENT_TINT}; "
                f"color:{theme.ACCENT}; font-weight:600; }}"
            )
            按钮.clicked.connect(lambda _=False, m=模式: self.theme_requested.emit(m))
            分段布局.addWidget(按钮)
        外观行.addWidget(分段)
        外观行.addSpacing(4)
        外观行.addWidget(
            label("默认深色；浅色已压暗，长时间看不晃眼", size=12, color="TEXT_DIM"), 1
        )
        外观布局.addLayout(外观行)
        layout.addWidget(外观卡)

        # ---- 词库与引擎
        小节("词库与引擎")
        count, cats = engine.stats()
        卡一, 布局一 = card(margins=(20, 16, 20, 16), spacing=12)
        布局一.addLayout(行("词库", 值=f"{count} 条词条 · {cats} 个分类"))
        布局一.addWidget(divider())
        布局一.addLayout(行("识别引擎", 值=f"本机离线 · {self._ocr_name()}"))
        布局一.addWidget(divider())
        布局一.addLayout(行("版本", 值=f"{APP_VERSION} · 与命令行版共用同一套词库"))
        layout.addWidget(卡一)

        # ---- 全局热键
        小节("全局热键")
        卡二, 布局二 = card(margins=(20, 16, 20, 16), spacing=12)
        布局二.addLayout(
            行("划词热键", 键帽组=["Ctrl", "Alt", "E"], 值="选中一段文字后按下")
        )
        布局二.addWidget(divider())
        布局二.addLayout(
            行("截图热键", 键帽组=["Ctrl", "Alt", "S"], 值="框选画面上的报错")
        )
        布局二.addWidget(divider())
        布局二.addLayout(行("热键状态", 状态="已注册" if hotkey_ok else "不可用"))
        layout.addWidget(卡二)

        # ---- 提示条
        提示 = QFrame()
        提示.setStyleSheet(
            f"background:{theme.ACCENT_TINT}; border:none; border-radius:10px;"
        )
        提示布局 = QHBoxLayout(提示)
        提示布局.setContentsMargins(14, 11, 14, 11)
        提示文本 = QLabel(
            f'<span style="color:{theme.ACCENT};">想加自己的词条：</span>'
            f'<span style="color:{theme.TEXT_SOFT};">编辑 </span>'
            f"{inline_html('`~/.errsplain/entries.json`', 底色=theme.PANEL)}"
            f'<span style="color:{theme.TEXT_SOFT};">，重启本程序即可生效。</span>'
        )
        提示文本.setTextFormat(Qt.RichText)
        提示文本.setWordWrap(True)
        提示文本.setStyleSheet(f"{透明} font-size:13px;")
        提示布局.addWidget(提示文本)
        layout.addWidget(提示)

        layout.addStretch(1)

        if not hotkey_ok:
            self.update_hotkey(False, hotkey_msg)

    def _ocr_name(self) -> str:
        try:
            from winrt.windows.media.ocr import OcrEngine

            return "、".join(l.language_tag for l in OcrEngine.available_recognizer_languages) or "无"
        except Exception:
            return "不可用"

    def mark_preview(self) -> None:
        """出图/自检模式：本进程没去注册全局热键，界面仍按正常状态显示。"""
        self.update_hotkey(True)

    def update_hotkey(self, ok: bool, message: str = "") -> None:
        if self._hotkey_dot is not None:
            self._hotkey_dot.setStyleSheet(
                f"{透明} color:{theme.OK if ok else theme.DANGER}; font-size:10px;"
            )
        if self._hotkey_badge is not None:
            文字 = "已注册" if ok else f"不可用：{message or '未知原因'}"
            前景, 底色 = (
                (theme.OK, theme.OK_TINT) if ok else (theme.DANGER, theme.DANGER_TINT)
            )
            self._hotkey_badge.setText(文字)
            self._hotkey_badge.setStyleSheet(
                f"background:{底色}; color:{前景}; border-radius:8px; "
                f"padding:5px 12px; font-size:12px;"
            )


# ---------------------------------------------------------------------- 主窗口


class MainWindow(QWidget):
    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle(f"{APP_NAME}  {APP_VERSION}")
        self.setWindowIcon(app_icon())
        self.setStyleSheet(theme.STYLESHEET)
        self.resize(1080, 720)
        self.setMinimumSize(900, 620)
        self.history: list[dict] = []
        self._hotkey_ok = False
        self._hotkey_msg = ""
        self._floating: FloatingCard | None = None
        self._page_index = 0

        self._outer = QHBoxLayout(self)
        self._outer.setContentsMargins(0, 0, 0, 0)
        self._outer.setSpacing(0)

        self._build_ui()
        self._load_history()

        headless = os.environ.get("ESD_HEADLESS") == "1"
        if not headless:
            self._start_hotkeys()
            self._build_tray()
        else:
            # 出图 / 测试模式：不抢全局热键，也不建托盘
            self.tray = None
            self._hotkeys = None

        apply_title_bar(self, theme.is_dark())

    # ------------------------------------------------------------------ 界面装配
    def _build_ui(self) -> None:
        self.sidebar = self._build_sidebar()
        self.stack = QStackedWidget()
        self.translate_page = TranslatePage()
        self.capture_page = CapturePage()
        self.history_page = HistoryPage()
        self.settings_page = SettingsPage(self._hotkey_ok, self._hotkey_msg)
        for page in (
            self.translate_page,
            self.capture_page,
            self.history_page,
            self.settings_page,
        ):
            self.stack.addWidget(page)
        self._outer.addWidget(self.sidebar)
        self._outer.addWidget(self.stack, 1)

        # 连线
        self.translate_page.analyze_requested.connect(self.run_analysis)
        self.capture_page.capture_requested.connect(lambda: self.start_capture(False))
        self.history_page.open_requested.connect(self.open_history)
        self.settings_page.theme_requested.connect(self.set_theme)

        if os.environ.get("ESD_HEADLESS") == "1":
            self.settings_page.mark_preview()
        elif self._hotkey_ok or self._hotkey_msg:
            self.settings_page.update_hotkey(self._hotkey_ok, self._hotkey_msg)

        self.switch_page(self._page_index)

    def _teardown_ui(self) -> None:
        for widget in (self.sidebar, self.stack):
            self._outer.removeWidget(widget)
            widget.setParent(None)
            widget.deleteLater()

    def set_theme(self, mode: str, *, persist: bool = True) -> None:
        """切深浅模式：换调色板 → 记下当前状态 → 重建界面 → 恢复状态。"""
        if mode not in ("dark", "light") or mode == theme.mode():
            return
        theme.apply(mode)
        if persist:
            theme.save_mode(mode)
        应用 = QApplication.instance()
        if 应用 is not None:
            应用.setStyleSheet(theme.STYLESHEET)
        self.setStyleSheet(theme.STYLESHEET)

        状态 = {
            "page": self.stack.currentIndex(),
            "input": self.translate_page.input.toPlainText(),
            "translate": self.translate_page.last_analysis,
            "capture": self.capture_page.last_payload,
        }
        self._teardown_ui()
        self._build_ui()
        if 状态["input"]:
            self.translate_page.input.setPlainText(状态["input"])
        if 状态["translate"] is not None:
            self.translate_page.show_analysis(状态["translate"])
        if 状态["capture"] is not None:
            analysis, recognized, millis = 状态["capture"]
            self.capture_page.show_captured(analysis, recognized, millis)
        self.switch_page(状态["page"])
        apply_title_bar(self, theme.is_dark())

    # ------------------------------------------------------------------ 侧栏
    def _build_sidebar(self) -> QWidget:
        栏 = QFrame()
        栏.setFixedWidth(224)
        栏.setStyleSheet(
            f"background:{theme.SIDEBAR}; border-right:1px solid {theme.BORDER};"
        )
        layout = QVBoxLayout(栏)
        layout.setContentsMargins(18, 26, 18, 20)
        layout.setSpacing(6)

        品牌行 = QHBoxLayout()
        品牌行.setSpacing(10)
        标志 = QLabel("E")
        标志.setFixedSize(30, 30)
        标志.setAlignment(Qt.AlignCenter)
        标志.setStyleSheet(
            f"background:{theme.ACCENT}; color:#FFFFFF; border-radius:9px; "
            f"font-size:15px; font-weight:700;"
        )
        品牌文字 = QVBoxLayout()
        品牌文字.setSpacing(2)
        品牌名 = label("ERRSPLAIN", size=14, color="TEXT", bold=700)
        品牌名.setStyleSheet(
            f"{透明} color:{theme.TEXT}; font-size:14px; font-weight:700; "
            f"letter-spacing:1.2px;"
        )
        品牌文字.addWidget(品牌名)
        品牌文字.addWidget(label(f"{APP_NAME} · 桌面版", size=11, color="TEXT_DIM"))
        品牌行.addWidget(标志)
        品牌行.addLayout(品牌文字)
        layout.addLayout(品牌行)
        layout.addSpacing(22)

        self._nav_buttons: list[QPushButton] = []
        导航 = [
            ("translate", "报错翻译"),
            ("capture", "截图翻译"),
            ("history", "历史"),
            ("settings", "设置"),
        ]
        for index, (种类, 文本) in enumerate(导航):
            btn = QPushButton(f" {文本}")
            btn.setCheckable(True)
            btn.setAutoExclusive(True)
            btn.setCursor(Qt.PointingHandCursor)
            btn.setFixedHeight(40)
            btn.setIcon(make_icon(种类, theme.ACCENT if index == self._page_index else theme.TEXT_DIM))
            btn.setIconSize(QSize(18, 18))
            btn.setStyleSheet(
                f"QPushButton {{ background:transparent; color:{theme.TEXT_SOFT}; "
                f"border:none; border-radius:10px; text-align:left; font-size:14px; "
                f"padding-left:14px; }}"
                f"QPushButton:hover {{ background:{theme.BTN_HOVER}; }}"
                f"QPushButton:pressed {{ background:{theme.BTN_PRESSED}; }}"
                f"QPushButton:checked {{ background:{theme.ACCENT_TINT}; "
                f"color:{theme.ACCENT}; font-weight:600; }}"
            )
            btn.setChecked(index == self._page_index)
            btn.clicked.connect(lambda _=False, i=index: self.switch_page(i))
            layout.addWidget(btn)
            self._nav_buttons.append(btn)

        layout.addStretch(1)
        layout.addWidget(divider())
        layout.addSpacing(12)
        脚注 = QLabel("Ctrl+Alt+E  划词取词\nCtrl+Alt+S  框选截图")
        脚注.setStyleSheet(
            f"{透明} color:{theme.TEXT_DIM}; font-size:11px; line-height:160%;"
        )
        layout.addWidget(脚注)
        return 栏

    @staticmethod
    def _icon_size():
        from PySide6.QtCore import QSize

        return QSize(18, 18)

    def switch_page(self, index: int) -> None:
        self._page_index = index
        self.stack.setCurrentIndex(index)
        for i, btn in enumerate(self._nav_buttons):
            btn.setChecked(i == index)
            btn.setIcon(
                make_icon(
                    ("translate", "capture", "history", "settings")[i],
                    theme.ACCENT if i == index else theme.TEXT_DIM,
                )
            )
        if index == 2:
            self.history_page.set_items(self.history)

    # ------------------------------------------------------------------ 分析
    def run_analysis(self, text: str, source: str) -> engine.Analysis | None:
        try:
            analysis = engine.analyze(text, source=source)
        except engine.EngineError as exc:
            from PySide6.QtWidgets import QMessageBox

            QMessageBox.critical(self, "词库读取失败", str(exc))
            return None
        self.translate_page.show_analysis(analysis)
        self._remember(analysis)
        if self.stack.currentIndex() != 0:
            self.switch_page(0)
        return analysis

    def _remember(self, analysis: engine.Analysis) -> None:
        best = analysis.best
        self.history.insert(
            0,
            {
                "date": datetime.now().strftime("%Y-%m-%d"),
                "time": datetime.now().strftime("%H:%M"),
                "source": analysis.source,
                "query": analysis.query,
                "title": best.entry.title if best else "",
                "entry": best.entry.id if best else "",
                "score": round(best.score, 2) if best else 0.0,
            },
        )
        self.history = self.history[:30]
        self._save_history()

    def _load_history(self) -> None:
        try:
            raw = json.loads(HISTORY_FILE.read_text(encoding="utf-8"))
            if isinstance(raw, list):
                self.history = [item for item in raw if isinstance(item, dict)][:30]
        except Exception:
            self.history = []

    def _save_history(self) -> None:
        try:
            HISTORY_FILE.parent.mkdir(parents=True, exist_ok=True)
            HISTORY_FILE.write_text(
                json.dumps(self.history, ensure_ascii=False, indent=1), encoding="utf-8"
            )
        except Exception:
            pass  # 历史写不进去不影响主功能

    def open_history(self, index: int) -> None:
        if not (0 <= index < len(self.history)):
            return
        item = self.history[index]
        text = item.get("query", "")
        if not text:
            return
        self.translate_page.input.setPlainText(text)
        self.run_analysis(text, "历史")

    # ------------------------------------------------------------------ 截图
    def start_capture(self, silent: bool = True) -> None:
        if not ocr.available():
            if not silent:
                self.switch_page(1)
            return
        capture.grab_region(self._on_region)

    def _on_region(self, pixmap) -> None:
        if pixmap is None:
            return
        self.switch_page(1)
        from PySide6.QtGui import QImage

        image = pixmap.toImage().convertToFormat(QImage.Format_RGB888)
        width, height = image.width(), image.height()
        buffer = image.constBits().tobytes()
        # QImage 每行有 4 字节对齐的填充，裁掉多余部分再交给 PIL
        stride = image.bytesPerLine()
        from PIL import Image

        pil = Image.frombytes("RGB", (width, height), buffer, "raw", "RGB", stride, 1)

        def _work():
            result = ocr.recognize(pil, set(engine.keywords()))
            analysis = engine.analyze(result.repaired, source="截图", joined=True)
            return result, analysis

        self.capture_page.btn.setEnabled(False)
        self.capture_page.btn.setText("识别中…")
        self._worker = Worker(_work)
        self._worker.done.connect(self._on_ocr_done)
        self._worker.failed.connect(self._on_ocr_failed)
        self._worker.start()

    def _on_ocr_done(self, payload) -> None:
        result, analysis = payload
        self.capture_page.btn.setEnabled(True)
        self.capture_page.btn.setText("框选屏幕区域")
        self.capture_page.show_captured(analysis, result.repaired, result.millis)
        self._remember(analysis)

    def _on_ocr_failed(self, message: str) -> None:
        self.capture_page.btn.setEnabled(True)
        self.capture_page.btn.setText("框选屏幕区域")
        self.capture_page.last_payload = None
        self.capture_page.ocr_text.setText(
            f'<span style="color:{theme.DANGER};">识别失败：{inline_html(message)}</span>'
        )
        self.capture_page.ocr_card.show()

    # ------------------------------------------------------------------ 热键
    def _start_hotkeys(self) -> None:
        self._hotkeys = hotkey.HotkeyThread(
            {"选中文字": "Ctrl+Alt+E", "框选截图": "Ctrl+Alt+S"}
        )
        self._hotkeys.triggered.connect(self._on_hotkey)
        self._hotkeys.failed.connect(self._on_hotkey_failed)
        self._hotkeys.start()

    def _on_hotkey_failed(self, message: str) -> None:
        self._hotkey_msg = message
        self._hotkey_ok = False
        self.settings_page.update_hotkey(False, message)

    def _on_hotkey(self, name: str) -> None:
        if not self._hotkey_ok:
            self._hotkey_ok = True
            self.settings_page.update_hotkey(True)
        if name == "选中文字":
            self._translate_selection()
        elif name == "框选截图":
            self.start_capture(True)

    def _translate_selection(self) -> None:
        text = selection.copy_selection()
        if not text.strip():
            self._popup_plain("没有选中文字", "先在任意程序里选中一段报错，再按 Ctrl+Alt+E。")
            return
        try:
            analysis = engine.analyze(text, source="划词")
        except engine.EngineError:
            return
        self._remember(analysis)
        if analysis.best is not None:
            QApplication.clipboard().setText(_plain(analysis.best))
        self._show_floating(analysis)

    def _show_floating(self, analysis: engine.Analysis) -> None:
        if self._floating is not None:
            self._floating.close()
        self._floating = FloatingCard(analysis)
        self._floating.show_near_cursor()

    def _popup_plain(self, title: str, detail: str) -> None:
        if self._floating is not None:
            self._floating.close()
        self._floating = FloatingCard(title=title, detail=detail)
        self._floating.show_near_cursor()

    # ------------------------------------------------------------------ 托盘
    def _build_tray(self) -> None:
        self.tray = QSystemTrayIcon(app_icon(), self)
        self.tray.setToolTip(f"{APP_NAME} · Ctrl+Alt+E 划词")
        menu = QMenu()
        act_open = QAction("打开窗口", self)
        act_open.triggered.connect(self._restore)
        menu.addAction(act_open)
        act_capture = QAction("截图翻译", self)
        act_capture.triggered.connect(lambda: self.start_capture(True))
        menu.addAction(act_capture)
        menu.addSeparator()
        act_quit = QAction("退出", self)
        act_quit.triggered.connect(self._quit)
        menu.addAction(act_quit)
        self.tray.setContextMenu(menu)
        self.tray.activated.connect(
            lambda reason: self._restore()
            if reason == QSystemTrayIcon.Trigger
            else None
        )
        self.tray.show()

    def _restore(self) -> None:
        self.showNormal()
        self.raise_()
        self.activateWindow()

    def _quit(self) -> None:
        self._hotkeys.stop()
        self.tray.hide()
        QApplication.quit()

    # ------------------------------------------------------------------ 事件
    def closeEvent(self, event) -> None:  # noqa: N802
        # 关窗口不退出：热键和托盘还要用。真正退出走托盘菜单。
        if self.tray is None:
            super().closeEvent(event)
            return
        event.ignore()
        self.hide()
        self.tray.showMessage(
            APP_NAME,
            "已最小化到托盘。Ctrl+Alt+E 随时划词翻译。",
            QSystemTrayIcon.Information,
            2500,
        )


def main() -> int:
    QApplication.setAttribute(Qt.AA_DontCreateNativeWidgetSiblings, True)
    app = QApplication([])
    app.setApplicationName(APP_NAME)
    app.setQuitOnLastWindowClosed(False)
    # 默认字号交给 QFont，不写进样式表：全局字号和控件字号叠加会让汉字重影
    默认字体 = QFont(theme.UI_FONT)
    默认字体.setPixelSize(13)
    app.setFont(默认字体)
    theme.apply(theme.load_mode())
    app.setStyleSheet(theme.STYLESHEET)

    window = MainWindow()
    window.show()
    return app.exec()
