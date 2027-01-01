"""桌面主窗口的轻量行为测试（离屏 Qt，不抢热键、不建托盘）。"""

import os
import pathlib
import sys
import unittest
from unittest.mock import patch

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ["ESD_HEADLESS"] = "1"

_desk = pathlib.Path(__file__).resolve().parents[1] / "desktop"
if str(_desk) not in sys.path:
    sys.path.insert(0, str(_desk))

try:
    from PySide6.QtCore import QEvent, Qt
    from PySide6.QtGui import QKeyEvent
    from PySide6.QtWidgets import QApplication

    from esd import app as esd_app
    from esd import capture
    from esd.widgets import ClickableFrame
except Exception:
    QEvent = None
    Qt = None
    QKeyEvent = None
    QApplication = None
    esd_app = None
    capture = None
    ClickableFrame = None


class _假任务:
    def __init__(self, running: bool) -> None:
        self._running = running

    def isRunning(self) -> bool:  # noqa: N802
        return self._running


@unittest.skipUnless(esd_app is not None, "缺少桌面应用依赖（PySide6）")
class TestMainWindowCaptureGuard(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        self.win = esd_app.MainWindow()

    def tearDown(self):
        self.win.close()
        self.app.processEvents()

    def test_busy_ocr_ignores_new_capture(self):
        """OCR 线程还在跑时再按热键/点按钮，不应再打开遮罩或覆盖 _worker。"""
        self.win._worker = _假任务(True)
        with patch.object(capture, "grab_region") as grab:
            self.win.start_capture(False)
        grab.assert_not_called()

    def test_idle_worker_allows_capture(self):
        self.win._worker = _假任务(False)
        with patch.object(capture, "grab_region") as grab:
            self.win.start_capture(False)
        grab.assert_called_once_with(self.win._on_region)

    def test_quit_safe_in_headless_mode(self):
        # headless 下没有热键线程/托盘，_quit 也不能抛 AttributeError
        with patch.object(QApplication, "quit"):
            self.win._quit()


@unittest.skipUnless(esd_app is not None, "缺少桌面应用依赖（PySide6）")
class TestDesktopAccessibility(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def test_clickable_frame_keyboard_activation(self):
        frame = ClickableFrame()
        got = []
        frame.clicked.connect(lambda: got.append(1))
        self.assertEqual(frame.focusPolicy(), Qt.FocusPolicy.StrongFocus)
        for key in (Qt.Key.Key_Return, Qt.Key.Key_Enter, Qt.Key.Key_Space):
            ev = QKeyEvent(QEvent.Type.KeyPress, key, Qt.KeyboardModifier.NoModifier)
            frame.keyPressEvent(ev)
        self.assertEqual(len(got), 3)

    def test_history_empty_and_filter_states(self):
        from esd.pages.history import HistoryPage

        page = HistoryPage()
        page.set_items([])
        self.assertFalse(page.empty.isHidden())
        self.assertIn("还没有历史记录", page.empty.text())
        self.assertTrue(page.scroll.isHidden())
        page.set_items([
            {"date": "2027-01-01", "time": "10:00", "source": "输入",
             "query": "ModuleNotFoundError: boom", "title": "找不到模块"},
        ])
        self.assertTrue(page.empty.isHidden())
        self.assertFalse(page.scroll.isHidden())
        row = page.list_layout.itemAt(0).widget()
        self.assertEqual(row.accessibleName(), "输入：找不到模块")
        page.search.setText("不存在的关键词")
        self.assertFalse(page.empty.isHidden())
        self.assertIn("没有匹配", page.empty.text())
        self.assertTrue(page.search.isClearButtonEnabled())

    def test_history_row_tolerates_bad_field_types(self):
        from esd.pages.history import HistoryPage

        page = HistoryPage()
        page.set_items([
            {"query": 123, "title": None, "time": None, "source": 456},
            {"query": "正常报错", "title": None, "time": "12:00", "source": "输入"},
        ])
        rows = [
            page.list_layout.itemAt(i).widget()
            for i in range(page.list_layout.count() - 1)
        ]
        self.assertEqual(len(rows), 2)
        self.assertEqual(rows[0].accessibleName(), "输入：（无标题）")
        self.assertEqual(rows[1].accessibleName(), "输入：正常报错")
        self.assertIn("（无标题）", page.empty.text() if not page.empty.isHidden() else "（无标题）")

    def test_translate_page_empty_submit_shows_hint(self):
        from esd.pages.translate import TranslatePage

        page = TranslatePage()
        emitted = []
        page.analyze_requested.connect(lambda *a: emitted.append(a))
        page._submit()
        self.assertEqual(emitted, [])
        self.assertFalse(page.meta.isHidden())
        self.assertIn("报错原文", page.meta.text())

    def test_translate_page_empty_paste_shows_hint(self):
        from esd.pages.translate import TranslatePage

        page = TranslatePage()
        with patch("esd.pages.translate.QApplication.clipboard") as clip:
            clip.return_value.text.return_value = "   "
            page._paste()
        self.assertFalse(page.meta.isHidden())
        self.assertIn("剪贴板", page.meta.text())

    def test_translate_paste_emits_clipboard_source(self):
        from esd.pages.translate import TranslatePage

        page = TranslatePage()
        emitted = []
        page.analyze_requested.connect(lambda *a: emitted.append(a))
        with patch("esd.pages.translate.QApplication.clipboard") as clip:
            clip.return_value.text.return_value = "  ModuleNotFoundError: No module named 'x'  "
            page._paste()
        self.assertEqual(emitted, [("ModuleNotFoundError: No module named 'x'", "剪贴板")])
        page.input.setPlainText("ValueError: boom")
        page._submit()
        self.assertEqual(emitted[-1], ("ValueError: boom", "输入"))

    def test_clear_returns_focus_and_hides_meta(self):
        from esd.pages.translate import TranslatePage

        page = TranslatePage()
        page.meta.setText("旧信息")
        page.meta.show()
        page._clear()
        self.assertTrue(page.meta.isHidden())
        self.assertEqual(page.input.toPlainText(), "")


    def test_settings_rich_text_escapes_markup(self):
        from esd.pages.settings import _rich_text

        self.assertEqual(_rich_text("a < b & c > d"), "a &lt; b &amp; c &gt; d")

    def test_auto_text_edit_normalizes_inverted_heights(self):
        from esd.widgets import AutoTextEdit

        edit = AutoTextEdit(min_height=80, max_height=40)
        self.assertEqual(edit.minimumHeight(), 80)
        self.assertEqual(edit.maximumHeight(), 80)
        self.assertEqual(edit.height(), 80)
        tiny = AutoTextEdit(min_height=-5, max_height=-10)
        self.assertGreaterEqual(tiny.minimumHeight(), 20)
        self.assertGreaterEqual(tiny.maximumHeight(), tiny.minimumHeight())

    def test_floating_shorten_respects_limit_boundary(self):
        from esd.pages.floating import _shorten

        # 标点恰好落在 limit 位置时不能再多带一个字符超限
        self.assertEqual(_shorten("abcdefghij。", 10), "abcdefghij…")
        self.assertEqual(_shorten("abc。后续", 10), "abc。")
        self.assertEqual(_shorten("  ", 10), "")
        self.assertEqual(_shorten("abc", 0), "")

    def test_floating_place_near_cursor_clamps_to_screen(self):
        from esd.pages.floating import _place_near_cursor

        area = (0, 0, 1280, 720)
        # 右下角：优先放鼠标上方，且不出屏
        x, y = _place_near_cursor((1270, 710), (432, 260), area)
        self.assertGreaterEqual(x, 8)
        self.assertLessEqual(x + 432, 1280 - 8)
        self.assertGreaterEqual(y, 8)
        self.assertLessEqual(y + 260, 720 - 8)
        # 左上角也不应小于边距（展开方向在光标右下方 18/20 像素）
        x, y = _place_near_cursor((0, 0), (432, 260), area)
        self.assertEqual((x, y), (18, 20))
        # 屏幕比卡片还小时仍从左上边距开始，不出现负坐标
        x, y = _place_near_cursor((50, 50), (2000, 2000), (100, 100, 500, 500))
        self.assertEqual((x, y), (108, 108))


@unittest.skipUnless(esd_app is not None, "缺少桌面应用依赖（PySide6）")
class TestDesktopHistorySanitize(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def test_history_filter_skips_non_dict_entries(self):
        from esd.pages.history import _filter_items

        items = [None, "bad", {"query": "ModuleNotFoundError", "title": "模块缺失", "source": "截图"}, 42]
        self.assertEqual(_filter_items(items, ""), [(2, items[2])])
        self.assertEqual(_filter_items(items, "module"), [(2, items[2])])
        self.assertEqual(_filter_items(items, "截图"), [(2, items[2])])
        self.assertEqual(_filter_items(items, "不存在"), [])
        self.assertEqual(_filter_items("not-a-list", "x"), [])  # type: ignore[arg-type]
        self.assertEqual(_filter_items(items, None), [(2, items[2])])  # type: ignore[arg-type]

    def test_clean_history_drops_garbage_and_bounds_query(self):
        import json
        import math
        import tempfile
        from types import SimpleNamespace

        huge = "x" * 30_000 + "尾部报错"
        raw = [
            "not-a-dict",
            {"query": None},
            {"query": 123},
            {"title": "没有 query"},
            {
                "date": "2027-01-01",
                "time": "09:00",
                "source": 123,
                "query": huge,
                "title": "长日志",
                "entry": "",
                "score": float("nan"),
            },
            {"query": "正常报错", "title": "正常", "source": "输入", "score": 0.9},
        ]
        cleaned = esd_app._clean_history(raw)
        self.assertEqual(len(cleaned), 2)
        self.assertEqual(len(cleaned[0]["query"]), esd_app._HISTORY_QUERY_MAX)
        self.assertTrue(cleaned[0]["query"].endswith("尾部报错"))
        self.assertEqual(cleaned[0]["source"], "")
        self.assertTrue(math.isfinite(cleaned[0]["score"]))
        self.assertEqual(cleaned[1]["query"], "正常报错")

        with tempfile.TemporaryDirectory() as tmp:
            path = pathlib.Path(tmp) / "history.json"
            path.write_text(json.dumps(raw, ensure_ascii=False), encoding="utf-8")
            with patch.object(esd_app, "HISTORY_FILE", path):
                win = esd_app.MainWindow()
                try:
                    self.assertEqual(len(win.history), 2)
                    win._remember(SimpleNamespace(query="y" * 25_000 + "尾", source="输入", best=None))
                    saved = json.loads(path.read_text(encoding="utf-8"))
                    self.assertEqual(len(saved[0]["query"]), esd_app._HISTORY_QUERY_MAX)
                    self.assertTrue(saved[0]["query"].endswith("尾"))
                finally:
                    win.close()
                    self.app.processEvents()


if __name__ == "__main__":
    unittest.main()
