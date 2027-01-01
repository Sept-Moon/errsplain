"""匹配引擎测试。"""

import unittest

from errsplain.database import load_entries
from errsplain.matcher import match, pick_best_line, suggest
from errsplain.models import Entry, normalize


class TestNormalize(unittest.TestCase):
    def test_lowercase_and_whitespace(self):
        self.assertEqual(normalize("  Hello   WORLD\n"), "hello world")

    def test_strips_ansi(self):
        self.assertEqual(normalize("\x1b[31mError\x1b[0m"), "error")

    def test_strips_non_sgr_csi_sequences(self):
        # 清行 / 隐藏光标 / 光标移动等 CSI 不是颜色码，也同样要去掉
        self.assertEqual(normalize("\x1b[2KError: boom\x1b[?25l"), "error: boom")
        self.assertEqual(normalize("\x1b[1;1H\x1b[2JFailed"), "failed")

    def test_strips_osc_and_other_escapes(self):
        text = "\x1b]8;;https://example.com\x07Error: boom\x1b]8;;\x07"
        self.assertEqual(normalize(text), "error: boom")
        self.assertEqual(normalize("\x1b]0;窗口标题\x1b\\Failed"), "failed")
        self.assertEqual(normalize("\x1bMFailed"), "failed")

    def test_strips_zero_width_characters(self):
        text = "Module\u200bNotFound\ufeffError:\u2060 No module"
        self.assertEqual(normalize(text), "modulenotfounderror: no module")


class TestMatch(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.entries = load_entries()

    def test_exact_error_matches_top(self):
        results = match("fatal: refusing to merge unrelated histories", self.entries)
        self.assertTrue(results)
        self.assertEqual(results[0].entry.id, "git-unrelated-histories")
        self.assertGreaterEqual(results[0].score, 0.6)

    def test_python_module_not_found(self):
        results = match(
            "ModuleNotFoundError: No module named 'flask'",
            self.entries,
            category="python",
        )
        self.assertTrue(results)
        self.assertEqual(results[0].entry.id, "python-modulenotfound")

    def test_noise_tolerance(self):
        """带路径和数字的报错仍能命中。"""
        results = match(
            "FileNotFoundError: [Errno 2] No such file or directory: '/home/me/data_12345.csv'",
            self.entries,
        )
        self.assertTrue(results)
        self.assertEqual(results[0].entry.id, "python-nosuchfile")

    def test_category_filter(self):
        results = match(
            "Cannot find module 'lodash'", self.entries, category="npm"
        )
        self.assertTrue(results)
        self.assertTrue(all(m.entry.category == "npm" for m in results))

    def test_gibberish_no_match(self):
        results = match("zzzz qqqq xxxx random nonsense", self.entries)
        self.assertEqual(results, [])

    def test_empty_query(self):
        self.assertEqual(match("", self.entries), [])

    def test_top_k(self):
        results = match("Permission denied", self.entries, top_k=1)
        self.assertLessEqual(len(results), 1)

    def test_non_positive_top_k_returns_empty(self):
        # Python 切片 [: -1] 会返回「除最后一条外的全部」，负数 top_k 必须显式返回空
        self.assertEqual(match("Permission denied", self.entries, top_k=0), [])
        self.assertEqual(match("Permission denied", self.entries, top_k=-1), [])

    def test_nan_threshold_rejected(self):
        with self.assertRaises(ValueError):
            match("zzzz qqqq xxxx random nonsense", self.entries, threshold=float("nan"))

    def test_infinite_threshold_rejected(self):
        for value in (float("inf"), float("-inf")):
            with self.subTest(value=value), self.assertRaises(ValueError):
                match("zzzz qqqq xxxx random nonsense", self.entries, threshold=value)

    def test_non_integer_top_k_returns_empty(self):
        for value in (True, 1.5, "2"):
            with self.subTest(value=value):
                self.assertEqual(match("Permission denied", self.entries, top_k=value), [])

    def test_pick_best_line_non_integer_limit(self):
        log = "第一步 INFO 启动中\nModuleNotFoundError: No module named 'flask'\n"
        self.assertIsNone(pick_best_line(log, self.entries, limit=1.5))

    def test_pick_best_line_infinite_min_score_rejected(self):
        log = "第一步 INFO 启动中\nModuleNotFoundError: No module named 'flask'\n"
        with self.assertRaises(ValueError):
            pick_best_line(log, self.entries, min_score=float("inf"))

    def test_pick_best_line_non_positive_limit(self):
        log = "第一步 INFO 启动中\nModuleNotFoundError: No module named 'flask'\n"
        self.assertEqual(pick_best_line(log, self.entries, limit=0), None)
        self.assertEqual(pick_best_line(log, self.entries, limit=-1), None)

    def test_pick_best_line_nan_min_score_rejected(self):
        log = "第一步 INFO 启动中\nModuleNotFoundError: No module named 'flask'\n"
        with self.assertRaises(ValueError):
            pick_best_line(log, self.entries, min_score=float("nan"))

    def test_anchored_pattern_with_leading_space_not_fuzzy(self):
        from errsplain.matcher import _clean_patterns

        entry = Entry(
            id="tmp-anchor",
            category="general",
            title="临时测试",
            patterns=(" ^端口被占用", "^整句锚定", "普通模式"),
            meaning="只用于测试锚定 pattern 的归一化判断。",
        )
        self.assertEqual(_clean_patterns(entry), ("普通模式",))


class TestPatternSpecificity(unittest.TestCase):
    """长 pattern 应当压过同类短 pattern：短的是大类前缀，长的才认得出具体变体。"""

    @classmethod
    def setUpClass(cls):
        cls.entries = load_entries()

    def test_heap_variant_beats_generic(self):
        results = match(
            'Exception in thread "main" java.lang.OutOfMemoryError: Java heap space\n'
            "\tat java.base/java.util.Arrays.copyOf(Arrays.java:3512)",
            self.entries,
        )
        self.assertTrue(results)
        self.assertEqual(results[0].entry.id, "java-out-of-memory-heap")

    def test_generic_still_catches_bare_oom(self):
        results = match("java.lang.OutOfMemoryError", self.entries)
        self.assertTrue(results)
        self.assertEqual(results[0].entry.id, "java-oom-generic")



class TestSuggest(unittest.TestCase):
    """未命中兜底：正常门槛下为空的输入，低门槛能给出一条参考。"""

    @classmethod
    def setUpClass(cls):
        cls.entries = load_entries()

    def test_empty_query_gives_nothing(self):
        self.assertEqual(suggest("", self.entries), [])
        self.assertEqual(suggest("   \n", self.entries), [])

    def test_weak_candidate_below_normal_threshold(self):
        # 只描述了场景、没贴原文的句子：常规门槛认不出来，兜底门槛能给出候选。
        query = "构建脚本报了个奇怪的错误"
        strict = match(query, self.entries, top_k=3, threshold=0.22)
        loose = suggest(query, self.entries, top_k=3, floor=0.10)
        self.assertEqual(strict, [], "这条用例的前提是常规门槛不命中")
        self.assertTrue(loose, "低门槛下应当给出至少一条参考候选")
        self.assertLessEqual(len(loose), 3)

    def test_floor_is_respected(self):
        # 门槛高到 1.01 时不该再有任何参考候选（用无原文命中形态的乱码，
        # 否则「一字不差命中原文」会按设计绕过门槛）。
        self.assertEqual(suggest("zzzqqq nothinghere", self.entries, floor=1.01), [])

    def test_category_filter_applies(self):
        loose = suggest("git 相关的问题", self.entries, category="git", top_k=3, floor=0.05)
        for m in loose:
            self.assertEqual(m.entry.category, "git")


class TestEntryValidation(unittest.TestCase):
    def test_from_bad_dict_reports(self):
        from errsplain.models import validate_entry

        errs = validate_entry({"id": "Bad ID!", "patterns": [], "title": "x"})
        self.assertTrue(any("id" in e for e in errs))
        self.assertTrue(any("patterns" in e for e in errs))
        self.assertTrue(any("meaning" in e for e in errs))

    def test_field_types_are_validated(self):
        from errsplain.models import validate_entry

        base = {
            "id": "valid-id",
            "title": "标题",
            "patterns": ["original error"],
            "meaning": "解释",
        }
        bad_values = (
            ("tags", "不能写成字符串"),
            ("causes", "不能写成字符串"),
            ("fixes", "不能写成字符串"),
            ("note", ["不能写成数组"]),
            ("category", ""),
        )
        for field, value in bad_values:
            with self.subTest(field=field):
                raw = {**base, field: value}
                errors = validate_entry(raw)
                self.assertTrue(
                    any(field in error for error in errors),
                    f"{field} 的错误类型未被拦截：{errors}",
                )


if __name__ == "__main__":
    unittest.main()


class TestAnchoredPattern(unittest.TestCase):
    """整句锚定（`^` 开头）：只有整句就是这条说法才算命中。"""

    @classmethod
    def setUpClass(cls):
        cls.entries = load_entries()

    def test_bare_phrase_goes_to_general(self):
        results = match("端口被占用", self.entries)
        self.assertTrue(results)
        self.assertEqual(results[0].entry.id, "general-port-in-use")

    def test_context_still_wins_over_anchor(self):
        """带上下文的说法不该被通用条接管。"""
        results = match("Spring 端口被占用", self.entries)
        self.assertTrue(results)
        self.assertEqual(results[0].entry.id, "spring-port-in-use")

    def test_english_error_not_stolen(self):
        results = match(
            "ERROR 2003 (HY000): Can't connect to MySQL server on 'localhost' (10061)",
            self.entries,
        )
        self.assertTrue(results)
        self.assertEqual(results[0].entry.id, "mysql-connection-refused")


class TestDeadlockRouting(unittest.TestCase):
    """「死锁」要按上下文分流，不能一律丢给同一条。"""

    @classmethod
    def setUpClass(cls):
        cls.entries = load_entries()

    def test_bare_deadlock_goes_to_general(self):
        self.assertEqual(match("死锁", self.entries)[0].entry.id, "general-deadlock")

    def test_go_context_wins(self):
        self.assertEqual(match("Go 死锁", self.entries)[0].entry.id, "go-deadlock")

    def test_mysql_context_wins(self):
        self.assertEqual(match("MySQL 死锁", self.entries)[0].entry.id, "sql-deadlock")

    def test_mysql_native_error(self):
        r = match(
            "Deadlock found when trying to get lock; try restarting transaction",
            self.entries,
        )
        self.assertEqual(r[0].entry.id, "sql-deadlock")

    def test_lock_wait_timeout_not_deadlock(self):
        r = match("Lock wait timeout exceeded; try restarting transaction", self.entries)
        self.assertEqual(r[0].entry.id, "sql-lock-wait-timeout")


class TestParameterTypesAndSignals(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.entries = load_entries()

    def test_bool_and_non_numeric_threshold_rejected(self):
        for value in (True, False, "0.2", None):
            with self.subTest(value=value), self.assertRaises(ValueError):
                match("Permission denied", self.entries, threshold=value)  # type: ignore[arg-type]

    def test_bool_and_non_numeric_min_score_rejected(self):
        log = "第一步 INFO 启动中\nModuleNotFoundError: No module named 'flask'\n"
        for value in (True, False, "0.2", None):
            with self.subTest(value=value), self.assertRaises(ValueError):
                pick_best_line(log, self.entries, min_score=value)  # type: ignore[arg-type]

    def test_pick_best_line_recognizes_native_crash_signals(self):
        import errsplain.matcher as matcher

        for line in (
            "Segmentation fault (core dumped)",
            "Aborted (core dumped)",
            "stack overflow detected",
            "Unhandled exception at 0x00007FF",
            "运行时检测到栈溢出",
            "空指针访问越界",
        ):
            with self.subTest(line=line):
                self.assertIsNotNone(matcher._ERROR_LINE_RE.search(line))

    def test_extra_zero_width_and_variation_chars_normalized(self):
        raw = "Modu\u00adle\u2063Not\u2060Found\u2066Error\ufe0f"
        self.assertEqual(normalize(raw), "modulenotfounderror")
