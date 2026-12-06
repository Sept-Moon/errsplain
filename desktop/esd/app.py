"""桌面版主窗口。

结构：
    侧栏（4 个页面）  |  内容区
    报错翻译 / 截图翻译 / 历史 / 设置

两条全局热键是从任何程序里都能召唤的入口：
    Ctrl+Alt+E  划词翻译（选中一段字，按下就翻）
    Ctrl+Alt+S  框选截图（圈住画面上的报错，识别后翻）
两条都不需要打开这个窗口，结果用悬浮卡贴在鼠标旁边显示。
"""

from __future__ import annotations

import ctypes
import json
import os
from datetime import datetime
from html import escape as html_escape
from pathlib import Path

from PySide6.QtCore import QObject, Qt, QThread, QTimer, Signal
from PySide6.QtGui import QAction, QColor, QFont, QIcon, QKeySequence, QPainter, QPixmap, QShortcut
from PySide6.QtWidgets import (
    QApplication,
    QCheckBox,
    QFrame,
    QHBoxLayout,
    QLabel,
    QMenu,
    QPlainTextEdit,
    QPushButton,
    QScrollArea,
    QSizePolicy,
    QStackedWidget,
    QSystemTrayIcon,
    QVBoxLayout,
    QWidget,
)

from . import capture, engine, hotkey, ocr, selection, theme
from .widgets import Badge, ClickableFrame, ResultCard, inline_html

APP_NAME = "报错翻译"
APP_VERSION = "0.1.0"
HISTORY_FILE = Path.home() / ".errsplain" / "desktop_history.json"


# ---------------------------------------------------------------------- 工具


def apply_dark_title_bar(widget: QWidget) -> None:
    """让 Windows 自带的标题栏变暗，跟窗口底色接上（Win10 1809+ 支持）。"""
    try:
        hwnd = int(widget.winId())
        value = ctypes.c_int(1)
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
    painter.setPen(QColor("#17171A"))
    font = QFont(theme.MONO_FONT, 30, QFont.Bold)
    painter.setFont(font)
    painter.drawText(pixmap.rect(), Qt.AlignCenter, "E!")
    painter.end()
    return QIcon(pixmap)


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

    def __init__(
        self,
        analysis: engine.Analysis | None = None,
        *,
        title: str = "",
        detail: str = "",
    ) -> None:
        super().__init__(None, Qt.ToolTip | Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint)
        self.setAttribute(Qt.WA_ShowWithoutActivating, True)
        self.setStyleSheet(
            f"QWidget {{ background:{theme.PANEL}; border:1px solid {theme.BORDER};"
            f"border-radius:10px; }}"
            f"QLabel {{ border:none; background:transparent; color:{theme.TEXT}; }}"
        )
        self._analysis = analysis

        outer = QVBoxLayout(self)
        outer.setContentsMargins(14, 12, 14, 12)
        outer.setSpacing(7)

        if analysis is None:
            # 单纯的一句话提示（比如「没有选中文字」），不做卡片样式
            head = QLabel(title)
            head.setStyleSheet(f"color:{theme.ACCENT}; font-size:13px; font-weight:600;")
            outer.addWidget(head)
            body = QLabel(detail)
            body.setWordWrap(True)
            body.setMaximumWidth(360)
            body.setStyleSheet(f"color:{theme.TEXT_SOFT}; font-size:12px;")
            outer.addWidget(body)
            self.setMaximumWidth(420)
            self.adjustSize()
            return

        best = analysis.best
        head = QHBoxLayout()
        head.setSpacing(8)
        if best is not None:
            color = theme.CATEGORY_COLORS.get(
                best.entry.category.lower(), theme.CATEGORY_COLORS["general"]
            )
            head.addWidget(Badge(best.entry.category, color))
        else:
            none_label = QLabel("没有匹配到词条")
            none_label.setStyleSheet(f"color:{theme.TEXT_SOFT};")
            head.addWidget(none_label)
        head.addStretch(1)
        source = QLabel(analysis.source)
        source.setStyleSheet(f"color:{theme.TEXT_DIM}; font-size:10px;")
        head.addWidget(source)
        outer.addLayout(head)

        if best is None:
            hint = QLabel("换一两行完整的报错再试，或把报错贴进主窗口。")
            hint.setWordWrap(True)
            hint.setStyleSheet(f"color:{theme.TEXT_SOFT}; font-size:12px;")
            outer.addWidget(hint)
        else:
            title = QLabel(best.entry.title)
            title.setWordWrap(True)
            title.setStyleSheet("font-size:14px; font-weight:600;")
            outer.addWidget(title)

            meaning = QLabel(inline_html(_shorten(best.entry.meaning, 56)))
            meaning.setWordWrap(True)
            meaning.setTextFormat(Qt.RichText)
            meaning.setStyleSheet(f"color:{theme.TEXT_SOFT}; font-size:12px;")
            meaning.setMaximumWidth(460)
            outer.addWidget(meaning)

            if best.entry.fixes:
                first = _shorten(best.entry.fixes[0], 34)
                fix = QLabel(
                    f'<span style="color:{theme.TEXT_DIM}; font-size:11px;">修复</span>'
                    f"&nbsp;&nbsp;"
                    f'<span style="color:{theme.ACCENT}; font-family:{theme.MONO_FONT};">01</span>'
                    f"&nbsp;&nbsp;{inline_html(first)}"
                )
                fix.setWordWrap(True)
                fix.setTextFormat(Qt.RichText)
                fix.setStyleSheet(f"color:{theme.TEXT_SOFT}; font-size:12px;")
                fix.setMaximumWidth(460)
                outer.addWidget(fix)

        foot = QLabel("点卡片复制全文 · 9 秒后自动消失")
        foot.setStyleSheet(f"color:{theme.TEXT_DIM}; font-size:10px;")
        outer.addWidget(foot)

        self.setFixedWidth(432)
        self.adjustSize()

    # ------------------------------------------------------------------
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
        QTimer.singleShot(9000, self.close)

    def keyPressEvent(self, event) -> None:  # noqa: N802
        if event.key() == Qt.Key_Escape:
            self.close()

    def mousePressEvent(self, event) -> None:  # noqa: N802
        # 点一下就把结果留在剪贴板里，然后收起
        if self._analysis is not None and self._analysis.best is not None:
            QApplication.clipboard().setText(_plain(self._analysis.best))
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


class SectionTitle(QWidget):
    """页面标题 + 一行说明（自绘）。

    为什么自绘：QLabel 上「全局样式表 13px + 自身样式表 20px」会被叠加两次，
    在 125% 缩放下出现重影，20px 的文字还会被 34px 的行高竖向切掉。
    QPainter 直接按字号画，位置和大小都是确定的。
    """

    def __init__(self, title: str, subtitle: str = "") -> None:
        super().__init__()
        self._title = title
        self._subtitle = subtitle
        self.setFixedHeight(56)

    def paintEvent(self, event) -> None:  # noqa: N802
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        painter.setRenderHint(QPainter.TextAntialiasing)

        title_font = QFont(theme.UI_FONT)
        title_font.setPixelSize(20)
        title_font.setBold(True)
        painter.setFont(title_font)
        painter.setPen(QColor(theme.TEXT))
        painter.drawText(0, 4, self.width(), 28, Qt.AlignLeft | Qt.AlignVCenter, self._title)

        if self._subtitle:
            sub_font = QFont(theme.UI_FONT)
            sub_font.setPixelSize(12)
            painter.setFont(sub_font)
            painter.setPen(QColor(theme.TEXT_DIM))
            painter.drawText(
                0, 34, self.width(), 20, Qt.AlignLeft | Qt.AlignVCenter, self._subtitle
            )
        painter.end()


class TranslatePage(QWidget):
    analyze_requested = Signal(str, str)   # 文本, 来源
    history_hit = Signal(object)           # engine.Analysis

    def __init__(self) -> None:
        super().__init__()
        self._last: engine.Analysis | None = None

        layout = QVBoxLayout(self)
        layout.setContentsMargins(28, 22, 28, 22)
        layout.setSpacing(14)

        layout.addWidget(
            SectionTitle("报错翻译", "贴一段报错进来。多行堆栈会自动挑出最关键的那一行。")
        )

        self.input = QPlainTextEdit()
        self.input.setObjectName("Input")
        self.input.setPlaceholderText(
            "粘贴报错…\n\n例：\nModuleNotFoundError: No module named 'requests'\n\nCtrl+Enter 分析"
        )
        self.input.setFixedHeight(150)
        layout.addWidget(self.input)

        row = QHBoxLayout()
        row.setSpacing(8)
        self.btn_analyze = QPushButton("分析")
        self.btn_analyze.setObjectName("Primary")
        self.btn_analyze.setCursor(Qt.PointingHandCursor)
        self.btn_analyze.clicked.connect(self._submit)
        row.addWidget(self.btn_analyze)

        self.btn_paste = QPushButton("粘贴剪贴板")
        self.btn_paste.setObjectName("Ghost")
        self.btn_paste.setCursor(Qt.PointingHandCursor)
        self.btn_paste.clicked.connect(self._paste)
        row.addWidget(self.btn_paste)

        self.btn_clear = QPushButton("清空")
        self.btn_clear.setObjectName("Ghost")
        self.btn_clear.setCursor(Qt.PointingHandCursor)
        self.btn_clear.clicked.connect(self._clear)
        row.addWidget(self.btn_clear)

        row.addStretch(1)
        self.status = QLabel("")
        self.status.setObjectName("Meta")
        row.addWidget(self.status)
        layout.addLayout(row)

        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.results_host = QWidget()
        self.results = QVBoxLayout(self.results_host)
        self.results.setContentsMargins(0, 4, 6, 4)
        self.results.setSpacing(10)
        self.results.addStretch(1)
        self.scroll.setWidget(self.results_host)
        layout.addWidget(self.scroll, 1)

        self._show_empty()

        shortcut = QShortcut(QKeySequence("Ctrl+Return"), self.input)
        shortcut.activated.connect(self._submit)

    # ------------------------------------------------------------------
    def _show_empty(self) -> None:
        empty = QLabel("还没有结果。贴一段报错，或者按 Ctrl+Alt+E 在任何程序里划词翻译。")
        empty.setObjectName("Empty")
        empty.setAlignment(Qt.AlignCenter)
        self.results.insertWidget(0, empty)
        self._empty_label = empty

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

    def show_analysis(self, analysis: engine.Analysis) -> None:
        self._last = analysis
        self._clear_results()
        self.status.setText(
            f"{analysis.source} · {analysis.millis} ms · 命中 {len(analysis.matches)} 条"
        )
        if not analysis.matches:
            empty = QLabel(
                "没有匹配到词条。换个更完整的一行试试（带错误类型名的那行最有用）。"
            )
            empty.setObjectName("Empty")
            empty.setAlignment(Qt.AlignCenter)
            empty.setWordWrap(True)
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
        layout = QVBoxLayout(self)
        layout.setContentsMargins(28, 22, 28, 22)
        layout.setSpacing(14)

        layout.addWidget(
            SectionTitle(
                "截图翻译",
                "拖一个框圈住画面上的报错。文字在本机识别，图片不出这台电脑。",
            )
        )

        box = QFrame()
        box.setObjectName("Card")
        box_layout = QVBoxLayout(box)
        box_layout.setContentsMargins(20, 18, 20, 18)
        box_layout.setSpacing(10)

        btn_row = QHBoxLayout()
        self.btn = QPushButton("框选屏幕区域")
        self.btn.setObjectName("Primary")
        self.btn.setCursor(Qt.PointingHandCursor)
        self.btn.setFixedSize(150, 36)
        self.btn.clicked.connect(self.capture_requested.emit)
        btn_row.addWidget(self.btn)

        hint = QLabel("快捷键 Ctrl+Alt+S · 不用打开本窗口 · Esc 取消")
        hint.setObjectName("Hint")
        btn_row.addWidget(hint, 1)
        box_layout.addLayout(btn_row)

        self.engine_hint = QLabel("")
        self.engine_hint.setObjectName("Meta")
        self.engine_hint.setWordWrap(True)
        box_layout.addWidget(self.engine_hint)
        layout.addWidget(box)

        # 识别原文：等宽小字，最多露三行，避免一坨乱码占满整页
        self.ocr_label = QLabel("")
        self.ocr_label.setObjectName("OcrBox")
        self.ocr_label.setWordWrap(True)
        self.ocr_label.setTextFormat(Qt.RichText)
        self.ocr_label.hide()
        layout.addWidget(self.ocr_label)

        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        host = QWidget()
        self.results = QVBoxLayout(host)
        self.results.setContentsMargins(0, 4, 6, 4)
        self.results.setSpacing(10)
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
            self.engine_hint.setText("识别引擎：本机离线 · 图片不出这台电脑 · 英文误认可自动纠正")
            self.btn.setEnabled(True)
        else:
            self.engine_hint.setText("这台电脑上没有可用的识别引擎，截图翻译暂时不可用。")
            self.btn.setEnabled(False)

    def show_captured(self, analysis: engine.Analysis, recognized: str, millis: int) -> None:
        while self.results.count() > 1:
            item = self.results.takeAt(0)
            widget = item.widget()
            if widget is not None:
                widget.deleteLater()

        # 只露前三行：OCR 原文常常带着界面上的按钮字，全列出来反而看不清重点
        # 这里显示的是纠错后的文本 —— 也就是真正拿去匹配的那一份，
        # 否则用户会看到 Modu1e / 1ine 这种误认，以为程序没认对。
        lines = [ln.strip() for ln in recognized.splitlines() if ln.strip()]
        preview = "<br>".join(html_escape(ln) for ln in lines[:3])
        if len(lines) > 3:
            preview += f'<br><span style="color:{theme.TEXT_DIM};">…… 其余 {len(lines) - 3} 行</span>'
        self.ocr_label.setText(
            f'<span style="color:{theme.TEXT_DIM}; font-size:11px;">'
            f"识别到的报错 · {len(lines)} 行 · {millis} ms · 英文误认已自动纠正</span><br>{preview}"
        )
        self.ocr_label.show()

        if not analysis.matches:
            empty = QLabel("框里的文字没匹配到词条。试试只框住报错那一两行。")
            empty.setObjectName("Empty")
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
        layout.setContentsMargins(28, 22, 28, 22)
        layout.setSpacing(12)
        layout.addWidget(SectionTitle("历史", "最近分析过的 30 条，点一条重新打开。"))

        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.host = QWidget()
        self.list_layout = QVBoxLayout(self.host)
        self.list_layout.setContentsMargins(0, 2, 6, 2)
        self.list_layout.setSpacing(6)
        self.list_layout.addStretch(1)
        self.scroll.setWidget(self.host)
        layout.addWidget(self.scroll, 1)

    def set_items(self, items: list[dict]) -> None:
        while self.list_layout.count() > 1:
            item = self.list_layout.takeAt(0)
            widget = item.widget()
            if widget is not None:
                widget.setParent(None)
                widget.deleteLater()

        if not items:
            empty = QLabel("还没有记录。")
            empty.setObjectName("Empty")
            empty.setAlignment(Qt.AlignCenter)
            self.list_layout.insertWidget(0, empty)
            return

        for index, item in enumerate(items):
            row = ClickableFrame()
            row.setObjectName("HistoryRow")
            inner = QHBoxLayout(row)
            inner.setContentsMargins(14, 10, 14, 10)
            inner.setSpacing(10)

            title = QLabel(item.get("title") or item.get("query", "")[:60])
            title.setStyleSheet(f"color:{theme.TEXT}; font-size:13px;")
            title.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Preferred)
            inner.addWidget(title, 1)

            meta = QLabel(f"{item.get('source', '')} · {item.get('time', '')}")
            meta.setObjectName("Meta")
            inner.addWidget(meta)

            row.clicked.connect(lambda i=index: self.open_requested.emit(i))
            self.list_layout.insertWidget(index, row)


class SettingsPage(QWidget):
    def __init__(self, hotkey_ok: bool, hotkey_msg: str) -> None:
        super().__init__()
        layout = QVBoxLayout(self)
        layout.setContentsMargins(28, 22, 28, 22)
        layout.setSpacing(12)
        layout.addWidget(SectionTitle("设置", "这个程序没有云服务，所有判断都在这台电脑上完成。"))

        count, cats = engine.stats()
        rows = [
            ("词库", f"{count} 条词条 · {cats} 个分类"),
            ("识别引擎", f"本机离线 · {self._ocr_name()}"),
            ("划词热键", "Ctrl + Alt + E　（选中一段文字后按下）"),
            ("截图热键", "Ctrl + Alt + S　（框选画面上的报错）"),
            ("热键状态", "已注册" if hotkey_ok else f"不可用：{hotkey_msg or '未知原因'}"),
            ("版本", f"{APP_VERSION}　与命令行版共用同一套词库"),
        ]
        card = QFrame()
        card.setObjectName("Card")
        inner = QVBoxLayout(card)
        inner.setContentsMargins(18, 16, 18, 16)
        inner.setSpacing(11)
        self._hotkey_label: QLabel | None = None
        self._hotkey_dot: QLabel | None = None
        for name, value in rows:
            line = QHBoxLayout()
            label = QLabel(name)
            label.setObjectName("SectionLabel")
            label.setFixedWidth(72)
            line.addWidget(label)
            if name == "热键状态":
                dot = QLabel("●")
                dot.setStyleSheet(
                    f"font-size:10px; color:{theme.OK if hotkey_ok else theme.DANGER};"
                )
                line.addWidget(dot)
                self._hotkey_dot = dot
            val = QLabel(value)
            val.setStyleSheet(f"color:{theme.TEXT_SOFT}; font-size:13px;")
            val.setWordWrap(True)
            line.addWidget(val, 1)
            inner.addLayout(line)
            if name == "热键状态":
                self._hotkey_label = val
        layout.addWidget(card)

        tip = QLabel(
            "想加自己的词条：编辑 ~/.errsplain/entries.json，重启本程序即可生效。"
        )
        tip.setObjectName("Hint")
        tip.setWordWrap(True)
        layout.addWidget(tip)
        layout.addStretch(1)

    def mark_preview(self) -> None:
        """出图/自检模式：本进程没去注册全局热键，界面仍按正常状态显示。"""
        self._render_hotkey(True, "已注册", theme.OK, theme.TEXT_SOFT)

    def update_hotkey(self, ok: bool, message: str = "") -> None:
        if ok:
            self._render_hotkey(True, "已注册", theme.OK, theme.TEXT_SOFT)
        else:
            self._render_hotkey(
                False, f"不可用：{message or '未知原因'}", theme.DANGER, theme.WARN
            )

    def _render_hotkey(
        self, ok: bool, text: str, dot_color: str, text_color: str
    ) -> None:
        if self._hotkey_label is not None:
            self._hotkey_label.setText(text)
            self._hotkey_label.setStyleSheet(
                f"color:{text_color}; font-size:13px;"
            )
        if self._hotkey_dot is not None:
            self._hotkey_dot.setStyleSheet(
                f"font-size:10px; color:{dot_color};"
            )

    def _ocr_name(self) -> str:
        try:
            from winrt.windows.media.ocr import OcrEngine

            return "、".join(l.language_tag for l in OcrEngine.available_recognizer_languages) or "无"
        except Exception:
            return "不可用"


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

        outer = QHBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(0)

        outer.addWidget(self._build_sidebar())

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
        outer.addWidget(self.stack, 1)

        # 连线
        self.translate_page.analyze_requested.connect(self.run_analysis)
        self.capture_page.capture_requested.connect(lambda: self.start_capture(False))
        self.history_page.open_requested.connect(self.open_history)

        self._load_history()
        headless = os.environ.get("ESD_HEADLESS") == "1"
        if not headless:
            self._start_hotkeys()
            self._build_tray()
        else:
            # 出图 / 测试模式：不抢全局热键，也不建托盘
            self.tray = None
            self._hotkeys = None
            self.settings_page.mark_preview()

        apply_dark_title_bar(self)

    # ------------------------------------------------------------------ 侧栏
    def _build_sidebar(self) -> QWidget:
        bar = QFrame()
        bar.setObjectName("Sidebar")
        bar.setFixedWidth(196)
        layout = QVBoxLayout(bar)
        layout.setContentsMargins(14, 18, 14, 14)
        layout.setSpacing(4)

        brand = QLabel("ERRSPLAIN")
        brand.setObjectName("Brand")
        layout.addWidget(brand)
        sub = QLabel(f"{APP_NAME} · 桌面版")
        sub.setObjectName("BrandSub")
        layout.addWidget(sub)
        layout.addSpacing(16)

        self._nav_buttons: list[QPushButton] = []
        for index, (label, mark) in enumerate(
            [("报错翻译", "◆"), ("截图翻译", "▢"), ("历史", "◷"), ("设置", "⚙")]
        ):
            btn = QPushButton(f"  {mark}   {label}")
            btn.setObjectName("Nav")
            btn.setCheckable(True)
            btn.setCursor(Qt.PointingHandCursor)
            btn.setChecked(index == 0)
            btn.clicked.connect(lambda _=False, i=index: self.switch_page(i))
            layout.addWidget(btn)
            self._nav_buttons.append(btn)

        layout.addStretch(1)

        foot = QLabel("Ctrl+Alt+E 划词\nCtrl+Alt+S 截图")
        foot.setObjectName("SideFoot")
        layout.addWidget(foot)
        return bar

    def switch_page(self, index: int) -> None:
        self.stack.setCurrentIndex(index)
        for i, btn in enumerate(self._nav_buttons):
            btn.setChecked(i == index)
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
        self.capture_page.ocr_label.setText(f'识别失败：{inline_html(message)}')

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
    app.setStyleSheet(theme.STYLESHEET)

    window = MainWindow()
    window.show()
    return app.exec()

