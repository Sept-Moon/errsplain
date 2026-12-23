"""误命中防护。

这类问题不会让任何基准用例变红——被抢走的那些报错本来就没进基准集，
所以它能在词库里躺很久。这里把已经踩过的坑固化成断言：
给定一段文本，**指定词条不许**排在第一位。

判据故意写得宽松：结果为空、或者 top1 是别人，都算通过；只有
「被明令禁止的那条抢到第一」才算失败。这样以后词条拆分、合并、
改标题都不会误伤这个测试，只有真的又抢回去了才会报警。

加新案例的时机：线上或自测中发现某条报错被明显不相关的词条接管，
就把这段原文和那条词条的 id 一起写进来。
"""

import unittest

from errsplain.database import load_entries
from errsplain.matcher import match

# (说明, 输入原文, 不许出现在第一位的词条 id)
CASES: tuple[tuple[str, str, str], ...] = (
    (
        "SQL 的 DROP TABLE 不是防火墙丢包",
        "DROP TABLE users;",
        "iptables-blocked",
    ),
    (
        "pytest 的失败汇总是测试结果不是 Jest 报告",
        "=========== 1 failed, 42 passed, 2 warnings in 3.21s ===========",
        "jest-test-failed",
    ),
    (
        "终端里的项目符号不是 Jest 的失败标记",
        "● 当前分支：main",
        "jest-test-failed",
    ),
    (
        "普通的 got: 不是 RSpec 的期望值对照",
        "配置项 got: 3",
        "rspec-failure",
    ),
    (
        "amqp 连接串本身不是连接错误",
        "amqp://guest:guest@localhost:5672/",
        "rabbitmq-connection-refused",
    ),
    (
        "HTTP 响应里的 Received 不是 Jest 的断言输出",
        "Received: 502 Bad Gateway",
        "jest-test-failed",
    ),
    (
        "任意带 DROP 的日志不是被防火墙拦了",
        "数据库迁移脚本执行 DROP 语句失败",
        "iptables-blocked",
    ),
    (
        "Jest 全部通过的汇总不是测试失败",
        "Test Suites: 3 passed, 3 total",
        "jest-test-failed",
    ),
    (
        "unittest 全部通过的输出不是断言失败",
        "Ran 496 tests in 159.421s\n\nOK",
        "unittest-assertion-error",
    ),
)

# 完全无关的文本不该凑出任何结果。
#
# 后半段是「正常输入」——正常代码、正常 SQL、正常运行日志。这类文本最容易
# 被泛化 pattern 误伤：曾经 cpp-header-not-found 把裸 #include 当 pattern，
# 于是随手贴一段 C 源码就会被告知「头文件找不到」，置信度还是「高」。
UNRELATED: tuple[str, ...] = (
    "今天天气不错",
    "hello world",
    "12345",
    "这是一段普通的说明文字，没有报错",
    "the quick brown fox jumps over the lazy dog",
    "#include <stdio.h>",
    "#include <iostream>\n#include <vector>",
    'SELECT id, name FROM users WHERE created_at > \'2026-01-01\';',
    "def calculate_total(items):\n    return sum(i.price for i in items)",
    "const data = await fetch('/api/list').then(r => r.json());",
    "INFO  Starting application on port 8080",
    "On branch main\nnothing to commit, working tree clean",
    "Successfully installed numpy-2.1.0 pandas-2.2.3",
    # 本轮新增：4 条修复词条的相邻正常输出，防止 pattern 越收越泛
    "make: Entering directory '/home/user/project'\ngcc -c main.c -o main.o\nmake: Leaving directory '/home/user/project'",
    "make: Nothing to be done for 'all'.",
    "To https://github.com/a/b.git\n   abc1234..def5678  main -> main",
    "Everything up-to-date",
    "int printf(const char *fmt, ...);",
    "mysql> SELECT VERSION();\n+-----------+\n| 8.0.36    |\n+-----------+",
    "tcp        0      0 0.0.0.0:3306            0.0.0.0:*               LISTEN",
    # 本轮新增：10 条新词条的相邻正常输出
    "gcc -c main.c -o main.o -Wall -O2",
    "g++ -std=c++17 -o app main.cpp",
    "int add(int a, int b) {\n    return a + b;\n}",
    "Successfully installed requests-2.32.3",
    "Usage: pip install [options] <requirement specifier>",
    "Already up to date.",
    "Deleted: sha256:abc123def456",
    "Successfully built 3f2a1b9c\nSuccessfully tagged myapp:latest",
    "[mpm_event:notice] AH00489: Apache/2.4.57 configured -- resuming normal operations",
    "[    0.000000] Linux version 6.1.0-18-amd64 (gcc 12.2.0) #1 SMP",
    "CONTAINER ID   IMAGE     STATUS         PORTS     NAMES\nabc123         nginx     Up 2 hours     80/tcp    web",
    # 成功 / 进度短句：不能被失败类词条接管
    "编译完成",
    "安装步骤 1/3",
    "服务已启动，端口 8080 监听中",
    "INFO 步骤 1 正常",
    # 正常构建输出：npm-missing-script 曾用「npm run」当 pattern，把这段判成「脚本不存在」
    "npm run build\n> app@1.0.0 build\n> vite build",
    "npm run dev\n> app@1.0.0 dev\n> vite",
)


class TestNoFalsePositive(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.entries = load_entries()

    def test_forbidden_entry_never_wins(self):
        failures = []
        for 说明, 文本, 禁止id in CASES:
            results = match(文本, self.entries, top_k=3, threshold=0.45)
            if not results:
                continue
            top = results[0]
            if top.entry.id == 禁止id:
                failures.append(
                    f"  {说明}：{禁止id} 抢到第一（{top.score:.2f}），文本：{文本!r}"
                )
        self.assertEqual(failures, [], "\n" + "\n".join(failures))

    def test_unrelated_text_matches_nothing(self):
        """无关文本必须一条都匹配不到，防止 pattern 越加越泛。"""
        failures = []
        for 文本 in UNRELATED:
            results = match(文本, self.entries, top_k=3, threshold=0.45)
            if results:
                命中 = "  ".join(f"{m.entry.id}:{m.score:.2f}" for m in results)
                failures.append(f"  {文本!r} 命中了 {命中}")
        self.assertEqual(failures, [], "\n" + "\n".join(failures))
