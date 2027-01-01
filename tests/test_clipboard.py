"""剪贴板翻译模块测试：判断逻辑、翻译输出、命令分派。"""

import io
import os
import unittest
from contextlib import redirect_stderr, redirect_stdout
from unittest.mock import patch

from errsplain import clipboard
from errsplain.clipboard import looks_like_error, translate
from errsplain.cli import main


class TestLooksLikeError(unittest.TestCase):
    def test_error_keywords(self):
        self.assertTrue(looks_like_error("ModuleNotFoundError: No module named 'x'"))
        self.assertTrue(looks_like_error("fatal: refusing to merge unrelated histories"))
        self.assertTrue(looks_like_error("编译失败：找不到符号"))

    def test_error_codes(self):
        """纯错误码（不含 error 字样）也应识别。"""
        self.assertTrue(looks_like_error("TS2322: Type 'string' is not assignable"))
        self.assertTrue(looks_like_error("EACCES: permission denied"))
        self.assertTrue(looks_like_error("CS1061 'foo' does not contain a definition"))

    def test_plain_text_rejected(self):
        self.assertFalse(looks_like_error("hello world"))
        self.assertFalse(looks_like_error(""))
        self.assertFalse(looks_like_error("今天天气不错，出去走走"))

    def test_source_code_rejected(self):
        code = "def foo():\n    import os\n    return 1\nclass Bar:\n    pass"
        self.assertFalse(looks_like_error(code))

    def test_too_long_rejected(self):
        self.assertFalse(looks_like_error("error " + "x" * 25_000))

    def test_long_log_with_error_at_tail_is_recognized(self):
        """超长构建日志的报错在末尾时仍应提示翻译，而不是被长度阈值直接拒掉。"""
        text = "build log line\n" * 3000 + "fatal: refusing to merge unrelated histories"
        self.assertTrue(looks_like_error(text))


class TestTranslate(unittest.TestCase):
    def test_translates_known_error(self):
        result = translate("fatal: refusing to merge unrelated histories")
        self.assertIsNotNone(result)
        self.assertIn("git", result)
        self.assertIn("试试", result)

    def test_unknown_returns_none(self):
        self.assertIsNone(translate("asdfqwer random nonsense xyz xyz"))

    def test_translates_multiline_log_with_noise(self):
        """带 INFO 噪声的多行日志，先挑报错行再匹配，不能漏翻。"""
        text = (
            "2026-12-06 10:12:03 INFO  启动服务\n"
            "错误: 端口 8080 被占用，无法启动服务\n"
            "2026-12-06 10:12:05 INFO  正在重试\n"
        )
        result = translate(text)
        self.assertIsNotNone(result)
        self.assertIn("8080", result)

    def test_oversized_text_is_truncated_to_tail(self):
        """--force 等绕过 looks_like_error 的入口也不能把超大文本整段送入匹配。"""
        captured: list[str] = []
        tail = "fatal: refusing to merge unrelated histories"

        def fake_pick(text, entries, **kwargs):
            captured.append(text)
            return None

        with patch.object(clipboard, "load_entries", return_value=[]), \
                patch.object(clipboard, "detect_stack", return_value=frozenset()), \
                patch.object(clipboard, "pick_best_line", side_effect=fake_pick), \
                patch.object(clipboard, "match", return_value=[]):
            result = translate("x" * 30_000 + tail)
        self.assertIsNone(result)
        self.assertEqual(len(captured), 1)
        self.assertEqual(len(captured[0]), clipboard._MAX_CLIPBOARD_CHARS)
        self.assertTrue(captured[0].endswith(tail))

    def test_blank_text_returns_none_without_loading_entries(self):
        with patch.object(clipboard, "load_entries", side_effect=AssertionError("不该加载")):
            self.assertIsNone(translate("  \n\t "))


class TestLooksLikeErrorChineseSignals(unittest.TestCase):
    def test_common_chinese_problem_words_detected(self):
        for text in (
            "连接请求超时",
            "栈空间溢出",
            "端口已被占用",
            "无法打开文件",
            "参数非法",
        ):
            with self.subTest(text=text):
                self.assertTrue(clipboard.looks_like_error(text))

    def test_plain_chinese_still_ignored(self):
        self.assertFalse(clipboard.looks_like_error("今天天气不错，去图书馆看书。"))


class TestNotifyDelay(unittest.TestCase):
    def test_valid_seconds_kept(self):
        self.assertEqual(clipboard._notify_delay(2.5), 2.5)
        self.assertEqual(clipboard._notify_delay(0.5), 0.5)

    def test_invalid_seconds_fall_back_to_default(self):
        for value in (True, False, None, "2", float("nan"), float("inf"), -1, 0.1):
            with self.subTest(value=value):
                self.assertEqual(clipboard._notify_delay(value), 6.0)  # type: ignore[arg-type]

    @unittest.skipUnless(clipboard.IS_WINDOWS, "仅 Windows 通知弹窗")
    def test_wait_and_close_polls_until_window_appears(self):
        class FakeUser32:
            def __init__(self):
                self.find_calls = 0
                self.posted = []

            def FindWindowW(self, _cls, _title):
                self.find_calls += 1
                return 77 if self.find_calls >= 3 else 0

            def PostMessageW(self, hwnd, msg, _w, _l):
                self.posted.append((hwnd, msg))

        fake = FakeUser32()
        clock = [0.0]

        def fake_sleep(seconds):
            clock[0] += seconds

        with patch.object(clipboard, "_u32", fake), patch.object(
            clipboard.time, "monotonic", side_effect=lambda: clock[0]
        ), patch.object(clipboard.time, "sleep", side_effect=fake_sleep):
            clipboard._wait_and_close("errsplain · 提示", deadline=0.2)
        self.assertEqual(fake.find_calls, 3)
        self.assertEqual(fake.posted, [(77, clipboard._WM_CLOSE)])

    @unittest.skipUnless(clipboard.IS_WINDOWS, "仅 Windows 通知弹窗")
    def test_wait_and_close_gives_up_at_deadline(self):
        class FakeUser32:
            def __init__(self):
                self.find_calls = 0
                self.posted = []

            def FindWindowW(self, _cls, _title):
                self.find_calls += 1
                return 0

            def PostMessageW(self, *args):
                self.posted.append(args)

        fake = FakeUser32()
        clock = [0.0]

        def fake_sleep(seconds):
            clock[0] += seconds

        with patch.object(clipboard, "_u32", fake), patch.object(
            clipboard.time, "monotonic", side_effect=lambda: clock[0]
        ), patch.object(clipboard.time, "sleep", side_effect=fake_sleep):
            clipboard._wait_and_close("errsplain · 提示", deadline=0.1)
        self.assertEqual(fake.find_calls, 3)
        self.assertEqual(fake.posted, [])


    @unittest.skipUnless(clipboard.IS_WINDOWS, "仅 Windows 剪贴板")
    def test_open_clipboard_retries_on_contention(self):
        from unittest.mock import Mock

        fake = Mock()
        fake.OpenClipboard.side_effect = [0, 0, 1]
        with patch.object(clipboard, "_u32", fake), patch.object(clipboard.time, "sleep") as sleep:
            self.assertTrue(clipboard._open_clipboard_retry())
        self.assertEqual(fake.OpenClipboard.call_count, 3)
        self.assertEqual(sleep.call_count, 2)

    @unittest.skipUnless(clipboard.IS_WINDOWS, "仅 Windows 剪贴板")
    def test_open_clipboard_gives_up_after_retries(self):
        from unittest.mock import Mock

        fake = Mock()
        fake.OpenClipboard.return_value = 0
        with patch.object(clipboard, "_u32", fake), patch.object(clipboard.time, "sleep") as sleep:
            self.assertFalse(clipboard._open_clipboard_retry())
        self.assertEqual(fake.OpenClipboard.call_count, clipboard._OPEN_RETRIES)
        self.assertEqual(sleep.call_count, clipboard._OPEN_RETRIES - 1)


class TestClipCommands(unittest.TestCase):
    def test_clip_help(self):
        buf = io.StringIO()
        with redirect_stdout(buf), redirect_stderr(buf), self.assertRaises(SystemExit) as cm:
            main(["clip", "--help"])
        self.assertEqual(cm.exception.code, 0)
        self.assertIn("剪贴板", buf.getvalue())

    def test_watch_help(self):
        buf = io.StringIO()
        with redirect_stdout(buf), redirect_stderr(buf), self.assertRaises(SystemExit) as cm:
            main(["watch", "--help"])
        self.assertEqual(cm.exception.code, 0)
        self.assertIn("常驻", buf.getvalue())

    def test_watch_rejects_invalid_intervals(self):
        for value in ("nan", "inf", "-inf", "0.1"):
            with self.subTest(value=value):
                buf = io.StringIO()
                with redirect_stderr(buf):
                    rc = main(["watch", f"--interval={value}"])
                self.assertEqual(rc, 2)
                self.assertIn("有限数字", buf.getvalue())

    @unittest.skipUnless(
        clipboard.IS_WINDOWS and os.environ.get("ERRSPLAIN_TEST_REAL_CLIPBOARD") == "1",
        "真实剪贴板集成测试需 Windows 且显式设置 ERRSPLAIN_TEST_REAL_CLIPBOARD=1",
    )
    def test_clipboard_roundtrip(self):
        original = clipboard.get_text()
        try:
            clipboard.set_text("hello clipboard test")
            self.assertEqual(clipboard.get_text(), "hello clipboard test")
        finally:
            clipboard.set_text(original)


if __name__ == "__main__":
    unittest.main()
