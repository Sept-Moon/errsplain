"""中文查询检索测试。

背景：`matcher._tokens` 的正则是 `[a-z0-9_]+`，中文一个字都抓不到，所以
中文 tags 和中文标题长期不参与打分，中文查询只能靠 pattern 里的中文字面量
偶然撞上。这里用 `_cjk_tokens` 的双字组补上这条路。

本文件同时是中文泛词表（`_CJK_STOPWORDS`）的回归基准：改动那张表、
或者往词库里加中文标题之后，请跑一遍这里。
"""

import unittest

from errsplain.database import load_entries
from errsplain.matcher import _CJK_STOPWORDS, _cjk_tokens, match


class TestCjkTokens(unittest.TestCase):
    def test_bigrams_of_short_phrase(self):
        self.assertEqual(_cjk_tokens("内存溢出"), {"内存", "存溢", "溢出"})

    def test_single_character_is_kept(self):
        self.assertEqual(_cjk_tokens("糟"), {"糟"})

    def test_mixed_text_splits_by_script(self):
        # 汉字连续段各自成组，数字/英文不参与
        self.assertEqual(_cjk_tokens("端口 8080 被占用"), {"端口", "被占", "占用"})

    def test_pure_ascii_yields_nothing(self):
        self.assertEqual(_cjk_tokens("ModuleNotFoundError"), set())

    def test_stopwords_are_two_char_tokens(self):
        # 泛词表里不该出现单字或英文，否则会把正常查询掏空
        for word in _CJK_STOPWORDS:
            self.assertEqual(len(word), 2, word)
            self.assertTrue(all("\u4e00" <= ch <= "\u9fff" for ch in word), word)


class TestChineseQuery(unittest.TestCase):
    """中文口语查询应当命中正确的词条。"""

    @classmethod
    def setUpClass(cls):
        cls.entries = load_entries()

    def _top(self, query, **kwargs):
        results = match(query, self.entries, **kwargs)
        self.assertTrue(results, f"{query!r} 没有命中任何词条")
        return results[0].entry.id

    def test_memory_overflow(self):
        self.assertEqual(self._top("内存溢出"), "java-out-of-memory-heap")

    def test_disk_full(self):
        self.assertEqual(self._top("磁盘空间不足"), "general-disk-full")

    def test_port_in_use(self):
        self.assertIn(
            self._top("端口被占用"),
            {
                "win-port-in-use",
                "docker-port-in-use",
                "nginx-address-in-use",
                "apache-address-in-use",
                "tomcat-port-conflict",
                "spring-port-in-use",
                "compose-port-conflict",
            },
        )

    def test_port_in_use_with_number(self):
        """带端口的说法（"端口 8080 被占用"）也要命中，数字不能把中文切断。"""
        self.assertIn(
            self._top("端口 8080 被占用"),
            {"win-port-in-use", "spring-port-in-use", "apache-address-in-use"},
        )

    def test_gpu_oom(self):
        self.assertEqual(self._top("显存不足"), "cuda-out-of-memory")

    def test_cors(self):
        self.assertEqual(self._top("跨域被拦截"), "fe-cors-blocked")

    def test_jupyter_kernel(self):
        self.assertEqual(self._top("内核挂掉"), "jupyter-kernel-died")

    def test_segmentation_fault(self):
        self.assertEqual(self._top("段错误"), "cpp-segmentation-fault")

    def test_category_filter_still_applies(self):
        results = match("内存溢出", self.entries, category="not-a-real-category")
        self.assertEqual(results, [])


class TestChineseNoiseTolerance(unittest.TestCase):
    """中文查询不能变成"什么都命中"。"""

    @classmethod
    def setUpClass(cls):
        cls.entries = load_entries()

    def test_unrelated_sentence_matches_nothing(self):
        for phrase in ("今天天气不错", "这是个完全无关的句子", "帮我写一首诗"):
            with self.subTest(phrase=phrase):
                self.assertEqual(match(phrase, self.entries), [])

    def test_english_query_still_english_first(self):
        """加了中文通道后，英文报错的首选结果不能被中文词条抢走。"""
        results = match(
            "ModuleNotFoundError: No module named 'flask'", self.entries
        )
        self.assertTrue(results)
        self.assertEqual(results[0].entry.id, "python-modulenotfound")


if __name__ == "__main__":
    unittest.main()