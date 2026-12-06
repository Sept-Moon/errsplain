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
from errsplain.models import Entry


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


class TestChinesePermissionFamily(unittest.TestCase):
    """权限 / 认证这一族词条曾经完全查不到：它们的标题写的是"公开密钥认证失败"、
    "访问被拒绝"，与"权限被拒绝"没有共同双字组，只能靠补中文标签解决。"""

    @classmethod
    def setUpClass(cls):
        cls.entries = load_entries()

    def _top(self, query, **kwargs):
        results = match(query, self.entries, **kwargs)
        self.assertTrue(results, f"{query!r} 没有命中任何词条")
        return results[0].entry.id

    def _top_ids(self, query, k=3):
        return {m.entry.id for m in match(query, self.entries, top_k=k)}

    def test_permission_denied_generic(self):
        self.assertEqual(self._top("权限被拒绝"), "general-permission-denied")

    def test_permission_denied_variants(self):
        """口语化的几种说法都要落到权限族里，不能落到端口/连接那类词条。"""
        for query in ("权限不足", "没权限", "拒绝访问"):
            with self.subTest(query=query):
                top3 = self._top_ids(query)
                self.assertTrue(
                    any("permission" in i or "access-denied" in i or "403" in i for i in top3),
                    f"{query!r} 命中了 {top3}",
                )

    def test_publickey_denied(self):
        self.assertEqual(
            self._top("公钥认证失败"), "net-ssh-permission-denied-publickey"
        )

    def test_password_error(self):
        self._top("密码错误")
        self.assertTrue(
            any("auth" in i or "password" in i for i in self._top_ids("密码错误")),
            "密码错误 应当落到认证类词条",
        )

    def test_forbidden(self):
        top3 = self._top_ids("403 禁止访问")
        self.assertTrue(any("403" in i for i in top3), top3)

    def test_write_denied_to_directory(self):
        self.assertEqual(self._top("目录不可写"), "laravel-permission-denied")

    def test_category_filter_still_applies(self):
        results = match("内存溢出", self.entries, category="not-a-real-category")
        self.assertEqual(results, [])


class TestChineseTieBreak(unittest.TestCase):
    """同分时的次序：命中 tags 的排在只靠标题撞词的条目前面。

    两个词条的中文特征完全相同（都只有"权限"这一组），所以分数严格相等；
    区别只在于一个把"权限"写在人工维护的 tags 里，另一个写在叙述性的标题里。
    用 zzz / aaa 的 id 让字母序与期望顺序相反，确保验的是排序规则本身。
    """

    def _entry(self, eid, *, tags=(), title="x"):
        return Entry(
            id=eid,
            category="general",
            title=title,
            patterns=("zzz-no-such-pattern",),
            meaning="测试用",
            tags=tags,
        )

    def test_tag_hit_wins_over_title_hit(self):
        tag_entry = self._entry("zzz-tag", tags=("权限",))
        title_entry = self._entry("aaa-title", title="权限")
        results = match("权限", [tag_entry, title_entry])
        self.assertEqual(len(results), 2)
        self.assertAlmostEqual(results[0].score, results[1].score, places=6)
        self.assertEqual(results[0].entry.id, "zzz-tag")
        self.assertGreater(results[0].tag_hits, results[1].tag_hits)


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