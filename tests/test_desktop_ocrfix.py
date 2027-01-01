"""桌面端 OCR 纠错纯逻辑测试（不建 Qt 控件、不跑真实 OCR）。"""

import pathlib
import sys
import types
import unittest

_desk = pathlib.Path(__file__).resolve().parents[1] / "desktop"
if str(_desk) not in sys.path:
    sys.path.insert(0, str(_desk))

try:
    from esd import ocrfix
except Exception:
    ocrfix = None

# selection 顶层走 Windows 的 user32；非 Windows 导入即失败，整组跳过。
if sys.platform == "win32":
    try:
        from esd import selection
    except Exception:
        selection = None
else:
    selection = None

try:
    from esd import ocr
except Exception:
    ocr = None


@unittest.skipUnless(ocrfix is not None, "缺少 OCR 纠错模块")
class TestFixDigitsInWord(unittest.TestCase):
    def test_digit_one_to_l_inside_word(self):
        self.assertEqual(ocrfix._fix_digits_in_word("Modu1e"), "Module")

    def test_pure_number_left_untouched(self):
        self.assertEqual(ocrfix._fix_digits_in_word("8080"), "8080")

    def test_head_one_letter_word(self):
        self.assertEqual(ocrfix._fix_digits_in_word("1ine"), "line")

    def test_zero_to_o(self):
        self.assertEqual(ocrfix._fix_digits_in_word("n0x"), "nox")

    def test_five_to_s(self):
        self.assertEqual(ocrfix._fix_digits_in_word("a5b"), "asb")

    def test_no_digit_returns_original(self):
        self.assertEqual(ocrfix._fix_digits_in_word("Module"), "Module")


@unittest.skipUnless(ocrfix is not None, "缺少 OCR 纠错模块")
class TestBestKeyword(unittest.TestCase):
    def test_same_length_close_match(self):
        kw = {"modulenotfounderror"}
        self.assertEqual(ocrfix._best_keyword("modu1enotfounderror", kw, 0.86),
                         "modulenotfounderror")

    def test_different_length_returns_none(self):
        kw = {"request"}
        self.assertIsNone(ocrfix._best_keyword("requests", kw, 0.86))

    def test_short_word_returns_none(self):
        kw = {"main"}
        self.assertIsNone(ocrfix._best_keyword("ma1", kw, 0.86))

    def test_first_letter_mismatch_skipped(self):
        kw = {"timeout"}
        self.assertIsNone(ocrfix._best_keyword("ximeout", kw, 0.86))


@unittest.skipUnless(ocrfix is not None, "缺少 OCR 纠错模块")
class TestRepair(unittest.TestCase):
    def test_keyword_whole_word_replaced(self):
        kw = {"modulenotfounderror"}
        out = ocrfix.repair("Modu1eNotFoundError", kw)
        self.assertIn("ModuleNotFoundError", out)

    def test_single_letter_fragments_merged(self):
        out = ocrfix.repair("c a l l last")
        self.assertIn("call", out)

    def test_line_number_j_restored_to_comma(self):
        out = ocrfix.repair("line 12J in")
        self.assertEqual(out, "line 12, in")

    def test_line_number_bracket_restored(self):
        out = ocrfix.repair("line 12] in")
        self.assertEqual(out, "line 12, in")

    def test_skip_short_common_word(self):
        out = ocrfix.repair("import in", {"import"})
        self.assertIn("in", out)


@unittest.skipUnless(ocrfix is not None, "缺少 OCR 纠错模块")
class TestNormalizePunct(unittest.TestCase):
    def test_fullwidth_colon(self):
        self.assertEqual(ocrfix.normalize_punct("Error：xxx"), "Error:xxx")

    def test_fullwidth_parens(self):
        self.assertEqual(ocrfix.normalize_punct("（abc）"), "(abc)")

    def test_zero_width_removed(self):
        self.assertEqual(ocrfix.normalize_punct("a\u200bb"), "ab")

    def test_fullwidth_letters_and_digits_normalized(self):
        self.assertEqual(
            ocrfix.normalize_punct("ＭｏｄｕｌｅＮｏｔＦｏｕｎｄＥｒｒｏｒ：２０２７"),
            "ModuleNotFoundError:2027",
        )

    def test_invisible_format_chars_removed(self):
        self.assertEqual(
            ocrfix.normalize_punct("Modu\u00adle\u2060Error\ufe0f"),
            "ModuleError",
        )

    def test_fullwidth_space(self):
        self.assertEqual(ocrfix.normalize_punct("a　b"), "a b")


@unittest.skipUnless(ocrfix is not None, "缺少 OCR 纠错模块")
class TestJoinLines(unittest.TestCase):
    def test_multiline_joined(self):
        self.assertEqual(ocrfix.join_lines("ModuleNotFoundError :\nNO module named"),
                         "ModuleNotFoundError : NO module named")

    def test_blank_lines_skipped(self):
        self.assertEqual(ocrfix.join_lines("a\n\n b \n"), "a b")

    def test_whitespace_stripped(self):
        self.assertEqual(ocrfix.join_lines("  hello  \n  world  "), "hello world")


@unittest.skipUnless(ocrfix is not None, "缺少 OCR 纠错模块")
class TestExtractKeywords(unittest.TestCase):
    def _entry(self, patterns, tags):
        return types.SimpleNamespace(patterns=patterns, tags=tags)

    def test_extract_english_identifiers(self):
        entries = [self._entry(["ModuleNotFoundError", "No module named"], ["Python", "导入"])]
        words = ocrfix.extract_keywords(entries)
        self.assertIn("modulenotfounderror", words)
        self.assertIn("python", words)
        self.assertNotIn("导入", words)

    def test_short_tokens_excluded(self):
        entries = [self._entry(["go", "if"], ["OS"])]
        self.assertEqual(ocrfix.extract_keywords(entries), set())


@unittest.skipUnless(selection is not None, "缺少划词模块（Windows）")
class TestLooksLikeError(unittest.TestCase):
    def test_short_text_not_error(self):
        self.assertFalse(selection.looks_like_error("hi"))

    def test_error_keyword_detected(self):
        self.assertTrue(selection.looks_like_error("ModuleNotFoundError: No module named"))

    def test_traceback_detected(self):
        self.assertTrue(selection.looks_like_error("Traceback (most recent call last)"))

    def test_chinese_error_detected(self):
        self.assertTrue(selection.looks_like_error("程序启动失败，无法连接数据库"))

    def test_error_code_detected(self):
        self.assertTrue(selection.looks_like_error("Error: listen EADDRINUSE :::8080"))

    def test_plain_sentence_not_error(self):
        self.assertFalse(selection.looks_like_error("今天天气不错，出去走走"))


@unittest.skipUnless(ocr is not None, "缺少 OCR 封装模块")
class TestOcrGuards(unittest.TestCase):
    def test_empty_image_dimensions_raise_unavailable(self):
        with self.assertRaises(ocr.OcrUnavailable):
            ocr.recognize(types.SimpleNamespace(width=0, height=10))
        with self.assertRaises(ocr.OcrUnavailable):
            ocr.recognize(types.SimpleNamespace(width=10, height=0))

    def test_has_engine_is_cached(self):
        ocr._has_engine.cache_clear()
        first = ocr._has_engine()
        second = ocr._has_engine()
        self.assertIsInstance(first, bool)
        self.assertEqual(first, second)
        self.assertEqual(ocr._has_engine.cache_info().maxsize, 1)

    def test_language_tags_is_cached_tuple(self):
        ocr.language_tags.cache_clear()
        tags = ocr.language_tags()
        self.assertIsInstance(tags, tuple)
        self.assertEqual(tags, ocr.language_tags())
        self.assertEqual(ocr.language_tags.cache_info().maxsize, 1)


@unittest.skipUnless(ocrfix is not None, "缺少 OCR 纠错模块")
class TestJoinLinesContext(unittest.TestCase):
    def test_chinese_lines_join_without_extra_space(self):
        self.assertEqual(ocrfix.join_lines("端口被\n占用"), "端口被占用")
        self.assertEqual(ocrfix.join_lines("程序启动失败\n无法连接数据库"), "程序启动失败无法连接数据库")
        self.assertEqual(ocrfix.join_lines("错误：\nModuleNotFoundError"), "错误：ModuleNotFoundError")

    def test_english_lines_keep_space(self):
        self.assertEqual(ocrfix.join_lines("ModuleNotFoundError\nNo module named"), "ModuleNotFoundError No module named")


if __name__ == "__main__":
    unittest.main()