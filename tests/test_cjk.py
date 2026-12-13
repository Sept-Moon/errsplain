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
                "general-port-in-use",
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
            {
                "win-port-in-use",
                "spring-port-in-use",
                "apache-address-in-use",
                "py-port-in-use",
                "npm-eaddrinuse",
            },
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


class TestChineseColloquial(unittest.TestCase):
    """口语说法要落到对的词条上。

    这类查询里一个英文 token 都没有，只能靠中文 pattern（≥4 字，走原文命中）
    或中文标签命中。补之前它们分别落在 jinja / mongo / gha / android 这些
    不相关的词条上。
    """

    @classmethod
    def setUpClass(cls):
        cls.entries = load_entries()

    def _top(self, query):
        results = match(query, self.entries, top_k=1)
        self.assertTrue(results, f"{query!r} 没有命中任何词条")
        return results[0].entry.id

    def test_mojibake(self):
        self.assertEqual(self._top("中文乱码"), "encoding-mojibake")

    def test_undefined_variable(self):
        self.assertEqual(self._top("变量未定义"), "py-nameerror-undefined")

    def test_permission(self):
        self.assertEqual(self._top("权限不够"), "general-permission-denied")

    def test_indentation(self):
        self.assertEqual(self._top("缩进错误"), "python-indentation")

    def test_header_not_found(self):
        self.assertEqual(self._top("找不到头文件"), "cpp-header-not-found")

    def test_flash_download(self):
        self.assertEqual(self._top("烧录失败"), "arm-flash-download-failed")

    def test_array_out_of_bounds(self):
        self.assertIn(
            self._top("数组越界"),
            {"java-array-index-oob", "py-index-out-of-range"},
        )

    def test_type_mismatch(self):
        self.assertEqual(self._top("类型不匹配"), "python-type-error")

    def test_pip_install_failed(self):
        self.assertEqual(self._top("pip 安装失败"), "pip-install-failed-zh")


class TestColloquialRound4(unittest.TestCase):
    """第四轮：口语查询要么落到正确词条，要么落到如实说明的通用条。

    通用条只在「只说了结果、没给报错原文」时接手，词条里会明说「贴原文才能
    落到具体词条」，不假装能定位。贴了英文原文的查询不受它们影响。
    """

    @classmethod
    def setUpClass(cls):
        cls.entries = load_entries()

    def _top(self, query):
        results = match(query, self.entries, top_k=1)
        self.assertTrue(results, f"{query!r} 没有命中任何词条")
        return results[0].entry.id

    def test_general_fallback_entries(self):
        期望 = {
            "编译失败": "general-compile-failed",
            "编译报错": "general-compile-failed",
            "链接错误": "general-link-error",
            "文件找不到": "general-file-not-found",
            "读不到文件": "general-file-not-found",
            "程序崩溃": "general-program-crashed",
            "运行就崩": "general-program-crashed",
            "缺少依赖": "general-missing-dependency",
            "版本不兼容": "general-version-mismatch",
            "内存不够": "general-memory-not-enough",
            "npm 安装失败": "npm-install-failed-zh",
            "串口打不开": "general-serial-port-open-failed",
        }
        跑偏 = []
        for 查询, 词条id in 期望.items():
            命中 = self._top(查询)
            if 命中 != 词条id:
                跑偏.append(f"{查询} -> {命中}，应为 {词条id}")
        self.assertEqual(跑偏, [], "\n".join(跑偏))

    def test_colloquial_now_hits_right_entry(self):
        期望 = {
            "头文件找不到": "cpp-header-not-found",
            "变量没定义": "py-nameerror-undefined",
            "类型不对": "python-type-error",
            "编码错误": "encoding-mojibake",
            "磁盘满了": "general-disk-full",
            "路径太长": "win-path-too-long",
            "推送被拒绝": "git-push-non-fast-forward",
            "redis 连不上": "redis-connection-refused",
            "mysql 连不上": "mysql-connection-refused",
            "stlink 连不上": "arm-no-target-connected",
            "keil 下载失败": "arm-flash-download-failed",
            "docker 启动不了": "docker-daemon-not-running",
            "写不进文件": "general-permission-denied",
            "pip 装不上": "pip-install-failed-zh",
            "python 装不上库": "pip-install-failed-zh",
            "超时了": "general-connection-timeout",
            "栈溢出": "java-stack-overflow",
        }
        跑偏 = []
        for 查询, 词条id in 期望.items():
            命中 = self._top(查询)
            if 命中 != 词条id:
                跑偏.append(f"{查询} -> {命中}，应为 {词条id}")
        self.assertEqual(跑偏, [], "\n".join(跑偏))

    def test_index_out_of_bounds_accepts_both_languages(self):
        self.assertIn(
            self._top("下标越界"),
            {"java-array-index-oob", "py-index-out-of-range"},
        )

    def test_general_entries_do_not_steal_english_errors(self):
        """贴了英文原文时，第四轮新增的通用口语条不能抢到第一。"""
        新通用条 = {
            "general-compile-failed",
            "general-link-error",
            "general-file-not-found",
            "general-program-crashed",
            "general-missing-dependency",
            "general-version-mismatch",
            "general-memory-not-enough",
            "npm-install-failed-zh",
            "general-serial-port-open-failed",
            "general-port-in-use",
        }
        英文原文 = (
            "error: 'x' undeclared here (not in a function)",
            "ECONNREFUSED 127.0.0.1:6379",
            "No space left on device",
            "fatal error: stdio.h: No such file or directory",
            'npm ERR! Missing script: "dev"',
            "ModuleNotFoundError: No module named 'requests'",
            "Segmentation fault (core dumped)",
            "Access is denied. (os error 5)",
            "timed out",
        )
        跑偏 = []
        for 文本 in 英文原文:
            命中 = self._top(文本)
            if 命中 in 新通用条:
                跑偏.append(f"{文本!r} -> {命中}")
        self.assertEqual(跑偏, [], "\n".join(跑偏))


class TestTagCoverageBonus(unittest.TestCase):
    """短查询的双字组全部落在 tags 上时补一档分。

    jaccard 的分母是「查询 ∪ 词条」：词条特征一多，短查询就算整句都在词条里
    也只有 0.2~0.3 分（"段错误"原本 0.28）。标签是人工维护的关键词，全部命中
    比撞上叙述性标题可靠得多，所以只对标签覆盖给补偿。
    """

    @staticmethod
    def _entry(eid, *, tags=(), title="x"):
        return Entry(
            id=eid,
            category="general",
            title=title,
            patterns=("zzz-no-such-pattern",),
            meaning="测试用",
            tags=tags,
        )

    def test_tag_covered_short_query_gets_bonus(self):
        词条 = self._entry(
            "zzz-seg", tags=("段错误", "内存", "崩溃", "指针", "调试", "信号")
        )
        结果 = match("段错误", [词条])
        self.assertTrue(结果, "标签全覆盖的短查询应当命中")
        self.assertGreaterEqual(结果[0].score, 0.44)

    def test_title_only_hit_gets_no_bonus(self):
        词条 = self._entry(
            "zzz-title", title="段错误", tags=("内存", "崩溃", "指针", "调试", "信号")
        )
        结果 = match("段错误", [词条])
        分数 = 结果[0].score if 结果 else 0.0
        self.assertLess(分数, 0.44, "只撞上标题不该拿到标签覆盖补偿")

    def test_long_query_gets_no_bonus(self):
        """长查询不拿标签覆盖补偿：分数只来自 jaccard。

        词条特征刻意保持很少（4 个双字组），这样长查询的 jaccard 已经到 0.5、
        拿满 0.55 分——如果补偿也生效，分数会被抬到 0.55 以上，这里断言它没有。
        """
        词条 = self._entry("zzz-long", tags=("段错误", "内存", "崩溃", "指针"))
        结果 = match("段错误 内存 崩溃 指针", [词条])
        self.assertTrue(结果, "长查询应当命中")
        self.assertLessEqual(结果[0].score, 0.55 + 1e-9, "长查询不该拿到标签覆盖补偿")


class TestGapFill(unittest.TestCase):
    """这三条曾经完全命中不了，专门守一守。"""

    @classmethod
    def setUpClass(cls):
        cls.entries = load_entries()

    def _top(self, text):
        r = match(text, self.entries, top_k=1, threshold=0.45)
        return r[0].entry.id if r else None

    def test_hmr_not_working(self):
        self.assertEqual(self._top("热更新不生效"), "frontend-hmr-not-working")

    def test_timezone_wrong(self):
        self.assertEqual(self._top("时区不对"), "general-timezone-wrong")

    def test_mysql_deadlock_chinese(self):
        self.assertEqual(self._top("MySQL 死锁"), "sql-deadlock")


class TestShortAliases(unittest.TestCase):
    """2~3 字的口语说法走别名。

    这类短语短于 pattern 的长度下限（≥4 字符），当不了 pattern，但学生就是这么
    打的。别名按原文命中给分，且只在查询几乎就是这条别名时生效。
    """

    @classmethod
    def setUpClass(cls):
        cls.entries = load_entries()

    def _top(self, query):
        results = match(query, self.entries, top_k=1)
        self.assertTrue(results, f"{query!r} 没有命中任何词条")
        return results[0]

    def test_segmentation_fault_alias(self):
        顶层 = self._top("段错误")
        self.assertEqual(顶层.entry.id, "cpp-segmentation-fault")
        self.assertGreaterEqual(顶层.score, 0.6)

    def test_null_pointer_alias(self):
        顶层 = self._top("空指针")
        self.assertEqual(顶层.entry.id, "java-null-pointer")
        self.assertGreaterEqual(顶层.score, 0.6)

    def test_infinite_loop_alias(self):
        顶层 = self._top("死循环")
        self.assertEqual(顶层.entry.id, "general-infinite-loop")
        self.assertGreaterEqual(顶层.score, 0.6)

    def test_alias_does_not_hijack_longer_query(self):
        """带上下文的查询仍归具体词条，别名不许接管。"""
        顶层 = self._top("Scanner 死循环")
        self.assertNotEqual(顶层.entry.id, "general-infinite-loop")

    def test_memory_overflow_with_question_prefix(self):
        顶层 = self._top("为什么会内存溢出")
        self.assertEqual(顶层.entry.id, "java-out-of-memory-heap")
        self.assertGreaterEqual(顶层.score, 0.6)


if __name__ == "__main__":
    unittest.main()