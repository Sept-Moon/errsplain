"""漏报护栏：真实世界的报错不许出现「什么都没匹配上」。

和 test_regression 的分工：那边断言「必须落到**哪个**词条」，所以只放人工逐条
核对过答案的用例；这里只断言「必须命中**某个**词条，且分数够高」，样本量可以
开得很大，覆盖面广但不需要逐条核对答案。

为什么刻意不写期望 id：写了就等于把「匹配器今天恰好返回谁」固化成标准答案，
那是循环论证——匹配器错了测试也照样绿。真正有价值的断言是「不许漏」。

这 56 条样本是当初实测漏报率 25% 的那批（14 条完全没命中）。现在要求 0 漏报：
以后谁把某条 pattern 改泛了、改窄了、或者删词条时连带影响，这里会立刻报警。
"""

import unittest

from errsplain.database import load_entries
from errsplain.matcher import match

# 最低可信分。低于这个分说明是硬蹭上去的，不算真的认出来了。
MIN_SCORE = 0.6

# 真实世界的报错原文，故意保留了路径、行号、中文夹英文这些噪声。
SAMPLES: tuple[str, ...] = (
    'gcc: error: foo.c: No such file or directory',
    'cc1plus: out of memory allocating 65536 bytes',
    'collect2: error: ld returned 1 exit status',
    "warning: ISO C++ forbids declaration of 'x' with no type [-Wreturn-type]",
    "error: expected ';' before '}' token",
    "error: 'printf' was not declared in this scope",
    "undefined reference to 'pthread_create'",
    'make: *** [Makefile:12: all] Error 2',
    'ld: cannot find -lssl',
    'error: Microsoft Visual C++ 14.0 or greater is required',
    'pip: fatal error in launcher: Unable to create process using',
    'ERROR: Could not find a version that satisfies the requirement foo',
    "ModuleNotFoundError: No module named 'cv2'",
    "PermissionError: [Errno 13] Permission denied: '/etc/hosts'",
    'json.decoder.JSONDecodeError: Expecting value: line 1 column 1 (char 0)',
    "UnicodeDecodeError: 'utf-8' codec can't decode byte 0xff in position 0",
    "TypeError: unsupported operand type(s) for +: 'int' and 'str'",
    "AttributeError: 'NoneType' object has no attribute 'get'",
    'IndentationError: unexpected indent',
    'npm ERR! code ELIFECYCLE',
    'npm ERR! ERESOLVE unable to resolve dependency tree',
    'yarn install v1.22.19\nerror An unexpected error occurred: EACCES',
    'error: Your local changes to the following files would be overwritten by merge',
    'fatal: refusing to merge unrelated histories',
    "error: failed to push some refs to 'https://github.com/a/b.git'",
    'docker: permission denied while trying to connect to the Docker daemon socket',
    'Error response from daemon: conflict: unable to remove repository reference',
    'OCI runtime exec failed: exec failed: unable to start container process',
    "The container name '/web' is already in use by container",
    'Connection to 127.0.0.1:3306 refused (111)',
    "ERROR 1045 (28000): Access denied for user 'root'@'localhost'",
    "ERROR 2002 (HY000): Can't connect to local MySQL server through socket",
    'psql: error: connection to server at "localhost" failed: FATAL: password authentication failed',
    'FATAL: remaining connection slots are reserved for superuser',
    'java.lang.ArrayIndexOutOfBoundsException: Index 5 out of bounds for length 3',
    'Exception in thread "main" java.lang.NullPointerException',
    'Caused by: org.springframework.beans.factory.BeanCreationException',
    "Error: Cannot find module 'express'",
    "Uncaught TypeError: Cannot read properties of undefined (reading 'map')",
    "Access to XMLHttpRequest at 'http://a' from origin 'http://b' has been blocked by CORS policy",
    "TS2345: Argument of type 'string' is not assignable to parameter of type 'number'",
    'failed to solve: process "/bin/sh -c npm ci" did not complete successfully',
    'permission denied: /var/run/docker.sock',
    'ssh: connect to host 10.0.0.5 port 22: Connection timed out',
    'curl: (7) Failed to connect to localhost port 8000: Connection refused',
    '502 Bad Gateway nginx/1.24.0',
    "AH00558: httpd: Could not reliably determine the server's fully qualified domain name",
    'Kernel panic - not syncing: Attempted to kill init!',
    'Out of memory: Killed process 12345 (python3)',
    'No space left on device',
    'read-only file system',
    'Segmentation fault (core dumped)',
    'Floating point exception (core dumped)',
    'Address already in use',
    'cannot execute binary file: Exec format error',
    'command not found',
)


class TestNoMissedErrors(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.entries = load_entries()

    def test_every_sample_is_recognized(self):
        """每条真实报错都必须命中某个词条，且分数不能贴着阈值。"""
        missed = []
        for 文本 in SAMPLES:
            results = match(文本, self.entries, top_k=1, threshold=0.45)
            if not results:
                missed.append("  完全没命中：" + repr(文本.splitlines()[0][:70]))
                continue
            顶层 = results[0]
            if 顶层.score < MIN_SCORE:
                missed.append(
                    "  分数过低 %.2f（%s）：%r"
                    % (顶层.score, 顶层.entry.id, 文本.splitlines()[0][:60])
                )
        self.assertEqual(
            missed,
            [],
            "%d/%d 条漏报：\n%s"
            % (len(missed), len(SAMPLES), "\n".join(missed)),
        )
