"""真实报错回归基准集。

和 test_entries 的区别：那边的输入是词条自己的干净 pattern，只能证明「词条和
pattern 自洽」；这里的输入是从真实终端、编译器、构建日志里摘下来的原文，带
路径、行号、多行堆栈、中文夹英文这些噪声，用来证明「用户真的这么贴进来也能认」。

改词库后这套必须全绿。某条跑偏时先判断是词条该改还是期望写错了，不要直接
删用例——删用例等于把已经会的东西又忘了。
"""

import json
import unittest
from pathlib import Path

from errsplain.database import load_entries
from errsplain.matcher import match

CASES_PATH = Path(__file__).resolve().parent / "data" / "regression_cases.json"

# 最低可信分。低于这个分即使 top1 蒙对，也说明是靠模糊相似蹭上去的，不算稳。
MIN_SCORE = 0.6


class TestRegressionCorpus(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = json.loads(CASES_PATH.read_text(encoding="utf-8"))
        cls.cases = cls.data["cases"]
        cls.entries = load_entries()

    def test_every_case_lands_on_expected_entry(self):
        """每条真实报错的 top1 必须是人工核对过的那个词条。"""
        failures = []
        for case in self.cases:
            results = match(case["error"], self.entries, top_k=3, threshold=0.45)
            if not results:
                failures.append(f"  {case['name']}：完全没匹配上")
                continue
            top = results[0]
            if top.entry.id not in case["expect"]:
                runners = "  ".join(
                    f"{m.entry.id}:{m.score:.2f}" for m in results[1:]
                )
                failures.append(
                    f"  {case['name']}：期望 {' / '.join(case['expect'])}，"
                    f"实际 {top.entry.id}({top.score:.2f})"
                    + (f"，次选 {runners}" if runners else "")
                )
        if failures:
            self.fail(
                f"基准集 {len(failures)}/{len(self.cases)} 条跑偏：\n"
                + "\n".join(failures)
            )

    def test_scores_are_not_marginal(self):
        """命中的分数不能贴着阈值，否则词库一动就翻。"""
        weak = []
        for case in self.cases:
            results = match(case["error"], self.entries, top_k=1, threshold=0.45)
            if results and results[0].entry.id in case["expect"]:
                if results[0].score < MIN_SCORE:
                    weak.append(f"  {case['name']}：{results[0].score:.2f}")
        if weak:
            self.fail(
                f"这些用例虽然命中了但分数低于 {MIN_SCORE}，匹配依据太虚：\n"
                + "\n".join(weak)
            )

    def test_expected_ids_exist(self):
        """词条被改名或删掉时，基准集要立刻报错，而不是悄悄失效。"""
        known = {e.id for e in self.entries}
        missing = [
            f"  {case['name']} -> {entry_id}"
            for case in self.cases
            for entry_id in case["expect"]
            if entry_id not in known
        ]
        if missing:
            self.fail("基准集引用了词库里不存在的词条：\n" + "\n".join(missing))

    def test_case_count_not_shrinking(self):
        """防止为了让测试变绿而删用例。加用例请同步抬高这个下限。"""
        self.assertGreaterEqual(
            len(self.cases), 210, f"基准集只剩 {len(self.cases)} 条，不该少于 210"
        )

    def test_case_names_are_unique(self):
        names = [case["name"] for case in self.cases]
        duplicated = {n for n in names if names.count(n) > 1}
        self.assertEqual(duplicated, set(), f"基准集有重名用例：{duplicated}")

    def test_error_texts_are_not_empty(self):
        for case in self.cases:
            with self.subTest(case=case["name"]):
                self.assertTrue(case["error"].strip(), "报错原文是空的")
                self.assertTrue(case["expect"], "没有写期望词条")


if __name__ == "__main__":
    unittest.main()
