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

# widgets / result_card 顶层依赖 PySide6；CI 默认不装桌面依赖，缺环境时整组跳过。
if importlib.util.find_spec("PySide6") is not None:
    try:
        from esd import result_card, widgets
    except Exception:
        widgets = None
        result_card = None
else:
    widgets = None
    result_card = None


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
            # 原子写完成后不应残留临时文件
            self.assertEqual(list(pathlib.Path(目录).iterdir()), [路径])

    def test_failed_replace_keeps_old_file_and_cleans_temp(self):
        with tempfile.TemporaryDirectory() as 目录:
            路径 = pathlib.Path(目录) / "settings.json"
            路径.write_text('{"theme": "dark"}', encoding="utf-8")
            with mock.patch.object(theme, "SETTINGS_FILE", 路径), \
                 mock.patch.object(theme.os, "replace", side_effect=OSError("disk full")):
                theme.save_mode("light")
            self.assertEqual(json.loads(路径.read_text(encoding="utf-8"))["theme"], "dark")
            self.assertEqual(list(pathlib.Path(目录).iterdir()), [路径])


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


@unittest.skipUnless(result_card is not None, "缺少结果卡模块（PySide6）")
class TestConfidenceKind(unittest.TestCase):
    def test_high(self):
        self.assertEqual(result_card._confidence_kind("高"), "ok")

    def test_medium(self):
        self.assertEqual(result_card._confidence_kind("中"), "warn")

    def test_low(self):
        self.assertEqual(result_card._confidence_kind("低"), "danger")

    def test_unknown_falls_back(self):
        self.assertEqual(result_card._confidence_kind("未知"), "accent")


@unittest.skipUnless(result_card is not None, "缺少结果卡模块（PySide6）")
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
        out = result_card._plain_text(e)
        self.assertIn("找不到模块", out)
        self.assertIn("含义：模块没装上", out)
        self.assertIn("原因：", out)
        self.assertIn("· 缺依赖", out)
        self.assertIn("修复：", out)
        self.assertIn("1. 装依赖", out)
        self.assertIn("2. 激活环境", out)
        self.assertIn("注意：别用 sudo", out)

    def test_minimal_no_optional_sections(self):
        out = result_card._plain_text(self._entry())
        self.assertNotIn("原因：", out)
        self.assertNotIn("修复：", out)
        self.assertNotIn("注意：", out)
        self.assertIn("含义：模块没装上", out)

    def test_commands_follow_platform(self):
        e = self._entry(
            commands=["where python", "which python", "python -m pip install requests"]
        )
        win = result_card._plain_text(e, is_windows=True)
        self.assertIn("命令：", win)
        self.assertIn("where python", win)
        self.assertNotIn("which python", win)
        posix = result_card._plain_text(e, is_windows=False)
        self.assertIn("which python", posix)
        self.assertNotIn("where python", posix)


@unittest.skipUnless(result_card is not None, "缺少结果卡模块（PySide6）")
class TestCommandPlatform(unittest.TestCase):
    def test_windows_filters_posix_commands(self):
        cmds = ["where python", "which python", "python -m pip install requests"]
        shown = [c for c, _ in result_card.commands_for_platform(cmds, is_windows=True)]
        self.assertIn("where python", shown)
        self.assertNotIn("which python", shown)
        self.assertIn("python -m pip install requests", shown)

    def test_posix_filters_windows_commands(self):
        cmds = ["where python", "which python", "netstat -ano | findstr :5000"]
        shown = [c for c, _ in result_card.commands_for_platform(cmds, is_windows=False)]
        self.assertEqual(shown, ["which python"])

    def test_tags_only_platform_specific(self):
        tagged = result_card.commands_for_platform(
            ["where python", "pip install requests"], is_windows=True
        )
        self.assertEqual(tagged[0], ("where python", "Windows"))
        self.assertEqual(tagged[1], ("pip install requests", ""))

    def test_keeps_all_when_filter_empties(self):
        shown = result_card.commands_for_platform(["which python"], is_windows=True)
        self.assertEqual([c for c, _ in shown], ["which python"])

    def test_extra_platform_patterns(self):
        cases = {
            "ipconfig /flushdns": "Windows",
            "set NODE_OPTIONS=--openssl-legacy-provider": "Windows",
            "echo %HTTPS_PROXY%": "Windows",
            "xcode-select --install": "macOS / Linux",
            "mkdir ~/.npm-global && npm config set prefix '~/.npm-global'": "macOS / Linux",
            "netstat -tlnp": "macOS / Linux",
            "echo $HTTPS_PROXY": "macOS / Linux",
        }
        for cmd, expected in cases.items():
            is_win = expected == "Windows"
            tagged = result_card.commands_for_platform([cmd], is_windows=is_win)
            self.assertEqual(tagged, [(cmd, expected)], cmd)

    def test_powershell_env_syntax_is_windows_not_posix(self):
        """$env:FOO 被 POSIX 的 $变量 规则误判过，Windows 上会被过滤掉。"""
        cmds = [
            "setx HTTPS_PROXY http://127.0.0.1:7890",
            "$env:HTTPS_PROXY = 'http://127.0.0.1:7890'",
            "echo $env:PATH",
        ]
        for cmd in cmds:
            with self.subTest(cmd=cmd):
                self.assertEqual(result_card._cmd_platform(cmd), "win")
        self.assertEqual(result_card._cmd_platform("echo $HTTPS_PROXY"), "posix")
        shown = [c for c, _ in result_card.commands_for_platform(cmds, is_windows=True)]
        self.assertEqual(shown, cmds)

    def test_cross_platform_service_not_misclassified(self):
        tagged = result_card.commands_for_platform(["docker service ls"], is_windows=True)
        self.assertEqual(tagged, [("docker service ls", "")])

    def test_blank_commands_filtered_out(self):
        self.assertEqual(result_card.commands_for_platform(["", "   ", None], is_windows=True), [])  # type: ignore[list-item]
        tagged = result_card.commands_for_platform(["  pip install x  ", ""], is_windows=True)
        self.assertEqual(tagged, [("pip install x", "")])


@unittest.skipUnless(result_card is not None, "缺少结果卡模块（PySide6）")
class TestCopyFeedbackTimer(unittest.TestCase):
    def test_flash_reset_timer_is_owned_by_button_and_restores_state(self):
        class FakeSignal:
            def __init__(self):
                self.callback = None

            def connect(self, callback):
                self.callback = callback

        class FakeTimer:
            instances = []

            def __init__(self, parent=None):
                self.parent = parent
                self.timeout = FakeSignal()
                self.single_shot = False
                self.delay = None
                FakeTimer.instances.append(self)

            def setSingleShot(self, value):  # noqa: N802
                self.single_shot = value

            def start(self, delay):
                self.delay = delay

        class DummyButton:
            def __init__(self):
                self.text = "✓"
                self.enabled = False
                self.style = "changed"

            def setText(self, text):  # noqa: N802
                self.text = text

            def setEnabled(self, enabled):  # noqa: N802
                self.enabled = enabled

            def setStyleSheet(self, style):  # noqa: N802
                self.style = style

        button = DummyButton()
        with mock.patch.object(result_card, "QTimer", FakeTimer):
            result_card._flash_reset(button, "复制", "reset-style", 延迟毫秒=50)
        timer = FakeTimer.instances[-1]
        self.assertIs(timer.parent, button)
        self.assertTrue(timer.single_shot)
        self.assertEqual(timer.delay, 50)
        timer.timeout.callback()
        self.assertEqual((button.text, button.enabled, button.style), ("复制", True, "reset-style"))


if __name__ == "__main__":
    unittest.main()
