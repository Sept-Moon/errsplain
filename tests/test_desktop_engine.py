"""桌面端匹配引擎封装与热键解析测试。"""

import pathlib
import sys
import unittest

_desk = pathlib.Path(__file__).resolve().parents[1] / "desktop"
if str(_desk) not in sys.path:
    sys.path.insert(0, str(_desk))

from esd import engine, hotkey


class TestEngineStats(unittest.TestCase):
    def test_stats_positive(self):
        词条数, 分类数 = engine.stats()
        self.assertGreater(词条数, 300)
        self.assertGreater(分类数, 50)

    def test_keywords_non_empty(self):
        words = engine.keywords()
        self.assertIsInstance(words, frozenset)
        self.assertGreater(len(words), 500)


class TestAnalyze(unittest.TestCase):
    def test_empty_input_no_match(self):
        a = engine.analyze("")
        self.assertEqual(a.matches, [])
        self.assertEqual(a.used_line, "")
        self.assertEqual(a.millis, 0)

    def test_python_module_not_found_matches_top(self):
        a = engine.analyze("ModuleNotFoundError: No module named 'requests'", source="输入")
        self.assertIsNotNone(a.best)
        self.assertEqual(a.best.entry.id, "python-modulenotfound")

    def test_joined_mode_keeps_whole_text(self):
        多行 = "2026-12-06 INFO starting\nError: listen EADDRINUSE :::8080"
        a = engine.analyze(多行, joined=True)
        self.assertEqual(a.used_line, 多行)

    def test_repair_runs(self):
        fixed = engine.repair("Modu1eNotFoundError: NO module named")
        self.assertIn("ModuleNotFoundError", fixed)


class TestHotkeyParse(unittest.TestCase):
    def test_ctrl_alt_e(self):
        mods, vk = hotkey.parse("Ctrl+Alt+E")
        self.assertEqual(mods, hotkey.MOD_CONTROL | hotkey.MOD_ALT | hotkey.MOD_NOREPEAT)
        self.assertEqual(vk, 0x45)

    def test_plain_key(self):
        mods, vk = hotkey.parse("E")
        self.assertEqual(mods, hotkey.MOD_NOREPEAT)
        self.assertEqual(vk, 0x45)

    def test_unknown_key_raises(self):
        with self.assertRaises(ValueError):
            hotkey.parse("Foo+Bar")

    def test_unknown_modifier_raises(self):
        with self.assertRaises(ValueError):
            hotkey.parse("Ctrl+Foo")

    def test_empty_spec_raises(self):
        with self.assertRaises(ValueError):
            hotkey.parse("")


if __name__ == "__main__":
    unittest.main()
