"""命令行参数边界测试。"""

import io
import unittest
from contextlib import redirect_stderr
from unittest.mock import patch

from errsplain.cli import Palette, _code_style, _read_query, build_parser
from errsplain.clipboard import ClipboardError
from errsplain.layout import disp_width, strip_ansi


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


class TestStaticInlineCode(unittest.TestCase):
    """静态输出（es "原文"）也要把 `命令` 渲染成行内代码，别把反引号漏出来。"""

    def test_plain_text_loses_backticks(self):
        out = _code_style("运行 `where python` 看位置", None)
        self.assertEqual(out, "运行 where python 看位置")
        self.assertNotIn("`", out)

    def test_color_mode_wraps_span_in_panel(self):
        p = Palette(enabled=True)
        out = _code_style("运行 `pip install` 安装", p)
        self.assertIn(p.panel, out)
        self.assertNotIn("`", out)
        self.assertIn("pip install", strip_ansi(out))
        # 行内代码左右各补一个空格，显示宽度只涨 2，不破坏对齐
        self.assertEqual(disp_width(out), disp_width("运行  pip install  安装"))

    def test_split_span_drops_marker_instead_of_leaking(self):
        p = Palette(enabled=True)
        out = _code_style("`python -m pip", p)  # 折行把一组反引号切开了
        self.assertNotIn("`", out)
        self.assertEqual(strip_ansi(out), "python -m pip")


if __name__ == "__main__":
    unittest.main()
