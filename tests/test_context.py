"""上下文感知（技术栈探测 + 排序加分）测试。"""

import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from errsplain import context
from errsplain.cli import build_parser
from errsplain.matcher import match, suggest
from errsplain.models import Entry


def _entry(entry_id: str, category: str, pattern: str) -> Entry:
    return Entry(
        id=entry_id,
        category=category,
        title=f"{category} 下的一个问题",
        patterns=(pattern,),
        meaning="这是用中文写的一句人话解释。",
    )


class TestDetectStack(unittest.TestCase):
    def setUp(self):
        context.clear_cache()

    def tearDown(self):
        context.clear_cache()

    def _dir(self, *names: str) -> str:
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        for name in names:
            path = Path(tmp.name) / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text("x", encoding="utf-8")
        return tmp.name

    def test_package_json_means_node(self):
        stack = context.detect_stack(self._dir("package.json"), parents=0)
        self.assertIn("node", stack)
        self.assertIn("npm", stack)

    def test_pyproject_means_python(self):
        stack = context.detect_stack(self._dir("pyproject.toml"), parents=0)
        self.assertIn("python", stack)

    def test_pom_means_java(self):
        stack = context.detect_stack(self._dir("pom.xml"), parents=0)
        self.assertIn("java", stack)
        self.assertIn("maven", stack)

    def test_marker_in_parent_directory(self):
        root = self._dir("pom.xml", "src/Main.java")
        stack = context.detect_stack(os.path.join(root, "src"))
        self.assertIn("java", stack)

    def test_parents_zero_ignores_parent_markers(self):
        root = self._dir("pom.xml", "src/notes.txt")
        stack = context.detect_stack(os.path.join(root, "src"), parents=0)
        self.assertNotIn("maven", stack)

    def test_single_stray_file_does_not_boost(self):
        """Python 项目里孤零零一个 .js 文件不该让 node 压过 python。"""
        stack = context.detect_stack(self._dir("pyproject.toml", "a.js"), parents=0)
        self.assertIn("python", stack)
        self.assertNotIn("node", stack)

    def test_repeated_extension_boosts(self):
        stack = context.detect_stack(self._dir("main.go", "util.go"), parents=0)
        self.assertIn("go", stack)

    def test_empty_directory(self):
        self.assertEqual(context.detect_stack(self._dir(), parents=0), frozenset())

    def test_more_project_markers_detected(self):
        stack = context.detect_stack(
            self._dir("Package.swift", "mix.exs", "build.sbt", "compile_commands.json"),
            parents=0,
        )
        for name in ("swift", "ios", "elixir", "scala", "c", "cpp"):
            self.assertIn(name, stack)

    def test_scan_skips_entry_whose_is_file_raises(self):
        class 坏项:
            name = "bad.go"

            def is_file(self):
                raise OSError("权限不足")

        class 好项:
            def __init__(self, name):
                self.name = name

            def is_file(self):
                return True

        class 假扫描:
            def __enter__(self):
                return iter([坏项(), 好项("main.py"), 好项("util.py")])

            def __exit__(self, *a):
                return False

        with patch.object(context.os, "scandir", return_value=假扫描()):
            cats = context._detect(self._dir(), 0)
        self.assertIn("python", cats)

    def test_missing_directory_returns_empty(self):
        gone = os.path.join(tempfile.gettempdir(), "errsplain-不存在的目录")
        self.assertEqual(context.detect_stack(gone, parents=0), frozenset())

    def test_env_switch_off(self):
        for value in ("1", "true", "YES", "on"):
            with self.subTest(value=value), patch.dict(
                os.environ, {"ERRSPLAIN_NO_CONTEXT": value}
            ):
                stack = context.detect_stack(self._dir("package.json"), parents=0)
                self.assertEqual(stack, frozenset())

    def test_negative_parents_treated_as_zero(self):
        root = self._dir("pom.xml", "src/notes.txt")
        stack = context.detect_stack(os.path.join(root, "src"), parents=-5)
        self.assertNotIn("maven", stack)

    def test_huge_parents_is_clamped(self):
        """超大 parents 不能一路扫到上层目录，且在 8 层处封顶。"""
        层级 = [f"d{i}" for i in range(12)]
        files = ["pom.xml", *[f"{'/'.join(层级[:i + 1])}/notes.txt" for i in range(12)]]
        root = self._dir(*files)
        leaf = os.path.join(root, *层级)
        stack = context.detect_stack(leaf, parents=10**9)
        self.assertNotIn("maven", stack)
        self.assertEqual(stack, context.detect_stack(leaf, parents=context._MAX_PARENTS))

    def test_non_numeric_parents_falls_back_to_default(self):
        root = self._dir("pom.xml", "src/notes.txt")
        stack = context.detect_stack(os.path.join(root, "src"), parents="bad")  # type: ignore[arg-type]
        self.assertIn("maven", stack)


class TestContextBoost(unittest.TestCase):
    """加分只调序，不改「算不算命中」。"""

    def setUp(self):
        self.entries = [
            _entry("java-port-in-use", "java", "address already in use"),
            _entry("python-port-in-use", "python", "address already in use"),
        ]
        self.query = "address already in use"

    def test_plain_order_falls_back_to_id(self):
        hits = match(self.query, self.entries, top_k=2)
        self.assertEqual([m.entry.id for m in hits], ["java-port-in-use", "python-port-in-use"])

    def test_boost_reorders_and_records_reason(self):
        hits = match(self.query, self.entries, top_k=2, boost_categories={"python"})
        self.assertEqual(hits[0].entry.id, "python-port-in-use")
        self.assertIn("贴合当前目录的技术栈", hits[0].reasons)

    def test_boosted_score_is_higher(self):
        plain = {m.entry.id: m.score for m in match(self.query, self.entries, top_k=2)}
        boosted = {
            m.entry.id: m.score
            for m in match(self.query, self.entries, top_k=2, boost_categories={"python"})
        }
        self.assertAlmostEqual(
            boosted["python-port-in-use"], plain["python-port-in-use"] + 0.06, places=6
        )
        self.assertEqual(boosted["java-port-in-use"], plain["java-port-in-use"])

    def test_boost_never_adds_or_removes_candidates(self):
        for query in ("address already", "address", "already in use"):
            for threshold in (0.0, 0.1, 0.22, 0.5):
                with self.subTest(query=query, threshold=threshold):
                    plain = match(query, self.entries, top_k=5, threshold=threshold)
                    boosted = match(
                        query,
                        self.entries,
                        top_k=5,
                        threshold=threshold,
                        boost_categories={"python"},
                    )
                    self.assertEqual(
                        {m.entry.id for m in plain}, {m.entry.id for m in boosted}
                    )

    def test_boost_does_not_create_match_for_gibberish(self):
        self.assertEqual(
            match("zzzz qqqq xxxx", self.entries, boost_categories={"python"}), []
        )

    def test_boost_wins_inside_the_same_score_bucket(self):
        """加分后落进同一个 0.01 分桶时，上下文仍然优先。

        同分排序是「先按 0.01 分桶，桶内看 pattern 长度」。0.06 的加分偶尔正好
        落进和对手同一个桶里，这时必须靠上下文这一位把它顶上去，否则加分白加。
        """
        query = "address already in use by another process"
        长 = Entry(
            id="docker-long",
            category="docker",
            title="端口被占用",
            patterns=("address already in use",),
            meaning="端口被别的进程占了。",
            tags=("端口", "占用"),
        )
        短 = Entry(
            id="python-short",
            category="python",
            title="端口被占用",
            patterns=("address already in",),
            meaning="端口被别的进程占了。",
            tags=("端口", "占用"),
        )
        plain = match(query, [长, 短], top_k=2)
        self.assertEqual(plain[0].entry.id, "docker-long")
        分 = {m.entry.id: m.score for m in plain}
        # 前提：短的那条加了 0.06 之后，和长的那条落在同一个分桶
        self.assertEqual(round(分["docker-long"], 2), round(分["python-short"] + 0.06, 2))
        boosted = match(query, [长, 短], top_k=2, boost_categories={"python"})
        self.assertEqual(boosted[0].entry.id, "python-short")

    def test_suggest_passes_boost_through(self):
        hits = suggest(self.query, self.entries, boost_categories={"python"})
        self.assertTrue(hits)
        self.assertEqual(hits[0].entry.id, "python-port-in-use")


class TestCliFlag(unittest.TestCase):
    def test_no_context_flag_parsed(self):
        args = build_parser().parse_args(["--no-context", "boom"])
        self.assertTrue(args.no_context)

    def test_default_is_context_on(self):
        args = build_parser().parse_args(["boom"])
        self.assertFalse(args.no_context)


class TestParentsOverflow(unittest.TestCase):
    def test_non_finite_parents_falls_back_to_default(self):
        import shutil

        dir_path = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, dir_path, True)
        (dir_path / "package.json").write_text("{}", encoding="utf-8")
        stack = context.detect_stack(dir_path, parents=float("inf"))
        self.assertIn("node", stack)
