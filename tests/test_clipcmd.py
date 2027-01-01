"""clip / watch 命令测试。

真实剪贴板一律用 mock 顶掉——这套测试不读写系统剪贴板，跑完不留痕。
"""

import io
import unittest
from contextlib import redirect_stderr, redirect_stdout
from unittest.mock import patch

from errsplain import clipcmd
from errsplain.clipboard import ClipboardError


class TestHandleClipboardError(unittest.TestCase):
    def test_returns_two_and_reports_stderr(self):
        buf = io.StringIO()
        with redirect_stderr(buf):
            code = clipcmd._handle_clipboard_error(ClipboardError("没剪贴板"))
        self.assertEqual(code, 2)
        self.assertIn("剪贴板错误", buf.getvalue())
        self.assertIn("没剪贴板", buf.getvalue())


class TestDiagnoseText(unittest.TestCase):
    def test_returns_empty_when_diagnose_raises(self):
        with patch("errsplain.diagnose.diagnose", side_effect=RuntimeError("boom")):
            self.assertEqual(clipcmd._diagnose_text("anything"), "")

    def test_returns_rendered_text_when_ok(self):
        with patch("errsplain.diagnose.diagnose", return_value=[]), patch(
            "errsplain.diagnose.render", return_value="诊断结果"
        ):
            self.assertEqual(clipcmd._diagnose_text("x"), "诊断结果")


class TestTranslateClipboard(unittest.TestCase):
    def test_empty_clipboard_returns_one(self):
        out = io.StringIO()
        with patch("errsplain.clipcmd.clipboard.get_text", return_value="   "), redirect_stdout(out):
            code = clipcmd._translate_clipboard()
        self.assertEqual(code, 1)
        self.assertIn("空", out.getvalue())

    def test_plain_text_skipped(self):
        out = io.StringIO()
        with patch("errsplain.clipcmd.clipboard.get_text", return_value="hello world"), patch(
            "errsplain.clipcmd.clipboard.looks_like_error", return_value=False
        ), redirect_stdout(out):
            code = clipcmd._translate_clipboard()
        self.assertEqual(code, 1)
        self.assertIn("不像报错", out.getvalue())

    def test_no_match_returns_one(self):
        out = io.StringIO()
        with patch("errsplain.clipcmd.clipboard.get_text", return_value="SyntaxError: boom"), patch(
            "errsplain.clipcmd.clipboard.looks_like_error", return_value=True
        ), patch("errsplain.clipcmd.clipboard.translate", return_value=None), redirect_stdout(out):
            code = clipcmd._translate_clipboard()
        self.assertEqual(code, 1)
        self.assertIn("没有匹配", out.getvalue())

    def test_success_writes_back(self):
        out = io.StringIO()
        with patch("errsplain.clipcmd.clipboard.get_text", return_value="SyntaxError: boom"), patch(
            "errsplain.clipcmd.clipboard.looks_like_error", return_value=True
        ), patch("errsplain.clipcmd.clipboard.translate", return_value="翻译结果"), patch(
            "errsplain.clipcmd.clipboard.set_text"
        ) as set_text, redirect_stdout(out):
            code = clipcmd._translate_clipboard()
        self.assertEqual(code, 0)
        set_text.assert_called_once_with("翻译结果")
        self.assertIn("翻译结果", out.getvalue())

    def test_no_write_leaves_clipboard_alone(self):
        with patch("errsplain.clipcmd.clipboard.get_text", return_value="SyntaxError: boom"), patch(
            "errsplain.clipcmd.clipboard.looks_like_error", return_value=True
        ), patch("errsplain.clipcmd.clipboard.translate", return_value="翻译结果"), patch(
            "errsplain.clipcmd.clipboard.set_text"
        ) as set_text, redirect_stdout(io.StringIO()):
            code = clipcmd._translate_clipboard(write_back=False)
        self.assertEqual(code, 0)
        set_text.assert_not_called()

    def test_quiet_prints_nothing_on_miss(self):
        out = io.StringIO()
        with patch("errsplain.clipcmd.clipboard.get_text", return_value=""), redirect_stdout(out):
            code = clipcmd._translate_clipboard(quiet=True)
        self.assertEqual(code, 1)
        self.assertEqual(out.getvalue(), "")

    def test_with_diagnose_appended(self):
        out = io.StringIO()
        with patch("errsplain.clipcmd.clipboard.get_text", return_value="SyntaxError: boom"), patch(
            "errsplain.clipcmd.clipboard.looks_like_error", return_value=True
        ), patch("errsplain.clipcmd.clipboard.translate", return_value="翻译结果"), patch(
            "errsplain.clipcmd._diagnose_text", return_value="诊断补充"
        ), patch("errsplain.clipcmd.clipboard.set_text"), redirect_stdout(out):
            code = clipcmd._translate_clipboard(with_diagnose=True)
        self.assertEqual(code, 0)
        self.assertIn("翻译结果", out.getvalue())
        self.assertIn("诊断补充", out.getvalue())

    def test_clipboard_error_returns_two(self):
        with patch("errsplain.clipcmd.clipboard.get_text", side_effect=ClipboardError("x")), redirect_stderr(
            io.StringIO()
        ):
            self.assertEqual(clipcmd._translate_clipboard(), 2)

    def test_write_back_error_returns_two(self):
        with patch("errsplain.clipcmd.clipboard.get_text", return_value="SyntaxError: boom"), patch(
            "errsplain.clipcmd.clipboard.looks_like_error", return_value=True
        ), patch("errsplain.clipcmd.clipboard.translate", return_value="翻译结果"), patch(
            "errsplain.clipcmd.clipboard.set_text", side_effect=ClipboardError("只读")
        ), redirect_stderr(io.StringIO()):
            self.assertEqual(clipcmd._translate_clipboard(), 2)


class TestForceMode(unittest.TestCase):
    def test_force_skips_looks_like_error(self):
        """--force 下，即使内容看着不像报错也要翻译。"""
        with patch("errsplain.clipcmd.clipboard.get_text", return_value="随便一段话"), patch(
            "errsplain.clipcmd.clipboard.looks_like_error"
        ) as looks, patch(
            "errsplain.clipcmd.clipboard.translate", return_value="翻译结果"
        ), patch(
            "errsplain.clipcmd.clipboard.set_text"
        ), redirect_stdout(
            io.StringIO()
        ):
            code = clipcmd.handle_clip_command(["--force"])
        self.assertEqual(code, 0)
        looks.assert_not_called()

    def test_force_without_any_match_returns_one(self):
        out = io.StringIO()
        with patch("errsplain.clipcmd.clipboard.get_text", return_value="随便一段话"), patch(
            "errsplain.clipcmd.clipboard.translate", return_value=None
        ), redirect_stdout(out):
            code = clipcmd.handle_clip_command(["--force"])
        self.assertEqual(code, 1)
        self.assertIn("没有匹配", out.getvalue())

    def test_force_no_write_leaves_clipboard(self):
        with patch("errsplain.clipcmd.clipboard.get_text", return_value="随便"), patch(
            "errsplain.clipcmd.clipboard.translate", return_value="结果"
        ), patch("errsplain.clipcmd.clipboard.set_text") as set_text, redirect_stdout(io.StringIO()):
            code = clipcmd.handle_clip_command(["--force", "--no-write"])
        self.assertEqual(code, 0)
        set_text.assert_not_called()

    def test_force_write_back_error_returns_two(self):
        with patch("errsplain.clipcmd.clipboard.get_text", return_value="随便"), patch(
            "errsplain.clipcmd.clipboard.translate", return_value="结果"
        ), patch(
            "errsplain.clipcmd.clipboard.set_text", side_effect=ClipboardError("只读")
        ), redirect_stderr(io.StringIO()):
            self.assertEqual(clipcmd.handle_clip_command(["--force"]), 2)

    def test_force_empty_clipboard_message_consistent(self):
        out = io.StringIO()
        with patch("errsplain.clipcmd.clipboard.get_text", return_value="   "), \
                patch("errsplain.clipcmd.clipboard.looks_like_error") as looks, \
                redirect_stdout(out):
            code = clipcmd.handle_clip_command(["--force"])
        self.assertEqual(code, 1)
        self.assertIn("剪贴板是空的", out.getvalue())
        looks.assert_not_called()


class TestWatchArguments(unittest.TestCase):
    def test_interval_below_minimum_rejected(self):
        err = io.StringIO()
        with redirect_stderr(err):
            code = clipcmd.handle_watch_command(["--interval", "0.1"])
        self.assertEqual(code, 2)
        self.assertIn("0.2", err.getvalue())

    def test_non_finite_interval_rejected(self):
        for raw in ("nan", "inf"):
            with self.subTest(raw=raw):
                with redirect_stderr(io.StringIO()):
                    self.assertEqual(clipcmd.handle_watch_command(["--interval", raw]), 2)

    def test_non_windows_rejected(self):
        with patch.object(clipcmd.clipboard, "IS_WINDOWS", False), redirect_stderr(io.StringIO()):
            self.assertEqual(clipcmd.handle_watch_command([]), 2)

    def test_once_translates_current_clipboard_and_exits(self):
        out = io.StringIO()
        with patch.object(clipcmd.clipboard, "IS_WINDOWS", True), patch(
            "errsplain.clipcmd.clipboard.get_text", return_value="ImportError: bad"
        ), patch(
            "errsplain.clipcmd.clipboard.looks_like_error", return_value=True
        ), patch(
            "errsplain.clipcmd.clipboard.translate", return_value="中文解释"
        ), patch("errsplain.clipcmd.clipboard.set_text") as set_text, redirect_stdout(out):
            code = clipcmd.handle_watch_command(["--once"])
        self.assertEqual(code, 0)
        set_text.assert_called_once_with("中文解释")
        self.assertIn("中文解释", out.getvalue())


class TestWatchTick(unittest.TestCase):
    def test_same_clipboard_content_skips_retranslate(self):
        with patch(
            "errsplain.clipcmd.clipboard.get_text", return_value="ImportError: bad"
        ), patch(
            "errsplain.clipcmd.clipboard.looks_like_error", return_value=True
        ) as looks, patch("errsplain.clipcmd.clipboard.translate", return_value="解释"):
            first = clipcmd._watch_tick(None, diagnose=False, no_notify=True, no_write=True)
            second = clipcmd._watch_tick(first, diagnose=False, no_notify=True, no_write=True)
        self.assertEqual(first, second)
        looks.assert_called_once()

    def test_notify_failure_does_not_stop_processing(self):
        err = io.StringIO()
        with patch(
            "errsplain.clipcmd.clipboard.get_text", return_value="ImportError: bad"
        ), patch(
            "errsplain.clipcmd.clipboard.looks_like_error", return_value=True
        ), patch(
            "errsplain.clipcmd.clipboard.translate", return_value="解释"
        ), patch(
            "errsplain.clipcmd.clipboard.notify", side_effect=RuntimeError("通知不可用")
        ), patch("errsplain.clipcmd.clipboard.set_text") as set_text, redirect_stdout(
            io.StringIO()
        ), redirect_stderr(err):
            new_hash = clipcmd._watch_tick(None, diagnose=False, no_notify=False, no_write=False)
        set_text.assert_called_once_with("解释")
        self.assertIsNotNone(new_hash)
        self.assertIn("通知发送失败", err.getvalue())

    def test_unexpected_error_is_contained(self):
        err = io.StringIO()
        with patch(
            "errsplain.clipcmd.clipboard.get_text", return_value="ImportError: bad"
        ), patch(
            "errsplain.clipcmd.clipboard.looks_like_error",
            side_effect=RuntimeError("boom"),
        ), redirect_stderr(err):
            result = clipcmd._watch_tick("old", diagnose=False, no_notify=True, no_write=True)
        self.assertEqual(result, "old")
        self.assertIn("本轮检查出错", err.getvalue())


if __name__ == "__main__":
    unittest.main()
