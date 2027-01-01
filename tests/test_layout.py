"""layout（显示宽度排版）的单元测试。"""

import unittest

from errsplain.layout import disp_width, truncate, wrap


class TestDispWidth(unittest.TestCase):
    def test_cjk_is_double_width(self):
        self.assertEqual(disp_width("中文"), 4)
        self.assertEqual(disp_width("中文ab"), 6)
        self.assertEqual(disp_width("，"), 2)  # 全角标点

    def test_ansi_codes_not_counted(self):
        self.assertEqual(disp_width("\033[1m中文\033[0m"), 4)

    def test_non_sgr_ansi_codes_not_counted(self):
        # 清行 / 隐藏光标 / 标题 OSC 都是零宽度，不能把排版宽度算胖
        self.assertEqual(disp_width("\x1b[2K中文"), 4)
        self.assertEqual(disp_width("\x1b[?25l中文\x1b[?25h"), 4)
        self.assertEqual(disp_width("\x1b]0;标题\x07中文"), 4)


class TestWrap(unittest.TestCase):
    def test_hanging_indent_alignment(self):
        lines = wrap("短句 " * 10, 30, first_prefix="  标签  ", sub_prefix="        ")
        self.assertGreater(len(lines), 1)
        for ln in lines[1:]:
            self.assertTrue(ln.startswith("        "), f"续行未对齐: {ln!r}")

    def test_ascii_words_not_broken(self):
        lines = wrap("python -m pip install requests", 30, first_prefix="    1. ", sub_prefix="       ")
        joined = "\n".join(lines)
        self.assertIn("python", joined)
        for word in ("pip", "install", "requests"):
            # 单词必须完整出现在某一行，不能被拆成两半
            self.assertTrue(
                any(word in ln for ln in lines), f"单词 {word} 被拆断了"
            )

    def test_cjk_breaks_anywhere(self):
        lines = wrap("这是一段没有空格的中文长句子需要被折行处理", 20, first_prefix="", sub_prefix="")
        self.assertGreater(len(lines), 1)
        self.assertTrue(all(ln for ln in lines))

    def test_overlong_token_hard_split(self):
        lines = wrap("a" * 100, 30)
        for ln in lines:
            self.assertLessEqual(len(ln), 30)

    def test_closing_punctuation_never_starts_line(self):
        text = "一句话（含括号内容）结尾。再来一句（括号内容更长一些，超出一行的宽度）结束。"
        for width in (20, 30, 40):
            for ln in wrap(text, width):
                self.assertFalse(
                    ln[:1] in "）】」」”，。；：",
                    f"宽度 {width} 行首出现标点: {ln!r}",
                )

    def test_explicit_newline_respected(self):
        lines = wrap("第一行\n第二行", 40)
        self.assertEqual(len(lines), 2)

    def test_tabs_expanded_before_wrapping(self):
        # 制表符按 8 列制表位展开，不能把行撑破
        lines = wrap("a\tb\tc" * 10, 30)
        for ln in lines:
            self.assertLessEqual(disp_width(ln), 32)

    def test_extremely_narrow_width(self):
        # 不应抛异常也不应死循环
        lines = wrap("中文内容测试" * 5, 20)
        self.assertTrue(lines)

    def test_space_after_hard_split_is_kept(self):
        # 超长单词被硬切后，紧跟的空格不能因为 started 状态没复位而被吃掉
        lines = wrap("a" * 25 + " tail", 10)
        self.assertTrue(any(" tail" in ln for ln in lines), lines)

    def test_crlf_and_cr_are_normalized_to_newlines(self):
        lines = wrap("第一行\r\n第二行\r第三行", 20)
        self.assertEqual(lines, ["第一行", "第二行", "第三行"])
        self.assertFalse(any("\r" in ln for ln in lines))

    def test_zero_width_format_chars_count_as_zero_columns(self):
        self.assertEqual(disp_width("a\u200db"), 2)
        self.assertEqual(disp_width("\ufeff中文"), 4)

    def test_prefix_wider_than_width_keeps_one_char_per_line(self):
        # 前缀本身比总宽度还宽时，仍应保留每行至少一个正文字符，不能死循环或丢字
        lines = wrap("abc", 20, first_prefix="甲" * 12, sub_prefix="乙" * 12)
        self.assertEqual([ln[-1] for ln in lines], ["a", "b", "c"])
        self.assertTrue(lines[0].startswith("甲" * 12))
        self.assertTrue(all(ln.startswith("乙" * 12) for ln in lines[1:]))

    def test_split_to_width_tolerates_non_positive_width(self):
        from errsplain.layout import _split_to_width

        self.assertEqual("".join(_split_to_width("中文", 0)), "中文")

    def test_unmatched_backtick_does_not_protect_rest(self):
        from errsplain.layout import NBSP, protect_code

        text = "运行 `pip install requests 后面的中文没有闭合反引号"
        self.assertEqual(protect_code(text), text)
        pairs = "运行 `pip install requests` 后面的中文"
        protected = protect_code(pairs)
        self.assertIn(NBSP, protected)
        self.assertNotIn(NBSP, protected.split("`")[2])


class TestTruncate(unittest.TestCase):
    def test_short_passthrough(self):
        self.assertEqual(truncate("短文本", 10), "短文本")

    def test_long_truncated_with_ellipsis(self):
        out = truncate("很长的中文内容" * 10, 20)
        self.assertLessEqual(disp_width(out), 20)
        self.assertTrue(out.endswith("…"))

    def test_non_positive_width_returns_empty(self):
        self.assertEqual(truncate("abc", 0), "")
        self.assertEqual(truncate("中文", -3), "")

    def test_narrow_width_never_exceeds_budget(self):
        # 省略号在等宽字体里占 1 列：宽度 1 只放省略号，不能再拼一个字符超宽
        out1 = truncate("abcdef", 1)
        self.assertEqual(out1, "…")
        self.assertLessEqual(disp_width(out1), 1)
        out2 = truncate("abcdef", 2)
        self.assertEqual(out2, "a…")
        self.assertLessEqual(disp_width(out2), 2)

    def test_wide_ellipsis_respects_budget(self):
        # 自定义宽省略号（中文占 2 列）时也不能超宽
        self.assertEqual(truncate("abcdef", 1, ellipsis="中"), "")
        self.assertEqual(truncate("abcdef", 2, ellipsis="中"), "中")

    def test_width_three_keeps_two_ascii_chars(self):
        out = truncate("abcdef", 3)
        self.assertEqual(out, "ab…")
        self.assertLessEqual(disp_width(out), 3)
