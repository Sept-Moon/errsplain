"""命令行参数边界测试。"""

import io
import json
import os
import unittest
from contextlib import redirect_stderr, redirect_stdout
from unittest.mock import patch

from errsplain.cli import (
    Palette,
    _code_style,
    _footer_hint,
    _read_query,
    build_parser,
    main,
)
from errsplain.clipboard import ClipboardError
from errsplain.layout import disp_width, strip_ansi


class TestStyleArgument(unittest.TestCase):
    def test_invalid_env_style_is_rejected(self):
        with patch.dict(os.environ, {"ERRSPLAIN_STYLE": "zzz"}):
            err = io.StringIO()
            with redirect_stderr(err), self.assertRaises(SystemExit) as cm:
                build_parser().parse_args(["Error: boom"])
        self.assertEqual(cm.exception.code, 2)
        self.assertIn("--style", err.getvalue())

    def test_env_style_normalized(self):
        with patch.dict(os.environ, {"ERRSPLAIN_STYLE": " C "}):
            args = build_parser().parse_args(["Error: boom"])
        self.assertEqual(args.style, "c")

    def test_cli_style_normalized(self):
        args = build_parser().parse_args(["--style", "A", "Error: boom"])
        self.assertEqual(args.style, "a")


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

    def test_piped_stdin_read_without_clipboard(self):
        """非终端（管道/重定向）裸跑时回退读 stdin，不碰剪贴板。"""
        args = build_parser().parse_args([])
        with patch("errsplain.cli.get_text", side_effect=AssertionError("不该读剪贴板")), patch(
            "sys.stdin.isatty", return_value=False
        ), patch("sys.stdin.read", return_value="piped boom"):
            self.assertEqual(_read_query(args), "piped boom")

    def test_piped_empty_stdin_returns_empty(self):
        """stdin 读到 EOF 且为空时返回空串，由 main 打印用法。"""
        args = build_parser().parse_args([])
        with patch("errsplain.cli.get_text", side_effect=AssertionError("不该读剪贴板")), patch(
            "sys.stdin.isatty", return_value=False
        ), patch("sys.stdin.read", return_value=""):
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


class TestStaticEditorLayout(unittest.TestCase):
    """默认版式（b）与交互界面同一套语言：左栏标签 + 编号步骤，不用区块标题。"""

    QUERY = "ModuleNotFoundError: No module named 'requests'"

    def _render(self, *, full=False, enabled=True, width=100):
        from errsplain.cli import _render_b
        from errsplain.database import load_entries
        from errsplain.matcher import match

        results = match(self.QUERY, load_entries())
        with patch("shutil.get_terminal_size", return_value=os.terminal_size((width, 40))):
            return _render_b(
                results[0], Palette(enabled=enabled), index=None, full=full, show_meta=True
            )

    def test_labels_replace_block_headers(self):
        out = strip_ansi(self._render())
        self.assertIn("含义", out)
        self.assertIn("修复", out)
        self.assertIn("注意", out)
        for old in ("意思", "修法", "提示  "):
            self.assertNotIn(old, out)

    def test_steps_are_numbered(self):
        out = strip_ansi(self._render())
        self.assertIn("01", out)
        self.assertIn("02", out)

    def test_full_shows_causes_and_all_fixes(self):
        out = strip_ansi(self._render(full=True))
        self.assertIn("原因", out)
        self.assertNotIn("--full 展开", out)

    def test_collapsed_hint_points_to_full(self):
        self.assertIn("--full 展开", strip_ansi(self._render()))

    def test_lines_never_exceed_terminal_width(self):
        for width in (56, 80, 120):
            for full in (False, True):
                out = self._render(full=full, width=width)
                for line in out.splitlines():
                    self.assertLessEqual(disp_width(line), width, f"{width} 列时超宽：{line!r}")

    def test_no_ansi_when_disabled(self):
        out = self._render(enabled=False)
        self.assertNotIn("\033[", out)
        self.assertNotIn("`", out)


class TestDiscoveryHints(unittest.TestCase):
    """静态输出末尾要告诉用户还能翻页看、还能现场诊断，否则这些功能没人知道。"""

    def test_footer_points_to_interactive_and_diagnose(self):
        text = _footer_hint(Palette(enabled=False), diagnosed=False)
        self.assertIn("-i", text)
        self.assertIn("--diagnose", text)

    def test_footer_drops_diagnose_when_already_used(self):
        text = _footer_hint(Palette(enabled=False), diagnosed=True)
        self.assertIn("-i", text)
        self.assertNotIn("--diagnose", text)


class TestFileInputEdgeCases(unittest.TestCase):
    def test_file_dash_reads_stdin(self):
        args = build_parser().parse_args(["--file", "-"])
        with patch("sys.stdin.read", return_value="ModuleNotFoundError: boom"):
            self.assertEqual(_read_query(args), "ModuleNotFoundError: boom")

    def test_file_nul_path_reports_clean_error(self):
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            code = main(["--file", "bad\0name.log"])
        self.assertEqual(code, 2)
        self.assertIn("读取报错文件失败", err.getvalue())
        self.assertNotIn("Traceback", err.getvalue())


class TestHookConflictValidation(unittest.TestCase):
    """--hook 配 JSON/交互/列表等模式时行为未定义，应明确报错退出 2。"""

    def test_hook_rejects_conflicting_flags(self):
        for extra in (
            ["--json"],
            ["--interactive"],
            ["--list"],
            ["--stats"],
            ["--validate"],
            ["--diagnose"],
        ):
            with self.subTest(extra=extra):
                out, err = io.StringIO(), io.StringIO()
                with redirect_stdout(out), redirect_stderr(err):
                    code = main(["--hook", *extra, "Error: boom"])
                self.assertEqual(code, 2)
                self.assertIn("--hook", err.getvalue())
                self.assertEqual(out.getvalue(), "")


class TestMachineReadableIntrospection(unittest.TestCase):
    """--stats / --validate 配 --json 时应输出合法 JSON，而不是忽略 --json。"""

    def _run_json(self, argv):
        out = io.StringIO()
        with redirect_stdout(out), redirect_stderr(io.StringIO()):
            code = main(argv)
        self.assertEqual(code, 0)
        return json.loads(out.getvalue())

    def test_validate_json(self):
        payload = self._run_json(["--validate", "--json"])
        self.assertTrue(payload["ok"])
        self.assertGreater(payload["entries"], 2000)
        self.assertGreater(payload["categories"], 100)

    def test_stats_json(self):
        payload = self._run_json(["--stats", "--json"])
        self.assertIsInstance(payload["categories"], dict)
        self.assertEqual(payload["entries"], sum(payload["categories"].values()))
        self.assertIn("python", payload["categories"])

    def test_stats_json_filtered_by_category(self):
        payload = self._run_json(["--stats", "--json", "--category", "python"])
        self.assertEqual(list(payload["categories"]), ["python"])
        self.assertGreater(payload["entries"], 0)
        self.assertEqual(payload["entries"], payload["categories"]["python"])

    def test_stats_with_unknown_category_errors(self):
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            code = main(["--stats", "--category", "根本没有"])
        self.assertEqual(code, 2)
        self.assertIn("没有", err.getvalue())
        self.assertEqual(out.getvalue(), "")


class TestCategoryNameValidation(unittest.TestCase):
    """分类名打错时要说清是分类名错了，而不是「没找到匹配的词条」。

    不校验的话，`-c pyhon` 会走完整条匹配流程，最后打印"没找到匹配的词条"，
    用户会以为词库没收录，白白怀疑工具，也看不出自己只是拼错了。
    """

    def _run(self, argv):
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            code = main(argv)
        return code, out.getvalue(), err.getvalue()

    def test_unknown_category_exits_with_error(self):
        code, out, err = self._run(["-c", "pyhon", "ModuleNotFoundError: No module named x"])
        self.assertEqual(code, 2)
        self.assertIn("pyhon", err)
        self.assertIn("这个分类", err)
        # 不该再落到"没找到匹配的词条"上
        self.assertNotIn("没找到匹配的词条", out)

    def test_unknown_category_suggests_close_names(self):
        _, _, err = self._run(["-c", "pyhon", "ModuleNotFoundError: No module named x"])
        self.assertIn("python", err)

    def test_unknown_category_points_to_stats(self):
        _, _, err = self._run(["-c", "根本没有", "boom"])
        self.assertIn("--stats", err)

    def test_valid_category_still_matches(self):
        code, out, _ = self._run(["-c", "python", "ModuleNotFoundError: No module named 'requests'"])
        self.assertEqual(code, 0)
        self.assertIn("python", out.lower())

    def test_category_is_case_insensitive(self):
        code, _, _ = self._run(["-c", "PYTHON", "ModuleNotFoundError: No module named 'requests'"])
        self.assertEqual(code, 0)

    def test_list_filters_by_category(self):
        """--list 的提示语一直写着「用 --category 过滤」，那就必须真的过滤。"""
        _, 全部, _ = self._run(["--list"])
        code, 过滤后, _ = self._run(["--list", "-c", "python"])
        self.assertEqual(code, 0)
        self.assertIn("分类 python 下共", 过滤后)
        self.assertLess(len(过滤后.splitlines()), len(全部.splitlines()))

    def test_list_without_category_lists_everything(self):
        code, 全部, _ = self._run(["--list"])
        self.assertEqual(code, 0)
        self.assertIn("共 ", 全部)
        self.assertNotIn("分类 python 下共", 全部)

    def test_list_with_unknown_category_also_warns(self):
        code, _, err = self._run(["--list", "-c", "根本没有这个分类"])
        self.assertEqual(code, 2)
        self.assertIn("这个分类", err)


class TestNoMatchFallback(unittest.TestCase):
    """一条都没认出来时，要先给最接近的参考，再给改法建议。"""

    def _run(self, argv):
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            code = main(argv)
        return code, out.getvalue(), err.getvalue()

    def test_no_match_lists_weak_candidates(self):
        code, out, _ = self._run(["构建脚本报了个奇怪的错误"])
        self.assertEqual(code, 1)
        self.assertIn("没找到匹配的词条", out)
        self.assertIn("仅供参考", out)
        self.assertIn("jenkins-build-failed", out)

    def test_no_match_keeps_actionable_tips(self):
        _, out, _ = self._run(["构建脚本报了个奇怪的错误"])
        self.assertIn("--list", out)
        self.assertIn("CONTRIBUTING.md", out)

    def test_pure_noise_query_still_only_tips(self):
        # 完全无关的输入不该硬凑候选，只留提示。
        _, out, _ = self._run(["zzzqqq nothinghere"])
        self.assertIn("没找到匹配的词条", out)
        self.assertNotIn("仅供参考", out)

    def test_render_without_suggestions_has_no_hint_block(self):
        from errsplain.cli import _render_no_match

        text = _render_no_match(Palette(enabled=False))
        self.assertIn("没找到匹配的词条", text)
        self.assertNotIn("仅供参考", text)

    def test_duplicate_stdin_sources_rejected(self):
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            code = main(["--file", "-", "--stdin"])
        self.assertEqual(code, 2)
        self.assertIn("标准输入", err.getvalue())

    def test_multiline_diagnose_uses_original_query(self):
        from unittest.mock import patch

        from errsplain import cli

        calls = []
        full = "2027-01-01 INFO 普通日志行\nModuleNotFoundError: No module named 'flask'"
        with patch.object(cli, "_run_diagnosis", side_effect=lambda q: calls.append(q) or []):
            out, err = io.StringIO(), io.StringIO()
            with redirect_stdout(out), redirect_stderr(err):
                code = main([full, "--diagnose", "--no-color"])
        self.assertIn(code, (0, 1))
        self.assertEqual(calls, [full])

    def test_help_lists_subcommands_and_diagnose_example(self):
        from errsplain.cli import build_parser

        help_text = build_parser().format_help()
        for token in ("--diagnose", "hook install", "clip", "watch", "diagnose", "cuowu"):
            self.assertIn(token, help_text, token)

    def test_term_width_falls_back_when_terminal_size_unavailable(self):
        from errsplain import cli

        with patch.object(cli.shutil, "get_terminal_size", side_effect=OSError("no tty")):
            self.assertEqual(cli._term_width(), 100)
        with patch.object(
            cli.shutil, "get_terminal_size", return_value=type("S", (), {"columns": 10})()
        ):
            self.assertEqual(cli._term_width(), 46)


if __name__ == "__main__":
    unittest.main()
