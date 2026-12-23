"""置信度校准测试：展示映射与排序分分离，防止弱候选被抬成高置信度。"""

import io
import json
import unittest
from contextlib import redirect_stdout

from errsplain.cli import _to_dict, _meta_dots, main as cli_main
from errsplain.database import load_entries
from errsplain.matcher import (
    Match,
    _calibrated_confidence_score,
    match,
    suggest,
)


class TestCalibratedConfidenceMapping(unittest.TestCase):
    """纯函数边界：长原文精确命中为高，短/别名/非精确保持中低。"""

    def test_long_exact_pattern_enters_high(self):
        # 13 字起步 0.78，40 字封顶 0.96；即使原始排序分只有 0.72 也进高置信度。
        self.assertGreaterEqual(_calibrated_confidence_score(0.72, True, 13), 0.75)
        self.assertAlmostEqual(_calibrated_confidence_score(0.63, True, 19), 0.825, places=4)
        self.assertAlmostEqual(_calibrated_confidence_score(0.72, True, 40), 0.96, places=4)
        self.assertAlmostEqual(_calibrated_confidence_score(0.70, True, 80), 0.96, places=4)

    def test_short_exact_pattern_stays_medium(self):
        # 短 pattern 原始分可能因模糊/关键词叠到 1.0，但展示置信度封顶 0.74。
        for length in (0, 1, 5, 10, 12):
            score = _calibrated_confidence_score(1.0, True, length)
            self.assertGreaterEqual(score, 0.45)
            self.assertLess(score, 0.75)
        self.assertAlmostEqual(_calibrated_confidence_score(1.0, True, 0), 0.56, places=4)
        self.assertAlmostEqual(_calibrated_confidence_score(1.0, True, 12), 0.74, places=4)

    def test_non_exact_never_high(self):
        self.assertAlmostEqual(_calibrated_confidence_score(0.95, False, 40), 0.74, places=4)
        self.assertAlmostEqual(_calibrated_confidence_score(0.30, False, 0), 0.30, places=4)
        self.assertLess(_calibrated_confidence_score(0.30, False, 0), 0.45)


class TestConfidenceIntegration(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.entries = load_entries(include_user=False)

    def _top(self, query: str) -> Match:
        results = match(query, self.entries, top_k=1, threshold=0.45)
        self.assertTrue(results, f"没有匹配：{query!r}")
        return results[0]

    def test_long_exact_previously_below_075_now_high(self):
        """5 条长 pattern 精确命中此前原始分 0.633~0.748，校准后全部进入高置信度。"""
        cases = [
            ("ERROR 1146 (42S02): Table 'shop.users' doesn't exist", "sql-table-doesnt-exist"),
            ("LogModuleManager: Warning: ModuleManager: Module 'MyPlugin' not found", "unreal-missing-module"),
            ("** Error: (vsim-3173) Entity 'work.adder' not found.", "vhdl-entity-not-found"),
            ("make[1]: *** [CMakeFiles/app.dir/main.c.o] Error 1", "cpp-make-target-failed"),
            ("main: main.c:42: insert: Assertion `head != NULL' failed.\nAborted (core dumped)", "c-assertion-failed"),
        ]
        for query, expected in cases:
            top = self._top(query)
            self.assertEqual(top.entry.id, expected)
            self.assertTrue(top.exact, query)
            self.assertGreater(top.pattern_len, 12, query)
            self.assertLess(top.score, 0.75, f"原始排序分应保持不变：{query!r}")
            self.assertGreaterEqual(top.confidence_score, 0.75, query)
            self.assertEqual(top.confidence, "高", query)

    def test_noisy_log_with_long_exact_is_high(self):
        query = "运行程序时报错：ModuleNotFoundError: No module named 'flask'，请问是什么原因，怎么解决？"
        top = self._top(query)
        self.assertEqual(top.entry.id, "python-modulenotfound")
        self.assertEqual(top.confidence, "高")
        self.assertGreaterEqual(top.confidence_score, 0.75)

    def test_short_exact_and_oral_alias_stay_medium(self):
        cases = [
            ("KeyError: 'user_id'", "python-key-error"),
            ("Cannot GET /api/users", "express-cannot-get"),
            ("段错误", "cpp-segmentation-fault"),
            ("端口被占用", "general-port-in-use"),
        ]
        for query, expected in cases:
            top = self._top(query)
            self.assertEqual(top.entry.id, expected, query)
            self.assertTrue(top.exact, query)
            self.assertEqual(top.confidence, "中", query)
            self.assertLess(top.confidence_score, 0.75, query)
            self.assertGreaterEqual(top.confidence_score, 0.45, query)

    def test_fuzzy_and_weak_candidates_stay_medium_or_low(self):
        top = self._top("找不到包")
        self.assertEqual(top.entry.id, "csharp-nuget-nu1101")
        self.assertFalse(top.exact)
        self.assertEqual(top.confidence, "中")
        self.assertLess(top.confidence_score, 0.75)

        weak = suggest("Cannot read properties of undefind", self.entries, top_k=3)
        self.assertTrue(weak)
        self.assertTrue(all(m.confidence == "低" for m in weak))
        self.assertTrue(all(m.confidence_score < 0.45 for m in weak))

    def test_cli_json_and_dots_share_calibrated_mapping(self):
        top = self._top("ERROR 1146 (42S02): Table 'shop.users' doesn't exist")
        payload = _to_dict(top)
        self.assertEqual(payload["confidence"], "高")
        self.assertGreaterEqual(payload["confidence_score"], 0.75)
        self.assertLess(payload["score"], 0.75)
        self.assertEqual(_meta_dots(top), "●●●")

        buf = io.StringIO()
        with redirect_stdout(buf):
            rc = cli_main(["--json", "--no-context", "ERROR 1146 (42S02): Table 'shop.users' doesn't exist"])
        self.assertEqual(rc, 0)
        parsed = json.loads(buf.getvalue())
        self.assertEqual(parsed[0]["confidence"], payload["confidence"])
        self.assertEqual(parsed[0]["confidence_score"], payload["confidence_score"])

    def test_sort_score_untouched_by_confidence_mapping(self):
        results = match("Permission denied: /var/log/app.log", self.entries, top_k=3)
        self.assertTrue(results)
        # 原始排序分仍单调不增，展示映射不反向参与排序。
        self.assertEqual(
            [m.score for m in results],
            sorted((m.score for m in results), reverse=True),
        )


if __name__ == "__main__":
    unittest.main()