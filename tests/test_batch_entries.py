"""2026-12 扩充词条回归：高频学生报错 + 带噪声的真实查询都应落到对应词条。"""

import unittest

from errsplain.database import load_entries
from errsplain.matcher import match

# (真实风格的报错原文, 期望命中的词条 id)
CASES = [
    ("error: src refspec main does not match any", "git-refspec-no-match"),
    (
        "fatal: The current branch main has no upstream branch.\n"
        "To push the current branch and set the remote as upstream, use\n\n"
        "    git push --set-upstream origin main",
        "git-no-upstream",
    ),
    ("error: remote origin already exists.", "git-remote-origin-exists"),
    (
        "fatal: destination path 'demo' already exists and is not an empty directory.",
        "git-destination-path-exists",
    ),
    (
        "warning: LF will be replaced by CRLF in src/models.py.\n"
        "The file will have its original line endings in your working directory",
        "git-lf-crlf-warning",
    ),
    (
        "fatal: ambiguous argument 'HEAD~1': unknown revision or path not in the working tree.\n"
        "Use '--' to separate paths from revisions",
        "git-ambiguous-revision",
    ),
    ("ERROR 1046 (3D000) at line 3: No database selected", "mysql-no-database-selected"),
    (
        "ERROR 1364 (HY000): Field 'name' doesn't have a default value",
        "mysql-field-no-default",
    ),
    (
        "ValueError: Excel file format cannot be determined, you must specify an engine manually.",
        "pandas-excel-format-unknown",
    ),
    ("pandas.errors.EmptyDataError: No columns to parse from file", "pandas-empty-data"),
    (
        "npm ERR! code EJSONPARSE\n"
        "npm ERR! JSON.parse Failed to parse json\n"
        "npm ERR! JSON.parse Unexpected token } in JSON at position 120",
        "npm-ejsonparse",
    ),
    (
        "Uncaught TypeError: Cannot read properties of null (reading 'addEventListener')\n"
        "    at main.js:12:8",
        "js-null-addeventlistener",
    ),
    (
        "*** WARNING L15: MULTIPLE CALL TO SEGMENT\n"
        "    SEGMENT: ?PR?DELAY?DELAY\n"
        "    CALLER1: ?C_C51STARTUP\n"
        "    CALLER2: ?PR?UART_ISR?MAIN",
        "mcu-c51-l15-multiple-call",
    ),
    (
        "*** ERROR C249: 'DATA': SEGMENT TOO LARGE\n    SEGMENT: ?DT?MAIN",
        "mcu-c51-c249-data-too-large",
    ),
    ("正在检测目标单片机 ...", "mcu-stc-isp-detect-fail"),
    (
        "No ST-LINK detected\nPlease connect the ST-LINK and restart the debug session.",
        "arm-stlink-not-detected",
    ),
    (
        "avrdude: stk500_recv(): programmer is not responding\n"
        "avrdude: stk500_getsync() attempt 10 of 10: not in sync: resp=0x00",
        "arduino-avrdude-not-responding",
    ),
    (
        "ERROR: [Synth 8-439] module 'uart_tx' not found [D:/fpga/uart_top.v:12]",
        "fpga-vivado-module-not-found",
    ),
    (
        'Error (10170): Verilog HDL syntax error at top.v(23) near text: "end";  expecting ";"',
        "verilog-quartus-syntax-error",
    ),
]

NEW_IDS = [entry_id for _, entry_id in CASES]


class TestBatchEntries(unittest.TestCase):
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
        self.assertEqual(failures, [], "新词条回归失败：\n" + "\n".join(failures))


if __name__ == "__main__":
    unittest.main()