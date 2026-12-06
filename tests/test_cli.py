"""命令行参数边界测试。"""

import io
import unittest
from contextlib import redirect_stderr
from unittest.mock import patch

from errsplain.cli import _read_query, build_parser
from errsplain.clipboard import ClipboardError


class TestThresholdArgument(unittest.TestCase):
    def test_threshold_rejects_invalid_numbers(self):
        for value in ("nan", "inf", "-inf", "-0.01", "1.01"):
            with self.subTest(value=value):
                with redirect_stderr(io.StringIO()), self.assertRaises(SystemExit) as cm:
                    build_parser().parse_args([f"--threshold={value}", "error"])
                self.assertEqual(cm.exception.code, 2)

    def test_threshold_accepts_bounds(self):
        for raw, expected in (("0", 0.0), ("0.22", 0.22), ("1", 1.0)):
            with self.subTest(raw=raw):
                args = build_parser().parse_args(["--threshold", raw, "error"])
                self.assertEqual(args.threshold, expected)


class TestClipArgument(unittest.TestCase):
    def test_clip_flag_parsed(self):
        args = build_parser().parse_args(["--clip", "--interactive"])
        self.assertTrue(args.clip)

    def test_clip_reads_text_from_clipboard(self):
        args = build_parser().parse_args(["--clip"])
        with patch("errsplain.cli.get_text", return_value="ModuleNotFoundError: boom"):
            self.assertEqual(_read_query(args), "ModuleNotFoundError: boom")


class TestBareRunReadsClipboard(unittest.TestCase):
    """裸跑不该卡在 stdin 上等粘贴：没给输入就去读剪贴板。"""

    def test_bare_run_uses_clipboard(self):
        args = build_parser().parse_args([])
        with patch("errsplain.cli.get_text", return_value="  port 8080 already in use  "), patch(
            "sys.stdin.isatty", return_value=True
        ):
            self.assertEqual(_read_query(args), "port 8080 already in use")

    def test_bare_run_empty_clipboard_returns_empty(self):
        args = build_parser().parse_args([])
        with patch("errsplain.cli.get_text", return_value="   "), patch(
            "sys.stdin.isatty", return_value=True
        ):
            self.assertEqual(_read_query(args), "")

    def test_bare_run_clipboard_error_is_swallowed(self):
        """剪贴板不可用时返回空串，由 main 打印用法，而不是抛栈。"""
        args = build_parser().parse_args([])
        with patch("errsplain.cli.get_text", side_effect=ClipboardError("无剪贴板")), patch(
            "sys.stdin.isatty", return_value=True
        ):
            self.assertEqual(_read_query(args), "")

    def test_piped_stdin_does_not_touch_clipboard(self):
        args = build_parser().parse_args([])
        with patch("errsplain.cli.get_text", side_effect=AssertionError("不该读剪贴板")), patch(
            "sys.stdin.isatty", return_value=False
        ):
            self.assertEqual(_read_query(args), "")

    def test_explicit_argument_still_wins(self):
        args = build_parser().parse_args(["fatal: not a git repository"])
        with patch("errsplain.cli.get_text", side_effect=AssertionError("不该读剪贴板")), patch(
            "sys.stdin.isatty", return_value=True
        ):
            self.assertEqual(_read_query(args), "fatal: not a git repository")


if __name__ == "__main__":
    unittest.main()
