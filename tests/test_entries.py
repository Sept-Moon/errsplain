"""词库质量与加载校验：字段、重复数据、覆盖语义和匹配护栏。"""

import itertools
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from errsplain.database import DatasetError, load_entries, load_entries_with_overrides
from errsplain.matcher import match
from errsplain.models import normalize, validate_entry


class TestAnchoredPatternValidation(unittest.TestCase):
    """锚定 pattern（`^` 开头）的长度校验：短词合法，空锚定非法。"""

    @staticmethod
    def _entry(pattern):
        return {
            "id": "anchor-probe",
            "category": "general",
            "title": "探针",
            "patterns": [pattern],
            "meaning": "解释",
        }

    def test_anchored_short_pattern_is_valid(self):
        """锚定只做整句比较，两字短语（如「死锁」）也应通过。"""
        self.assertEqual(validate_entry(self._entry("^死锁")), [])

    def test_short_pattern_still_rejected(self):
        """不带锚定的短词仍要拒绝，否则会当子串到处误命中。"""
        self.assertTrue(validate_entry(self._entry("死锁")))

    def test_bare_anchor_is_rejected(self):
        self.assertTrue(validate_entry(self._entry("^")))


class TestDatasetQuality(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.entries = load_entries()
        data_path = (
            Path(__file__).resolve().parents[1]
            / "errsplain"
            / "data"
            / "entries.json"
        )
        cls.raw_entries = json.loads(data_path.read_text(encoding="utf-8"))["entries"]

    def test_every_entry_matches_itself(self):
        """每条词条至少有一个 pattern 能命中自己（进 top 3）。"""
        bad = []
        for e in self.entries:
            # 锚定 pattern 以 `^` 开头，`^` 只是标记不是内容，比对时要去掉
            hit = any(
                any(m.entry.id == e.id for m in match(pat.lstrip("^"), self.entries, top_k=3))
                for pat in e.patterns
            )
            if not hit:
                bad.append(e.id)
        self.assertEqual(bad, [], f"这些词条无法命中自己: {bad}")

    def test_no_duplicate_ids(self):
        """直接检查原始 JSON，不能检查已被加载器去重后的列表。"""
        ids = [e["id"] for e in self.raw_entries]
        self.assertEqual(len(ids), len(set(ids)), "存在重复的 id")

    def test_no_duplicate_patterns_within_entry(self):
        for e in self.raw_entries:
            with self.subTest(entry=e["id"]):
                patterns = [normalize(p) for p in e["patterns"]]
                self.assertEqual(
                    len(patterns), len(set(patterns)), "条目内存在重复 pattern"
                )

    def test_no_identical_pattern_sets(self):
        """不同词条共用完全相同的一组 pattern，通常意味着重复收录。"""
        by_patterns = {}
        for e in self.raw_entries:
            key = tuple(sorted(normalize(p) for p in e["patterns"]))
            by_patterns.setdefault(key, []).append(e["id"])
        duplicates = [ids for ids in by_patterns.values() if len(ids) > 1]
        self.assertEqual(duplicates, [], f"存在完全重复的词条 patterns: {duplicates}")

    def test_no_heavily_overlapping_pattern_sets(self):
        """两条词条的 pattern 集合重合度超过一半，基本就是把同一个错误收了两遍。

        典型例子：曾经同时存在 cuda-out-of-memory 和 torch-cuda-oom，后者的
        三条 pattern 全被前者覆盖，永远轮不到它排第一，对用户只是一条重复噪音。

        阈值取 0.5 而不是 1.0：完全相同的集合由上一个测试负责，但「三条里两条
        相同」这种漏网情况同样意味着有一条是死的。通用条与专业条之间通常只
        共享一两条 pattern，Jaccard 远低于 0.5，不会被挡住。
        """
        集合 = {
            e["id"]: {normalize(p) for p in e["patterns"] if p.strip()}
            for e in self.raw_entries
        }
        过界 = []
        for a, b in itertools.combinations(sorted(集合), 2):
            sa, sb = 集合[a], 集合[b]
            if not sa or not sb:
                continue
            j = len(sa & sb) / len(sa | sb)
            if j >= 0.5:
                过界.append((round(j, 2), a, b))
        self.assertEqual(过界, [], f"这些词条的 pattern 高度重合，可能重复收录: {过界}")

    def test_field_schema(self):
        for e in self.raw_entries:
            with self.subTest(entry=e["id"]):
                for key in ("id", "category", "title", "meaning", "note"):
                    self.assertIsInstance(e[key], str, f"{key} 必须是字符串")
                for key in ("patterns", "causes", "fixes", "tags"):
                    self.assertIsInstance(e[key], list, f"{key} 必须是数组")
                    self.assertTrue(
                        all(isinstance(item, str) for item in e[key]),
                        f"{key} 的元素必须是字符串",
                    )

    def test_every_entry_has_meaningful_content(self):
        for e in self.entries:
            with self.subTest(entry=e.id):
                self.assertTrue(e.meaning.strip(), f"{e.id} 缺 meaning")
                self.assertGreaterEqual(len(e.title), 2, f"{e.id} title 过短")
                self.assertTrue(e.patterns, f"{e.id} 无 pattern")

    def test_no_harmful_generic_patterns(self):
        """这些词太常见，放在 pattern 里会让无关报错误命中。"""
        banned = {
            "traceback (most recent call last)",
            "because",
            "is null",
            "expected",
            "found",
            "relation",
            "upstream",
            "no such file or directory",
        }
        violations = []
        for e in self.entries:
            for pat in e.patterns:
                if normalize(pat) in banned:
                    violations.append(f"{e.id}: {pat!r}")
        self.assertEqual(violations, [], f"发现有害泛化 pattern: {violations}")

    def test_dataset_size(self):
        """词条数量只增不减的护栏。"""
        self.assertGreaterEqual(len(self.entries), 283)


class TestDatasetLoading(unittest.TestCase):
    @staticmethod
    def _entry(title="标题", pattern="unique error"):
        return {
            "id": "same-id",
            "category": "python",
            "title": title,
            "patterns": [pattern],
            "meaning": "解释",
            "causes": [],
            "fixes": [],
            "tags": [],
            "note": "",
        }

    @staticmethod
    def _write(path, entries):
        path.write_text(
            json.dumps({"version": "1", "entries": entries}, ensure_ascii=False),
            encoding="utf-8",
        )

    def test_duplicate_builtin_ids_rejected(self):
        with tempfile.TemporaryDirectory() as td:
            path = Path(td) / "entries.json"
            self._write(path, [self._entry(), self._entry("重复")])
            with self.assertRaisesRegex(DatasetError, "id 重复"):
                load_entries(builtin=path, include_user=False)

    def test_duplicate_user_ids_rejected(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            builtin = root / "builtin.json"
            user = root / "user.json"
            self._write(builtin, [self._entry()])
            self._write(user, [self._entry(), self._entry("重复")])
            with patch("errsplain.database._USER_DATA", user):
                with self.assertRaisesRegex(DatasetError, "id 重复"):
                    load_entries(builtin=builtin, include_user=True)

    def test_user_entry_overrides_builtin(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            builtin = root / "builtin.json"
            user = root / "user.json"
            self._write(builtin, [self._entry("内置")])
            self._write(user, [self._entry("用户覆盖")])
            with patch("errsplain.database._USER_DATA", user):
                entries = load_entries(builtin=builtin, include_user=True)
            self.assertEqual(len(entries), 1)
            self.assertEqual(entries[0].title, "用户覆盖")

    def test_override_ids_reported(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            builtin = root / "builtin.json"
            user = root / "user.json"
            self._write(builtin, [self._entry("内置")])
            self._write(user, [self._entry("用户覆盖")])
            with patch("errsplain.database._USER_DATA", user):
                entries, overrides = load_entries_with_overrides(
                    builtin=builtin, include_user=True
                )
            self.assertEqual(len(entries), 1)
            self.assertEqual(overrides, ["same-id"])

    def test_no_override_when_user_only(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            builtin = root / "builtin.json"
            user = root / "user.json"
            self._write(builtin, [self._entry("内置")])
            other = self._entry("用户独有")
            other["id"] = "user-only"
            self._write(user, [other])
            with patch("errsplain.database._USER_DATA", user):
                entries, overrides = load_entries_with_overrides(
                    builtin=builtin, include_user=True
                )
            self.assertEqual(len(entries), 2)
            self.assertEqual(overrides, [])

    def test_bom_json_accepted(self):
        with tempfile.TemporaryDirectory() as td:
            path = Path(td) / "entries.json"
            payload = json.dumps(
                {"version": "1", "entries": [self._entry()]}, ensure_ascii=False
            ).encode("utf-8")
            path.write_bytes(b"\xef\xbb\xbf" + payload)
            entries = load_entries(builtin=path, include_user=False)
            self.assertEqual(len(entries), 1)

    def test_read_error_is_dataset_error(self):
        with tempfile.TemporaryDirectory() as td:
            path = Path(td) / "entries.json"
            self._write(path, [self._entry()])
            with patch("pathlib.Path.read_text", side_effect=OSError("模拟读取失败")):
                with self.assertRaisesRegex(DatasetError, "读取失败"):
                    load_entries(builtin=path, include_user=False)

    def test_missing_required_file_rejected(self):
        with tempfile.TemporaryDirectory() as td:
            path = Path(td) / "nope.json"
            with self.assertRaisesRegex(DatasetError, "词库文件不存在"):
                load_entries(builtin=path, include_user=False)

    def test_broken_json_rejected(self):
        with tempfile.TemporaryDirectory() as td:
            path = Path(td) / "entries.json"
            path.write_text("{ not valid json", encoding="utf-8")
            with self.assertRaisesRegex(DatasetError, "JSON 解析失败"):
                load_entries(builtin=path, include_user=False)

    def test_wrong_shape_rejected(self):
        with tempfile.TemporaryDirectory() as td:
            path = Path(td) / "entries.json"
            path.write_text('{"version": "1"}', encoding="utf-8")
            with self.assertRaisesRegex(DatasetError, "格式错误"):
                load_entries(builtin=path, include_user=False)

    def test_short_pattern_rejected(self):
        """归一化后短于 4 个字符的 pattern 会被加载器拒绝。"""
        with tempfile.TemporaryDirectory() as td:
            path = Path(td) / "entries.json"
            self._write(path, [self._entry(pattern="err")])
            with self.assertRaisesRegex(DatasetError, "短于 4 个字符"):
                load_entries(builtin=path, include_user=False)


class TestAliasesValidation(unittest.TestCase):
    """口语别名的校验：太短或太泛的别名会把所有报错都吸走，必须挡住。"""

    @staticmethod
    def _entry(**覆盖):
        基础 = {
            "id": "a-b",
            "category": "general",
            "title": "标题",
            "patterns": ["unique error text"],
            "meaning": "解释",
            "causes": [],
            "fixes": [],
            "tags": [],
            "note": "",
        }
        基础.update(覆盖)
        return 基础

    def test_valid_aliases_accepted(self):
        self.assertEqual(validate_entry(self._entry(aliases=["段错误", "死循环"])), [])

    def test_alias_shorter_than_two_rejected(self):
        问题 = validate_entry(self._entry(aliases=["错"]))
        self.assertTrue(any("短于 2" in p for p in 问题), 问题)

    def test_banned_alias_rejected(self):
        问题 = validate_entry(self._entry(aliases=["错误"]))
        self.assertTrue(any("太泛化" in p for p in 问题), 问题)

    def test_aliases_must_be_list(self):
        问题 = validate_entry(self._entry(aliases="段错误"))
        self.assertTrue(any("aliases 必须是数组" in p for p in 问题), 问题)

    def test_empty_alias_rejected(self):
        问题 = validate_entry(self._entry(aliases=["  "]))
        self.assertTrue(any("非空字符串" in p for p in 问题), 问题)

    def test_entry_without_aliases_still_valid(self):
        self.assertEqual(validate_entry(self._entry()), [])


if __name__ == "__main__":
    unittest.main()
