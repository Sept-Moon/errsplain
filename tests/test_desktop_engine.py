"""桌面端匹配引擎封装与热键解析测试。"""

import importlib.util
import pathlib
import sys
import unittest
from unittest.mock import patch

_desk = pathlib.Path(__file__).resolve().parents[1] / "desktop"
if str(_desk) not in sys.path:
    sys.path.insert(0, str(_desk))

try:
    from esd import engine
except Exception:
    engine = None

# 热键模块依赖 PySide6 的 QThread/Signal，且只在 Windows 走 user32；
# CI 默认不装桌面依赖，缺环境时整组跳过，不让收集阶段报错。
if sys.platform == "win32" and importlib.util.find_spec("PySide6") is not None:
    try:
        from esd import hotkey
    except Exception:
        hotkey = None
else:
    hotkey = None


@unittest.skipUnless(engine is not None, "缺少 errsplain 词库引擎")
class TestEngineStats(unittest.TestCase):
    def test_stats_positive(self):
        词条数, 分类数 = engine.stats()
        self.assertGreater(词条数, 300)
        self.assertGreater(分类数, 50)

    def test_keywords_non_empty(self):
        words = engine.keywords()
        self.assertIsInstance(words, frozenset)
        self.assertGreater(len(words), 500)


@unittest.skipUnless(engine is not None, "缺少 errsplain 词库引擎")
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

    def test_elapsed_uses_monotonic_perf_counter(self):
        with patch.object(
            engine.time, "perf_counter", side_effect=[100.0, 100.042]
        ):
            a = engine.analyze("ModuleNotFoundError: No module named 'requests'")
        self.assertEqual(a.millis, 42)


@unittest.skipUnless(hotkey is not None, "缺少桌面热键依赖（PySide6 / Windows）")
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

    def test_malformed_plus_raises(self):
        for spec in ("Ctrl+Alt+E+", "Ctrl++E", "+"):
            with self.subTest(spec=spec):
                with self.assertRaises(ValueError):
                    hotkey.parse(spec)

    def test_duplicate_modifier_raises(self):
        for spec in ("Ctrl+Ctrl+E", "Alt+alt+E", "Shift+Ctrl+Shift+E"):
            with self.subTest(spec=spec):
                with self.assertRaises(ValueError):
                    hotkey.parse(spec)

    def test_spaces_around_parts_allowed(self):
        mods, vk = hotkey.parse(" Ctrl + Alt + E ")
        self.assertEqual(mods, hotkey.MOD_CONTROL | hotkey.MOD_ALT | hotkey.MOD_NOREPEAT)
        self.assertEqual(vk, hotkey.VK["E"])

    def test_cleanup_unregisters_every_hotkey_and_clears_names(self):
        thread = hotkey.HotkeyThread({"translate": "Ctrl+Alt+E"})
        thread._registered = [1, 2]
        thread._names = {1: "translate", 2: "capture"}
        with patch.object(hotkey.user32, "UnregisterHotKey") as unregister:
            thread._cleanup()
        self.assertEqual(unregister.call_count, 2)
        self.assertEqual(thread._registered, [])
        self.assertEqual(thread._names, {})

    def test_stop_on_idle_thread_skips_post_message(self):
        thread = hotkey.HotkeyThread({"translate": "Ctrl+Alt+E"})
        with patch.object(hotkey.user32, "PostThreadMessageW") as post:
            thread.stop()
        post.assert_not_called()


if __name__ == "__main__":
    unittest.main()
