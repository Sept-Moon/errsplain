"""桌面版主窗口：侧栏（4 个页面）+ 内容区，装配各页面模块。

两条全局热键是从任何程序里都能召唤的入口：
    Ctrl+Alt+E  划词翻译（选中一段字，按下就翻）
    Ctrl+Alt+S  框选截图（圈住画面上的报错，识别后翻）
两条都不需要打开这个窗口，结果用悬浮卡贴在鼠标旁边显示。

外观：深色默认，浅色压暗，可在「设置」里切换；切换时整块界面重建，
所以部件里只管「用到时读 theme.X」，不用各自维护刷新逻辑。
"""

from __future__ import annotations

import json
import math
import os
from datetime import datetime
from pathlib import Path

from PySide6.QtCore import Qt, QSize
from PySide6.QtGui import QAction, QFont, QPixmap
from PySide6.QtWidgets import (
    QApplication,
    QFrame,
    QHBoxLayout,
    QLabel,
    QMenu,
    QPushButton,
    QStackedWidget,
    QSystemTrayIcon,
    QVBoxLayout,
    QWidget,
)

from . import capture, engine, hotkey, ocr, selection, theme
from .resources import resource_path
from .pages.capture_page import CapturePage
from .pages.common import (
    APP_NAME,
    APP_VERSION,
    Worker,
    apply_title_bar,
    app_icon,
)
from .pages.floating import FloatingCard
from .pages.history import HistoryPage
from .pages.settings import SettingsPage
from .pages.translate import TranslatePage
from .result_card import plain_text
from .widgets import inline_html, label, make_icon

HISTORY_FILE = Path.home() / ".errsplain" / "desktop_history.json"
_HISTORY_QUERY_MAX = 20_000


def _clean_history(raw) -> list[dict]:
    """把磁盘/内存里的历史记录清洗成界面可安全使用的结构。

    历史 JSON 可能被手工改坏、旧版本字段类型不同，或含超长粘贴文本；
    直接信任会在 `query[:60]`、`setPlainText(query)` 或 JSON 序列化时崩。
    """
    if not isinstance(raw, list):
        return []
    cleaned: list[dict] = []
    for item in raw:
        if not isinstance(item, dict):
            continue
        query = item.get("query", "")
        if not isinstance(query, str) or not query.strip():
            continue
        if len(query) > _HISTORY_QUERY_MAX:
            query = query[-_HISTORY_QUERY_MAX:]

        def 文本字段(键: str) -> str:
            值 = item.get(键, "")
            return 值 if isinstance(值, str) else ""

        score = item.get("score", 0.0)
        if not isinstance(score, (int, float)) or isinstance(score, bool) or not math.isfinite(score):
            score = 0.0
        cleaned.append(
            {
                "date": 文本字段("date"),
                "time": 文本字段("time"),
                "source": 文本字段("source"),
                "query": query,
                "title": 文本字段("title"),
                "entry": 文本字段("entry"),
                "score": round(float(score), 2),
            }
        )
    return cleaned


def _atomic_write_text(path: Path, 文本: str) -> None:
    """先写同目录临时文件再替换：中途断电/崩溃不会留下半截 JSON。"""
    临时 = path.with_name(f".{path.name}.{os.getpid()}.tmp")
    try:
        with 临时.open("w", encoding="utf-8") as 句柄:
            句柄.write(文本)
            句柄.flush()
            os.fsync(句柄.fileno())
        os.replace(临时, path)
    except Exception:
        if 临时.exists():
            临时.unlink(missing_ok=True)
        raise


class MainWindow(QWidget):
    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle(f"{APP_NAME}  {APP_VERSION}")
        self.setWindowIcon(app_icon())
        # 主窗口和四个页面都要自己画 BG（见 theme.py 的「页面底色」），
        # 否则卡片之间会露出窗口底，浅色模式下看着有深有浅。
        self.setObjectName("mainWindow")
        self.setAttribute(Qt.WA_StyledBackground, True)
        self.setStyleSheet(theme.STYLESHEET)
        self.resize(1080, 720)
        self.setMinimumSize(900, 620)
        self.history: list[dict] = []
        self._hotkey_ok = False
        self._hotkey_msg = ""
        self._floating: FloatingCard | None = None
        self._worker: Worker | None = None
        self._ocr_pending = False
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
            page.setObjectName("page")
            page.setAttribute(Qt.WA_StyledBackground, True)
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
        # 悬浮卡是按旧调色板画好的，不会跟着重建；先收掉，
        # 免得深色卡片还挂在已经变浅的界面上。
        if self._floating is not None:
            self._floating.close()
            self._floating = None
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
        栏.setFixedWidth(240)
        栏.setStyleSheet(
            f"background:{theme.SIDEBAR}; border-right:1px solid {theme.BORDER};"
        )
        layout = QVBoxLayout(栏)
        layout.setContentsMargins(16, 24, 16, 16)
        layout.setSpacing(4)

        品牌行 = QHBoxLayout()
        品牌行.setSpacing(10)
        标志 = QLabel()
        标志.setFixedSize(32, 32)
        标志.setAlignment(Qt.AlignCenter)
        品牌图 = QPixmap(str(resource_path("docs", "logo.png")))
        if not 品牌图.isNull():
            标志.setPixmap(
                品牌图.scaled(32, 32, Qt.KeepAspectRatio, Qt.SmoothTransformation)
            )
        else:
            标志.setText("E")
            标志.setStyleSheet(
                f"background:{theme.ACCENT}; color:#FFFFFF; border-radius:8px; "
                f"font-size:16px; font-weight:700;"
            )
        品牌文字 = QVBoxLayout()
        品牌文字.setSpacing(2)
        品牌名 = label(APP_NAME, size=16, color="TEXT", bold=600)
        品牌文字.addWidget(品牌名)
        品牌行.addWidget(标志)
        品牌行.addLayout(品牌文字)
        layout.addLayout(品牌行)
        layout.addSpacing(24)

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
            btn.setFixedHeight(36)
            btn.setIcon(make_icon(种类, theme.ACCENT if index == self._page_index else theme.TEXT_DIM))
            btn.setIconSize(QSize(18, 18))
            btn.setStyleSheet(
                f"QPushButton {{ background:transparent; color:{theme.TEXT_SOFT}; "
                f"border:none; border-radius:8px; text-align:left; font-size:14px; "
                f"padding-left:12px; }}"
                f"QPushButton:hover {{ background:{theme.BTN_HOVER}; }}"
                f"QPushButton:pressed {{ background:{theme.BTN_PRESSED}; }}"
                f"QPushButton:checked {{ background:{theme.NAV_SELECTED}; "
                f"color:{theme.TEXT}; font-weight:600; }}"
            )
            btn.setChecked(index == self._page_index)
            btn.clicked.connect(lambda _=False, i=index: self.switch_page(i))
            layout.addWidget(btn)
            self._nav_buttons.append(btn)

        layout.addStretch(1)
        return 栏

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
        query = analysis.query
        if len(query) > _HISTORY_QUERY_MAX:
            query = query[-_HISTORY_QUERY_MAX:]
        self.history.insert(
            0,
            {
                "date": datetime.now().strftime("%Y-%m-%d"),
                "time": datetime.now().strftime("%H:%M"),
                "source": analysis.source,
                "query": query,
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
        except Exception:
            self.history = []
            return
        self.history = _clean_history(raw)[:30]

    def _save_history(self) -> None:
        try:
            HISTORY_FILE.parent.mkdir(parents=True, exist_ok=True)
            文本 = json.dumps(self.history, ensure_ascii=False, indent=1)
            _atomic_write_text(HISTORY_FILE, 文本)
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
        # OCR 还在跑时忽略重复触发：否则会叠新遮罩并覆盖 self._worker，
        # 上一个 QThread 失去引用后可能在运行中被销毁，直接崩溃。
        if self._worker is not None and self._worker.isRunning():
            return
        capture.grab_region(self._on_region)

    def _on_region(self, pixmap) -> None:
        if pixmap is None:
            return
        if self._worker is not None and self._worker.isRunning():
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
        self._ocr_pending = True
        worker = Worker(_work)
        self._worker = worker
        worker.done.connect(self._on_ocr_done)
        worker.failed.connect(self._on_ocr_failed)
        worker.finished.connect(self._on_worker_finished)
        worker.start()

    def _reset_capture_button(self) -> None:
        self.capture_page.btn.setEnabled(True)
        self.capture_page.btn.setText("框选屏幕区域")

    def _on_ocr_done(self, payload) -> None:
        result, analysis = payload
        self._ocr_pending = False
        self._reset_capture_button()
        self.capture_page.show_captured(analysis, result.repaired, result.millis)
        self._remember(analysis)

    def _on_ocr_failed(self, message: str) -> None:
        self._ocr_pending = False
        self._reset_capture_button()
        self._show_ocr_failure(message)

    def _show_ocr_failure(self, message: str) -> None:
        self.capture_page.last_payload = None
        self.capture_page.ocr_text.setText(
            f'<span style="color:{theme.DANGER};">识别失败：{inline_html(message)}</span>'
        )
        self.capture_page.ocr_card.show()

    def _on_worker_finished(self) -> None:
        """线程对象收尾：正常/异常结束都释放引用，并兜底恢复按钮。"""
        worker = self.sender()
        if worker is self._worker:
            self._worker = None
        if self._ocr_pending:
            # Worker 只捕获 Exception；若线程因更底层异常中途退出，按钮不能永远
            # 卡在禁用的「识别中…」。
            self._ocr_pending = False
            self._reset_capture_button()
            self._show_ocr_failure("识别线程异常退出，请重试。")
        if isinstance(worker, Worker):
            worker.deleteLater()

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
            QApplication.clipboard().setText(plain_text(analysis.best.entry))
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
        if self._worker is not None and self._worker.isRunning():
            # 退出时别让仍在运行的 QThread 被析构；给 OCR 一点收尾时间
            self._worker.requestInterruption()
            self._worker.wait(1500)
        if self._hotkeys is not None:
            self._hotkeys.stop()
        if self.tray is not None:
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
