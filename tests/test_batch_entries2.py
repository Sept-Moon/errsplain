"""2026-12 第二批扩充词条的回归测试：真实报错片段应命中对应新词条。"""

import unittest

from errsplain.database import load_entries
from errsplain.matcher import match

CASES = [
    (
        "error: RPC failed; curl 92 HTTP/2 stream 0 was not closed cleanly: PROTOCOL_ERROR (err 1)\n"
        "fatal: the remote end hung up unexpectedly",
        "git-rpc-failed",
    ),
    ("fatal: early EOF\nfatal: index-pack failed", "git-early-eof"),
    (
        "fatal: You have not concluded your merge (MERGE_HEAD exists).\n"
        "Please, commit your changes before you merge.",
        "git-merge-head-exists",
    ),
    (
        "warning: adding embedded git repository: template\n"
        "hint: You've added another git repository inside your current repository.",
        "git-embedded-repo-warning",
    ),
    ("fatal: bad config line 3 in file C:/Users/me/.gitconfig", "git-bad-config-line"),
    (
        "  File \"main.py\", line 3\n    if x > 0\n            ^\nSyntaxError: expected ':'",
        "python-missing-colon",
    ),
    (
        "  File \"main.py\", line 12\n    print('hello'\n         ^\n"
        "SyntaxError: unexpected EOF while parsing",
        "python-unexpected-eof",
    ),
    (
        "ValueError: If using all scalar values, you must pass an index",
        "pandas-scalar-dataframe",
    ),
    (
        "KeyError: 'Worksheet Sheet1 does not exist.'",
        "openpyxl-worksheet-not-found",
    ),
    (
        "WARNING: Retrying after connection broken by SSLError\n"
        "Could not fetch URL https://pypi.org/simple/requests/: "
        "There was a problem confirming the ssl certificate",
        "pip-ssl-cert-failed",
    ),
    ("TypeError: no numeric data to plot", "pandas-plot-no-numeric"),
    (
        "error: constructor Student in class Student cannot be applied to given types;\n"
        "  required: java.lang.String,int\n  found: java.lang.String",
        "java-constructor-not-applied",
    ),
    ("main.c:8:7: error: assignment of read-only variable 'n'", "c-assign-readonly"),
    (
        "main.cpp:5:14: error: invalid conversion from 'const char*' to 'char*' [-fpermissive]\n"
        '    5 |     char *s = "hello";',
        "cpp-const-char-to-char",
    ),
    (
        "main.cpp:5:14: warning: ISO C++ forbids converting a string constant to 'char*' [-Wwrite-strings]",
        "cpp-const-char-to-char",
    ),
    (
        "Uncaught DOMException: Failed to execute 'querySelector' on 'Document': "
        "'#1box' is not a valid selector.",
        "js-invalid-selector",
    ),
    (
        "Error: Objects are not valid as a React child (found: object with keys {name, age}). "
        "If you meant to render a collection of children, use an array instead.",
        "react-objects-not-valid-child",
    ),
    (
        "AxiosError: Request failed with status code 404\n    at settle (axios.js:1897:12)",
        "axios-request-failed",
    ),
    (
        "GET https://localhost:5173/ net::ERR_SSL_PROTOCOL_ERROR",
        "browser-ssl-protocol-error",
    ),
    (
        "GET https://localhost:8443/ net::ERR_CERT_AUTHORITY_INVALID",
        "browser-cert-authority-invalid",
    ),
    (
        'Error (10028): Can\'t resolve multiple constant drivers for net "led" at top.v(45)',
        "verilog-multiple-constant-drivers",
    ),
    (
        'Warning (10240): Verilog HDL Always Construct warning at top.v(30): '
        'inferring latch(es) for variable "seg"',
        "verilog-inferred-latch",
    ),
    (
        "Error in final launch sequence:\nFailed to execute MI command:\n"
        "-target-select extended-remote localhost:3333",
        "arm-final-launch-sequence",
    ),
    (
        "*** FATAL ERROR L250: CODE SIZE LIMIT IN RESTRICTED VERSION OR EVALUATION VERSION",
        "mcu-keil-l250-code-limit",
    ),
    (
        "E: Could not get lock /var/lib/dpkg/lock-frontend. It is held by process 1234 (unattended-upgr)\n"
        "E: Unable to acquire the dpkg frontend lock (/var/lib/dpkg/lock-frontend), is another process using it?",
        "linux-apt-lock",
    ),
]

NEW_IDS = sorted({entry_id for _, entry_id in CASES})


class TestBatchEntries2(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.entries = load_entries()
        cls.by_id = {e.id: e for e in cls.entries}

    def test_all_new_entries_loaded(self):
        missing = [entry_id for entry_id in NEW_IDS if entry_id not in self.by_id]
        self.assertEqual(missing, [], f"新词条未加载: {missing}")

    def test_new_entries_have_complete_fields(self):
        for entry_id in NEW_IDS:
            with self.subTest(entry=entry_id):
                e = self.by_id[entry_id]
                self.assertTrue(e.meaning.strip())
                self.assertGreaterEqual(len(e.causes), 2)
                self.assertGreaterEqual(len(e.fixes), 3)
                self.assertGreaterEqual(len(e.tags), 3)
                self.assertTrue(e.note.strip())

    def test_real_queries_hit_expected_entry(self):
        failures = []
        for query, expected in CASES:
            results = match(query, self.entries, top_k=3, threshold=0.45)
            if not results:
                failures.append(f"  {expected}: 完全没命中 -> {query.splitlines()[0][:60]!r}")
                continue
            top = results[0]
            if top.entry.id != expected:
                runners = "  ".join(f"{m.entry.id}:{m.score:.2f}" for m in results[1:])
                failures.append(
                    f"  {expected}: 实际 {top.entry.id}({top.score:.2f})"
                    + (f"，次选 {runners}" if runners else "")
                )
        self.assertEqual(failures, [], "第二批新词条回归失败：\n" + "\n".join(failures))


if __name__ == "__main__":
    unittest.main()