"""控制台画面捕获的纯逻辑与 cuowu 入口测试。"""

import io
import unittest
from contextlib import redirect_stdout
from unittest.mock import patch

from errsplain import console_capture as cc
from errsplain.cli import main


class TestExtractRecentText(unittest.TestCase):
    def test_keeps_recent_error_and_drops_prompt_tail(self):
        lines = [
            "PS C:\\repo> python bad.py",
            "Traceback (most recent call last):",
            '  File "bad.py", line 1',
            "ValueError: boom",
            "",
        ]
        text = cc.extract_recent_text(lines)
        self.assertIn("Traceback", text)
        self.assertIn("ValueError: boom", text)
        self.assertFalse(text.endswith("\n"))

    def test_ansi_removed_and_length_limited(self):
        text = cc.extract_recent_text(
            ["\x1b[31m错误\x1b[0m", "x" * 10000], max_chars=20
        )
        self.assertNotIn("\x1b", text)
        self.assertLessEqual(len(text), 20)

    def test_only_last_lines_are_kept(self):
        lines = [f"line-{i}" for i in range(100)]
        text = cc.extract_recent_text(lines, max_lines=5)
        self.assertEqual(text.splitlines(), [f"line-{i}" for i in range(95, 100)])

    def test_empty_input(self):
        self.assertEqual(cc.extract_recent_text([]), "")

    def test_trailing_blanks_dropped_kept_inline(self):
        text = cc.extract_recent_text(["error line", "", "   "])
        self.assertEqual(text, "error line")

    def test_truncation_keeps_tail(self):
        text = cc.extract_recent_text(["a" * 100, "b" * 100], max_chars=10)
        self.assertEqual(text, "b" * 10)

    def test_nul_bytes_from_console_buffer_are_removed(self):
        text = cc.extract_recent_text(["ValueError: boom\x00\x00", "next\x00"])
        self.assertEqual(text, "ValueError: boom\nnext")

    def test_non_positive_limits_return_empty(self):
        lines = ["error line", "another error"]
        for kwargs in (
            {"max_lines": 0},
            {"max_lines": -1},
            {"max_chars": 0},
            {"max_chars": -10},
        ):
            with self.subTest(kwargs=kwargs):
                self.assertEqual(cc.extract_recent_text(lines, **kwargs), "")


class TestWindowBounds(unittest.TestCase):
    def test_normal_window_unchanged(self):
        self.assertEqual(cc._visible_window_bounds(0, 0, 79, 24), (0, 0, 80, 25))

    def test_negative_origin_clamped_and_size_capped(self):
        left, top, width, height = cc._visible_window_bounds(-10, -5, 5000, 5000)
        self.assertEqual((left, top), (0, 0))
        self.assertEqual(width, cc._MAX_COLS)
        self.assertEqual(height, cc._MAX_ROWS)

    def test_degenerate_rect_never_negative(self):
        left, top, width, height = cc._visible_window_bounds(5, 10, 2, 3)
        self.assertEqual((left, top, width, height), (5, 10, 1, 0))


class TestCaptureScreen(unittest.TestCase):
    def test_non_windows_returns_empty(self):
        with patch("os.name", "posix"):
            self.assertEqual(cc.capture_screen_text(), "")

    def test_read_exception_returns_empty(self):
        with patch.object(cc, "_read_console_lines_windows", side_effect=RuntimeError("boom")):
            self.assertEqual(cc.capture_screen_text(), "")


class TestCuowuCommand(unittest.TestCase):
    def test_empty_screen_returns_one(self):
        buf = io.StringIO()
        with patch.object(cc, "capture_screen_text", return_value=""):
            with redirect_stdout(buf):
                rc = main(["cuowu"])
        self.assertEqual(rc, 1)
        self.assertIn("没有可读取的报错", buf.getvalue())

    def test_screen_text_opens_interactive(self):
        sample = "git push\nfatal: refusing to merge unrelated histories\nPS C:\\> cuowu"
        with patch.object(cc, "capture_screen_text", return_value=sample), patch(
            "errsplain.interactive.run_interactive", return_value=0
        ) as runner:
            rc = main(["cuowu"])
        self.assertEqual(rc, 0)
        self.assertIn("refusing to merge", runner.call_args.args[0])


if __name__ == "__main__":
    unittest.main()
