"""桌面端主题调色板与部件纯函数测试（不建可见窗口）。"""

import importlib.util
import json
import pathlib
import sys
import tempfile
import unittest
from types import SimpleNamespace
from unittest import mock

_desk = pathlib.Path(__file__).resolve().parents[1] / "desktop"
if str(_desk) not in sys.path:
    sys.path.insert(0, str(_desk))

try:
    from esd import theme
except Exception:
    theme = None

# widgets 顶层依赖 PySide6；CI 默认不装桌面依赖，缺环境时整组跳过。
if importlib.util.find_spec("PySide6") is not None:
    try:
        from esd import widgets
    except Exception:
        widgets = None
else:
    widgets = None


@unittest.skipUnless(theme is not None, "缺少主题模块")
class TestPalettes(unittest.TestCase):
    def test_dark_light_share_same_keys(self):
        self.assertEqual(set(theme.DARK), set(theme.LIGHT))

    def test_palette_values_are_hex(self):
        for 板 in (theme.DARK, theme.LIGHT):
            for 值 in 板.values():
                self.assertRegex(值, r"^#[0-9A-Fa-f]{6}$")


@unittest.skipUnless(theme is not None, "缺少主题模块")
class TestApplyTheme(unittest.TestCase):
    def tearDown(self):
        theme.apply("dark")

    def test_apply_light_switches_state(self):
        theme.apply("light")
        self.assertEqual(theme.mode(), "light")
        self.assertFalse(theme.is_dark())
        self.assertIn(theme.LIGHT["TEXT"], theme.STYLESHEET)
        self.assertIn(theme.LIGHT["PANEL"], theme.STYLESHEET)

    def test_apply_dark_restored(self):
        theme.apply("light")
        theme.apply("dark")
        self.assertTrue(theme.is_dark())
        self.assertIn(theme.DARK["TEXT"], theme.STYLESHEET)
        self.assertIn(theme.DARK["PANEL"], theme.STYLESHEET)

    def test_invalid_mode_falls_back_to_load(self):
        with mock.patch.object(theme, "load_mode", return_value="light"):
            self.assertEqual(theme.apply("bogus"), "light")


@unittest.skipUnless(theme is not None, "缺少主题模块")
class TestLoadMode(unittest.TestCase):
    def test_env_light_takes_precedence(self):
        with mock.patch.dict(theme.os.environ, {"ESD_THEME": "light"}):
            self.assertEqual(theme.load_mode(), "light")

    def test_invalid_env_falls_back_to_dark(self):
        with mock.patch.dict(theme.os.environ, {"ESD_THEME": "bogus"}), \
             mock.patch.object(theme.Path, "read_text", side_effect=FileNotFoundError):
            self.assertEqual(theme.load_mode(), "dark")

    def test_settings_file_mode_read(self):
        with tempfile.TemporaryDirectory() as 目录:
            路径 = pathlib.Path(目录) / "desktop_settings.json"
            路径.write_text(json.dumps({"theme": "light"}), encoding="utf-8")
            with mock.patch.object(theme, "SETTINGS_FILE", 路径), \
                 mock.patch.dict(theme.os.environ, {}, clear=True):
                self.assertEqual(theme.load_mode(), "light")


@unittest.skipUnless(theme is not None, "缺少主题模块")
class TestSaveMode(unittest.TestCase):
    def test_invalid_mode_not_written(self):
        with tempfile.TemporaryDirectory() as 目录:
            路径 = pathlib.Path(目录) / "settings.json"
            with mock.patch.object(theme, "SETTINGS_FILE", 路径):
                theme.save_mode("bogus")
            self.assertFalse(路径.exists())

    def test_valid_mode_written(self):
        with tempfile.TemporaryDirectory() as 目录:
            路径 = pathlib.Path(目录) / "settings.json"
            with mock.patch.object(theme, "SETTINGS_FILE", 路径):
                theme.save_mode("light")
            self.assertTrue(路径.exists())
            self.assertEqual(json.loads(路径.read_text(encoding="utf-8"))["theme"], "light")


@unittest.skipUnless(widgets is not None, "缺少部件模块（PySide6）")
class TestInlineHtml(unittest.TestCase):
    def test_backtick_becomes_code_span(self):
        out = widgets.inline_html("调用 `requests.get` 取数据")
        self.assertIn("requests.get", out)
        self.assertIn("<span", out)

    def test_plain_text_escaped(self):
        out = widgets.inline_html("a < b & c")
        self.assertIn("&lt;", out)
        self.assertIn("&amp;", out)

    def test_newline_to_br(self):
        out = widgets.inline_html("第一行\n第二行")
        self.assertIn("<br>", out)


@unittest.skipUnless(widgets is not None, "缺少部件模块（PySide6）")
class TestConfidenceKind(unittest.TestCase):
    def test_high(self):
        self.assertEqual(widgets._confidence_kind("高"), "ok")

    def test_medium(self):
        self.assertEqual(widgets._confidence_kind("中"), "warn")

    def test_low(self):
        self.assertEqual(widgets._confidence_kind("低"), "danger")

    def test_unknown_falls_back(self):
        self.assertEqual(widgets._confidence_kind("未知"), "accent")


@unittest.skipUnless(widgets is not None, "缺少部件模块（PySide6）")
class TestPlainText(unittest.TestCase):
    def _entry(self, **kw):
        默认 = {
            "title": "找不到模块",
            "meaning": "模块没装上",
            "causes": [],
            "fixes": [],
            "note": "",
        }
        默认.update(kw)
        return SimpleNamespace(**默认)

    def test_full_sections(self):
        e = self._entry(
            causes=["缺依赖", "环境没激活"],
            fixes=["装依赖", "激活环境"],
            note="别用 sudo",
        )
        out = widgets._plain_text(e)
        self.assertIn("找不到模块", out)
        self.assertIn("含义：模块没装上", out)
        self.assertIn("原因：", out)
        self.assertIn("· 缺依赖", out)
        self.assertIn("修复：", out)
        self.assertIn("1. 装依赖", out)
        self.assertIn("2. 激活环境", out)
        self.assertIn("注意：别用 sudo", out)

    def test_minimal_no_optional_sections(self):
        out = widgets._plain_text(self._entry())
        self.assertNotIn("原因：", out)
        self.assertNotIn("修复：", out)
        self.assertNotIn("注意：", out)
        self.assertIn("含义：模块没装上", out)


if __name__ == "__main__":
    unittest.main()
