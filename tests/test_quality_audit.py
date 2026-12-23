"""质量体检回归：pattern 卫生、重复模式、过泛 pattern 与字段完整性。

这些用例对应 2026-12 全库质量体检中修过的问题，防止后续扩充时复发。
"""

import re
import unittest
from collections import defaultdict

from errsplain.database import load_entries
from errsplain.matcher import match
from errsplain.models import normalize


class TestPatternHygiene(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.entries = load_entries(include_user=False)

    def test_跨词条不存在重复的归一化_pattern(self):
        owners = defaultdict(list)
        for e in self.entries:
            for p in e.patterns:
                owners[normalize(p)].append(e.id)
        重复 = {k: v for k, v in owners.items() if len(v) > 1}
        self.assertEqual(重复, {}, f"以下 pattern 在多个词条里重复: {重复}")

    def test_通配_pattern_里不残留正则转义反斜杠(self):
        坏 = [
            (e.id, p)
            for e in self.entries
            for p in e.patterns
            if ".*" in p and "\\" in p
        ]
        self.assertEqual(坏, [], f"含 .* 的 pattern 里混进反斜杠会匹配不到: {坏}")

    def test_pattern_里没有正则转义风格的转义符(self):
        模式 = re.compile(r"\\[\[\]\(\)\.]")
        坏 = [(e.id, p) for e in self.entries for p in e.patterns if 模式.search(p)]
        self.assertEqual(坏, [], f"pattern 把正则转义写法当成了字面量: {坏}")

    def test_pattern_首尾无空白且没有连续空格(self):
        坏 = [
            (e.id, p)
            for e in self.entries
            for p in e.patterns
            if p != p.strip() or "  " in p
        ]
        self.assertEqual(坏, [], f"pattern 空白异常: {坏}")

    def test_tags_无大小写重复且无首尾空白(self):
        坏 = []
        for e in self.entries:
            小写 = [t.lower() for t in e.tags]
            if len(set(小写)) != len(小写) or any(t != t.strip() or not t for t in e.tags):
                坏.append((e.id, e.tags))
        self.assertEqual(坏, [], f"tags 有重复或空白: {坏}")

    def test_每条词条字段达到最低完整度(self):
        坏 = [
            (e.id, len(e.causes), len(e.fixes), len(e.tags))
            for e in self.entries
            if not e.meaning.strip()
            or not e.note.strip()
            or len(e.causes) < 2
            or len(e.fixes) < 3
            or len(e.tags) < 3
        ]
        self.assertEqual(坏, [], f"字段不达标: {坏}")


class TestFixedPatternsMatch(unittest.TestCase):
    """体检修过的 pattern 必须真的能命中目标报错。"""

    @classmethod
    def setUpClass(cls):
        cls.entries = load_entries(include_user=False)

    def _top_ids(self, 文本):
        r = match(文本, self.entries, top_k=3, threshold=0.45)
        return [m.entry.id for m in r]

    def _top1(self, 文本):
        ids = self._top_ids(文本)
        return ids[0] if ids else None

    def test_反斜杠修正后的_pattern_能命中(self):
        用例 = [
            ("Context [/app] startup failed", "tomcat-startup-failed"),
            ("already defined in main.obj", "cpp-lnk2005"),
            ("bash: ./run.sh: Permission denied", "linux-script-not-executable"),
            ("L6218E: Undefined symbol foo (referred from bar.o).", "arm-l6218e-undefined-symbol"),
        ]
        for 文本, 期望 in 用例:
            with self.subTest(文本=文本):
                self.assertIn(期望, self._top_ids(文本))

    def test_收紧后的_pattern_能命中(self):
        用例 = [
            ("cannot use x (variable of type int) as string value in argument to f", "go-type-mismatch"),
            ("Test Suites: 1 failed, 2 total", "jest-test-failed"),
            ("Cookie \"session\" was rejected", "browser-cookie-rejected"),
            ("The named parameter 'id' is required", "dart-required-argument-missing"),
            ("Expected 3 arguments, but got 1", "ts-2554-arg-count"),
            (
                "Provisioning profile \"dev.mobileprovision\" doesn't include the currently selected device \"iPhone\"",
                "ios-provisioning-profile",
            ),
        ]
        for 文本, 期望 in 用例:
            with self.subTest(文本=文本):
                self.assertEqual(self._top1(文本), 期望)


class TestBenignNotHijacked(unittest.TestCase):
    """正常输出不能被失败类词条接管（体检发现的普通文本误命中）。"""

    @classmethod
    def setUpClass(cls):
        cls.entries = load_entries(include_user=False)

    def test_通过的测试汇总不命中失败词条(self):
        文本列表 = [
            "Test Suites: 3 passed, 3 total",
            "Ran 496 tests in 159.421s\n\nOK",
        ]
        for 文本 in 文本列表:
            with self.subTest(文本=文本):
                r = match(文本, self.entries, top_k=3, threshold=0.45)
                self.assertEqual(r, [], f"正常输出被误命中: {[(m.entry.id, m.score) for m in r]}")

    def test_普通文本不命中报错词条(self):
        # 体检中 115 条普通文本里最后 3 条误命中：前端启动日志、电影名、配置文件读取记录
        文本列表 = [
            "Starting development server: http://localhost:5173/",
            "Access denied is a movie title.",
            "已读取配置文件，共 12 项设置。",
        ]
        for 文本 in 文本列表:
            with self.subTest(文本=文本):
                r = match(文本, self.entries, top_k=3, threshold=0.45)
                self.assertEqual(r, [], f"普通文本被误命中: {[(m.entry.id, m.score) for m in r]}")

    def test_收紧后的三条仍能命中真实报错(self):
        用例 = [
            ("Starting development server at http://127.0.0.1:8000/", "py-dev-server-start"),
            (
                "An error occurred (AccessDenied) when calling the ListBuckets operation",
                "aws-access-denied",
            ),
            ("AccessDenied: Access Denied", "aws-access-denied"),
            ("HTTP Error 500.19 - Internal Server Error", "iis-500-19"),
        ]
        for 文本, 期望 in 用例:
            with self.subTest(文本=文本):
                r = match(文本, self.entries, top_k=3, threshold=0.45)
                self.assertIn(期望, [m.entry.id for m in r])

    def _top1(self, 文本):
        r = match(文本, self.entries, top_k=1, threshold=0.45)
        return r[0].entry.id if r else None


if __name__ == "__main__":
    unittest.main()