"""新增词条与关键排序的回归测试。"""

import unittest

from errsplain.database import load_entries
from errsplain.matcher import match


class TestNewEntries(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.entries = load_entries()

    def top_id(self, query: str):
        results = match(query, self.entries, top_k=1)
        return results[0].entry.id if results else None

    def test_all_new_entries_present(self):
        ids = {e.id for e in self.entries}
        for entry_id in (
            "py-recursion-limit",
            "py-broken-pipe",
            "npm-lifecycle-failed",
            "mysql-syntax-error",
            "git-dubious-ownership",
            "pandas-parser-error",
            "docker-pull-denied",
        ):
            self.assertIn(entry_id, ids)

    def test_recursion_error(self):
        self.assertEqual(
            self.top_id("RecursionError: maximum recursion depth exceeded"),
            "py-recursion-limit",
        )

    def test_broken_pipe(self):
        self.assertEqual(
            self.top_id("BrokenPipeError: [Errno 32] Broken pipe"),
            "py-broken-pipe",
        )

    def test_npm_lifecycle(self):
        self.assertEqual(
            self.top_id("npm ERR! code ELIFECYCLE"),
            "npm-lifecycle-failed",
        )

    def test_mysql_syntax_error(self):
        self.assertEqual(
            self.top_id("ERROR 1064 (42000): You have an error in your SQL syntax"),
            "mysql-syntax-error",
        )

    def test_git_dubious_ownership(self):
        self.assertEqual(
            self.top_id("fatal: detected dubious ownership in repository"),
            "git-dubious-ownership",
        )

    def test_pandas_parser_error(self):
        self.assertEqual(
            self.top_id("pandas.errors.ParserError: Error tokenizing data"),
            "pandas-parser-error",
        )

    def test_docker_pull_denied(self):
        self.assertEqual(
            self.top_id("docker: pull access denied for myimage"),
            "docker-pull-denied",
        )

    def test_psql_prefers_postgresql_over_ssh(self):
        query = (
            "psql: error: connection to server at localhost, port 5432 failed: "
            "Connection refused"
        )
        self.assertEqual(self.top_id(query), "pg-connection-refused")

    def test_translation_batch_entries_present(self):
        ids = {e.id for e in self.entries}
        for entry_id in (
            "mcu-l104-multiple-public",
            "arm-error-20-identifier-undefined",
            "arm-error-18-expected-paren",
            "arm-warning-111-unreachable",
            "win-winerror-10061",
            "pip-install-failed-zh",
        ):
            self.assertIn(entry_id, ids)

    def test_keil_l104_multiple_public(self):
        self.assertEqual(
            self.top_id("*** ERROR L104: MULTIPLE PUBLIC DEFINITIONS"),
            "mcu-l104-multiple-public",
        )

    def test_arm_error_20(self):
        self.assertEqual(
            self.top_id('error: #20: identifier "GPIO_InitTypeDef" is undefined'),
            "arm-error-20-identifier-undefined",
        )

    def test_arm_error_18(self):
        self.assertEqual(
            self.top_id('error: #18: expected a ")"'),
            "arm-error-18-expected-paren",
        )

    def test_arm_warning_111(self):
        self.assertEqual(
            self.top_id("warning: #111-D: statement is unreachable"),
            "arm-warning-111-unreachable",
        )

    def test_winerror_10061(self):
        self.assertEqual(
            self.top_id("OSError: [WinError 10061] 由于目标计算机积极拒绝，无法连接。"),
            "win-winerror-10061",
        )

    def test_gcc_undeclared_here(self):
        self.assertEqual(
            self.top_id("error: 'printf' undeclared here (not in a function)"),
            "c-undeclared-identifier",
        )


if __name__ == "__main__":
    unittest.main()
