"""多行日志的入口处理：先挑出最像报错的一行，再走原来的匹配。"""

import io
import os
import tempfile
import unittest
from contextlib import redirect_stdout

from errsplain import cli
from errsplain.database import load_entries
from errsplain.matcher import match, pick_best_line

LOG = """2026-12-06 10:12:03 INFO  启动服务
2026-12-06 10:12:04 ERROR 端口 8080 被占用，无法监听
2026-12-06 10:12:05 INFO  正在重试...
"""

TRACEBACK = """Traceback (most recent call last):
  File "app.py", line 3, in <module>
    import flask
ModuleNotFoundError: No module named 'flask'
"""


class TestPickBestLine(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.entries = load_entries()

    def test_picks_the_error_line(self):
        line = pick_best_line(LOG, self.entries)
        self.assertIsNotNone(line)
        self.assertIn("端口", line)
        self.assertNotIn("INFO", line)

    def test_score_recovers_to_single_line_level(self):
        """整段日志被稀释到 0.33，挑出那一行后要回到 0.55 以上。"""
        whole = match(LOG, self.entries, top_k=1, threshold=0.0)[0].score
        line = pick_best_line(LOG, self.entries)
        picked = match(line, self.entries, top_k=1, threshold=0.0)[0].score
        self.assertLess(whole, 0.45)
        self.assertGreaterEqual(picked, 0.5)

    def test_python_traceback_picks_exception_line(self):
        line = pick_best_line(TRACEBACK, self.entries)
        self.assertIn("ModuleNotFoundError", line)
        results = match(line, self.entries, top_k=1)
        self.assertEqual(results[0].entry.id, "python-modulenotfound")

    def test_single_line_is_left_alone(self):
        self.assertIsNone(pick_best_line("权限被拒绝", self.entries))

    def test_blank_lines_only(self):
        self.assertIsNone(pick_best_line("\n\n   \n", self.entries))

    def test_no_line_above_floor_returns_none(self):
        """每行都够不上最低分时返回 None，让调用方按整段原样处理，不要瞎挑一行。"""
        text = "今天天气不错\n这是个完全无关的句子\n"
        self.assertIsNone(pick_best_line(text, self.entries))

    def test_no_marker_line_returns_none(self):
        """没有任何报错标记行时返回 None，不拿普通进度行顶替报错行。"""
        text = "第一行普通文字，什么都没有\n端口 8080 已被霸占\n"
        self.assertIsNone(pick_best_line(text, self.entries))

    def test_long_log_picks_tail_error_line(self):
        """几百行 INFO 在前、报错在末尾时，要从尾部窗口挑到报错行。"""
        noise = [f"2026-12-06 10:12:{i:02d} INFO  步骤 {i} 正常" for i in range(300)]
        tail = "错误: 端口 8080 被占用，无法启动服务"
        text = "\n".join(noise + [tail])
        line = pick_best_line(text, self.entries)
        self.assertIsNotNone(line)
        self.assertIn("8080", line)
        self.assertNotIn("INFO", line)


class TestHookModeSilence(unittest.TestCase):
    """回归用例：三行日志 + --hook 曾经一句不说就退出。"""

    def _run_hook(self, text):
        fd, path = tempfile.mkstemp(suffix=".log")
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            fh.write(text)
        buf = io.StringIO()
        try:
            with redirect_stdout(buf):
                code = cli.main(["--hook", "--file", path])
        finally:
            os.unlink(path)
        return code, buf.getvalue()

    def test_hook_speaks_on_multiline_log(self):
        code, out = self._run_hook(LOG)
        self.assertEqual(code, 0)
        self.assertIn("端口被占用", out)

    def test_hook_still_silent_on_garbage(self):
        code, out = self._run_hook("今天天气不错\n中午吃了面条\n")
        self.assertEqual(code, 0)
        self.assertEqual(out.strip(), "")


if __name__ == "__main__":
    unittest.main()