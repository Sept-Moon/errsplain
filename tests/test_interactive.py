"""交互式终端浏览器测试；不读写真实终端。"""

import io
import unittest
from contextlib import redirect_stderr, redirect_stdout
from unittest.mock import patch

from errsplain.cli import Palette, build_parser, main
from errsplain.diagnose import Finding
from errsplain.interactive import (
    DETAIL,
    DIAGNOSIS,
    HELP,
    LIST,
    BrowserState,
    _inline_code,
    _PAGE_ACTIONS,
    apply_key,
    render_frame,
    run_interactive,
)
from errsplain.layout import disp_width, protect_code, strip_ansi, wrap
from errsplain.matcher import Match
from errsplain.models import Entry


def _entry(entry_id: str, title: str) -> Entry:
    return Entry(
        id=entry_id,
        category="python",
        title=title,
        patterns=("demo error",),
        meaning="这是用中文写的一句人话解释。",
        causes=("第一个常见原因", "第二个常见原因"),
        fixes=(
            "python -m pip install demo",
            "python -c 'import sys; print(sys.executable)'",
            "检查虚拟环境是否已经激活",
        ),
        note="这是需要特别注意的一点。",
    )


class TestPaging(unittest.TestCase):
    def setUp(self):
        self.results = [
            Match(_entry("python-demo-one", "第一个错误解释"), 0.90, ()),
            Match(_entry("python-demo-two", "第二个错误解释"), 0.60, ()),
        ]
        self.palette = Palette(False)

    def test_list_page_shows_candidates_only(self):
        frame = render_frame(BrowserState(self.results), self.palette, width=90, height=30)
        self.assertIn("第一个错误解释", frame)
        self.assertIn("第二个错误解释", frame)
        self.assertIn("候选列表", frame)
        # 列表页只列候选，不展开正文
        self.assertNotIn("python -m pip install demo", frame)
        self.assertIn("Enter", frame)

    def test_enter_opens_detail_and_esc_returns(self):
        state = BrowserState(self.results)
        self.assertEqual(state.page, LIST)
        apply_key(state, "enter")
        self.assertEqual(state.page, DETAIL)
        frame = render_frame(state, self.palette, width=90, height=40)
        self.assertIn("这是用中文写的一句人话解释", frame)
        self.assertIn("检查虚拟环境是否已经激活", frame)
        self.assertIn("这是需要特别注意的一点", frame)
        # 默认不铺开原因，压住篇幅
        self.assertNotIn("第一个常见原因", frame)
        apply_key(state, "e")
        self.assertTrue(state.deep)
        self.assertIn("第一个常见原因", render_frame(state, self.palette, width=90, height=40))
        apply_key(state, "esc")
        self.assertEqual(state.page, LIST)

    def test_detail_enter_moves_to_next_entry(self):
        state = BrowserState(self.results)
        apply_key(state, "enter")
        apply_key(state, "enter")
        self.assertEqual(state.page, DETAIL)
        self.assertEqual(state.selected, 1)
        self.assertIn("第二个错误解释", render_frame(state, self.palette))

    def test_list_selection_wraps(self):
        state = BrowserState(self.results)
        apply_key(state, "up")
        self.assertEqual(state.selected, 1)
        apply_key(state, "down")
        self.assertEqual(state.selected, 0)

    def test_diagnosis_page_from_list_and_back(self):
        state = BrowserState(self.results)
        apply_key(state, "d")
        self.assertEqual(state.page, DIAGNOSIS)
        self.assertTrue(state.diagnosis_loading)
        state.findings = [Finding("模块 demo", "没有安装", "安装 demo", ok=False)]
        state.diagnosis_loading = False
        state.diagnosis_loaded = True
        frame = render_frame(state, self.palette, width=90, height=30)
        self.assertIn("模块 demo", frame)
        self.assertIn("安装 demo", frame)
        apply_key(state, "esc")
        self.assertEqual(state.page, LIST)

    def test_help_overlay_returns_to_list(self):
        state = BrowserState(self.results)
        apply_key(state, "?")
        self.assertEqual(state.page, HELP)
        self.assertIn("页面与按键", render_frame(state, self.palette))
        apply_key(state, "enter")
        self.assertEqual(state.page, LIST)

    def test_quit_from_list_and_detail(self):
        state = BrowserState(self.results)
        self.assertEqual(apply_key(state, "q"), "quit")
        apply_key(state, "enter")
        self.assertEqual(apply_key(state, "q"), "quit")
        state2 = BrowserState(self.results)
        self.assertEqual(apply_key(state2, "esc"), "quit")

    def test_ctrl_c_quits_from_every_page(self):
        for page in (LIST, DETAIL, DIAGNOSIS, HELP):
            with self.subTest(page=page):
                state = BrowserState(self.results, page=page)
                self.assertEqual(apply_key(state, "\x03"), "quit")
                self.assertEqual(apply_key(state, "ctrl+c"), "quit")

    def test_posix_keyboard_maps_ctrl_c(self):
        from errsplain.interactive import Keyboard

        kb = Keyboard()
        kb._fd = 0
        with patch("errsplain.interactive.os.read", return_value=b"\x03"):
            self.assertEqual(kb._read_posix(), "ctrl+c")

    def test_page_switch_resets_scroll(self):
        state = BrowserState(self.results, page=DETAIL)
        apply_key(state, "end")
        render_frame(state, self.palette, width=70, height=12)
        self.assertGreater(state.scroll, 0)
        apply_key(state, "esc")
        self.assertEqual(state.scroll, 0)

    def test_ansi_frame_stays_within_width(self):
        for page in (LIST, DETAIL, DIAGNOSIS, HELP):
            state = BrowserState(self.results, page=page)
            frame = render_frame(state, Palette(True), width=60, height=20)
            for line in frame.splitlines():
                self.assertLessEqual(disp_width(strip_ansi(line)), 60)


class TestDiscoveryHints(unittest.TestCase):
    """? 能打开帮助页，底部键帽就必须写出这一项，否则没人发现。"""

    def setUp(self):
        self.results = [Match(_entry("python-demo-one", "第一个错误解释"), 0.90, ())]

    def test_help_key_is_advertised(self):
        for page in (LIST, DETAIL, DIAGNOSIS):
            keys = [key for key, _ in _PAGE_ACTIONS[page]]
            self.assertIn("?", keys, f"{page} 页没提示 ? 帮助")

    def test_frame_footer_fits_with_help_key(self):
        state = BrowserState(self.results, page=DETAIL)
        frame = render_frame(state, Palette(True), width=70, height=16)
        self.assertIn("?", strip_ansi(frame.splitlines()[-1]))

    def test_help_page_has_no_bogus_page_number(self):
        """帮助页是附加页，不能显示成 04 / 03。"""
        state = BrowserState(self.results, page=HELP)
        frame = strip_ansi(render_frame(state, Palette(True), width=70, height=20))
        self.assertNotIn("04 / 03", frame)
        self.assertIn("帮助", frame)


class TestInlineCode(unittest.TestCase):
    def test_plain_output_removes_markers(self):
        self.assertEqual(_inline_code("运行 `python -m pip` 安装", Palette(False)), "运行 python -m pip 安装")

    def test_color_output_keeps_code_readable(self):
        rendered = _inline_code("运行 `python -m pip` 安装", Palette(True))
        self.assertIn("48;5;235", rendered)
        self.assertEqual(strip_ansi(rendered), "运行  python -m pip  安装")

    def test_unmatched_marker_never_leaks(self):
        """一段命令被折行劈开时反引号成了奇数个：宁可退化成纯文本，也不能漏出标记。"""
        self.assertEqual(_inline_code("一个 ` 符号", Palette(True)), "一个  符号")

    def test_protected_code_is_not_broken_by_wrapping(self):
        """`source venv/bin/activate` 这种带空格的命令要整段落到一行，不被劈开。"""
        text = "激活虚拟环境后重新安装并运行：Windows 用 `venv\\Scripts\\activate`，macOS / Linux 用 `source venv/bin/activate`"
        lines = wrap(protect_code(text), 60)
        joined = [_inline_code(line, Palette(True)) for line in lines]
        for line in joined:
            self.assertNotIn("`", strip_ansi(line))
        self.assertTrue(
            any("source venv/bin/activate" in strip_ansi(line) for line in joined),
            [strip_ansi(line) for line in joined],
        )


class TestDiagnosisMultilineValue(unittest.TestCase):
    """诊断值里带换行时必须拍平：内嵌的 \\n 会把补过空格的整行撑破，
    真实终端里表现为边框错位、框里冒出多余的竖线。"""

    def _state(self) -> BrowserState:
        state = BrowserState(
            [Match(_entry("python-demo", "Demo"), 1.0, ())], page=DIAGNOSIS
        )
        state.findings = [
            Finding(
                title="当前 Python",
                value="/usr/bin/python3.14\n版本 3.14.7（可能是系统/全局 Python）",
                hint="",
                ok=True,
            )
        ]
        return state

    def test_newlines_are_collapsed(self):
        frame = render_frame(self._state(), Palette(False), width=80, height=20)
        self.assertNotIn("python3.14\n", frame)
        self.assertIn("版本 3.14.7", frame)

    def test_no_value_creates_an_embedded_line_break(self):
        frame = render_frame(self._state(), Palette(False), width=80, height=20)
        for line in frame.splitlines():
            self.assertLessEqual(disp_width(line), 80, msg=repr(line))
            self.assertNotIn("python3.14\n", line)


class TestInteractiveCli(unittest.TestCase):
    def test_parser_accepts_short_option(self):
        args = build_parser().parse_args(["-i", "demo error"])
        self.assertTrue(args.interactive)

    def test_non_tty_is_rejected(self):
        stderr = io.StringIO()
        with patch("sys.stdin.isatty", return_value=False), redirect_stderr(stderr):
            rc = run_interactive(
                "demo",
                [Match(_entry("python-demo", "Demo"), 1.0, ())],
                Palette(False),
                diagnosis_loader=lambda query: [],
            )
        self.assertEqual(rc, 2)
        self.assertIn("真实终端", stderr.getvalue())

    def test_json_conflict_is_rejected(self):
        stderr = io.StringIO()
        with redirect_stderr(stderr):
            rc = main(["--interactive", "--json", "ModuleNotFoundError"])
        self.assertEqual(rc, 2)
        self.assertIn("不能", stderr.getvalue())


class TestWeakCandidates(unittest.TestCase):
    """没命中时进来的是弱候选：列表页必须写明仅供参考，不能装成结论。"""

    def _results(self):
        return [Match(_entry("python-demo-one", "第一个错误解释"), 0.18, ())]

    def test_list_header_marks_weak(self):
        frame = render_frame(
            BrowserState(self._results(), weak=True), Palette(False), width=90, height=30
        )
        self.assertIn("仅供参考", frame)
        self.assertNotIn("候选列表", frame)

    def test_normal_list_header_unchanged(self):
        frame = render_frame(BrowserState(self._results()), Palette(False), width=90, height=30)
        self.assertIn("候选列表", frame)
        self.assertNotIn("仅供参考", frame)

    def test_cli_browses_weak_candidates_on_miss(self):
        """交互模式下没命中：有弱候选就进浏览器，而不是直接打印「没找到」退出。"""
        弱候选 = [Match(_entry("python-demo-one", "第一个错误解释"), 0.15, ())]
        with patch("errsplain.cli.detect_stack", return_value=frozenset()), patch(
            "errsplain.cli.suggest", return_value=弱候选
        ), patch("errsplain.interactive.run_interactive", return_value=0) as 假交互, redirect_stdout(
            io.StringIO()
        ):
            rc = main(["--interactive", "zzzz qqqq xxxx"])
        self.assertEqual(rc, 1)
        假交互.assert_called_once()
        self.assertTrue(假交互.call_args.kwargs.get("weak"))


class TestExtraNavigation(unittest.TestCase):
    def setUp(self):
        self.results = [
            Match(_entry("python-demo-one", "第一个错误解释"), 0.90, ()),
            Match(_entry("python-demo-two", "第二个错误解释"), 0.60, ()),
        ]

    def test_ctrl_d_quits_from_any_page(self):
        for page in (LIST, DETAIL, DIAGNOSIS, HELP):
            with self.subTest(page=page):
                state = BrowserState(self.results, page=page)
                self.assertEqual(apply_key(state, "ctrl+d"), "quit")
                self.assertEqual(apply_key(state, "\x04"), "quit")

    def test_jk_moves_selection_in_list(self):
        state = BrowserState(self.results)
        apply_key(state, "j")
        self.assertEqual(state.selected, 1)
        apply_key(state, "k")
        self.assertEqual(state.selected, 0)

    def test_jk_scrolls_detail_and_diagnosis(self):
        state = BrowserState(self.results, page=DETAIL)
        apply_key(state, "j")
        self.assertEqual(state.scroll, 1)
        apply_key(state, "k")
        self.assertEqual(state.scroll, 0)
        state.go(DIAGNOSIS)
        apply_key(state, "j")
        self.assertEqual(state.scroll, 1)

    def test_help_page_still_exits_on_q(self):
        state = BrowserState(self.results, page=HELP)
        self.assertEqual(apply_key(state, "q"), "quit")


if __name__ == "__main__":
    unittest.main()