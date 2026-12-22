"""2026-12 第三批扩充词条回归测试：覆盖 Keil、Python/pandas、Java、C/C++、前端、SQL 与 FPGA。"""

import unittest

from errsplain.database import load_entries
from errsplain.matcher import match

CASES = [
    (
        'startup_stm32f10x_md.s(85): error: A1163E: Unknown opcode LDR R0, =SystemInit',
        "arm-a1163e-unknown-opcode",
    ),
    (
        "Error: L6235E: More than one section matches selector - cannot all be FIRST/LAST",
        "arm-l6235e-multiple-startup",
    ),
    (
        "The connected ST-LINK firmware is outdated. Firmware upgrade required.",
        "arm-stlink-firmware-upgrade",
    ),
    (
        "SyntaxError: non-default argument follows default argument",
        "python-non-default-argument",
    ),
    (
        "NameError: name 'true' is not defined",
        "python-lowercase-keywords",
    ),
    (
        "  File \"main.py\", line 2\n    if x = 1:\n         ^\nSyntaxError: cannot assign to literal",
        "python-cannot-assign-literal",
    ),
    (
        "ValueError: Length mismatch: Expected axis has 5 elements, new values have 4 elements",
        "pandas-length-mismatch-axis",
    ),
    (
        "ValueError: DataFrame constructor not properly called!",
        "pandas-dataframe-constructor",
    ),
    ("ValueError: No objects to concatenate", "pandas-concat-empty"),
    (
        "error: local variables referenced from a lambda expression must be final or effectively final",
        "java-lambda-effectively-final",
    ),
    (
        "error: unreported exception java.io.IOException; must be caught or declared to be thrown",
        "java-unreported-exception",
    ),
    (
        "main.c:(.text+0x0): multiple definition of `main'; test.c:(.text+0x0): first defined here",
        "c-redefinition-main",
    ),
    (
        "main.c:12:5: error: 'else' without a previous 'if'",
        "c-else-without-if",
    ),
    (
        "main.cpp:3:1: error: 'string' does not name a type",
        "cpp-does-not-name-a-type",
    ),
    (
        "main.c:9:28: error: expected expression before '}' token",
        "c-expected-expression-brace",
    ),
    (
        "Uncaught SyntaxError: import declarations may only appear at top level of a module",
        "js-import-top-level",
    ),
    (
        'Uncaught TypeError: Failed to resolve module specifier "vue". '
        'Relative references must start with either "/", "./", or "../".',
        "js-bare-module-specifier",
    ),
    (
        "GET file:///D:/web/css/style.css net::ERR_FILE_NOT_FOUND",
        "browser-file-not-found",
    ),
    (
        "Warning: ReactDOM.render is no longer supported in React 18. Use createRoot instead.",
        "react-18-create-root",
    ),
    (
        "Uncaught Error: useNavigate() may be used only in the context of a <Router> component.",
        "react-router-usenavigate-context",
    ),
    (
        "E: Unable to locate package python3-pip",
        "linux-unable-to-locate-package",
    ),
    (
        "ERROR 1060 (42S21): Duplicate column name 'age'",
        "sql-duplicate-column",
    ),
    (
        "ERROR: [Place 30-574] Poor placement for routing between an IO pin and BUFG.",
        "fpga-vivado-place-30-574",
    ),
    (
        "Warning (13024): Output pins are stuck at VCC or GND\n    Stuck output pin: led[0]",
        "verilog-output-stuck",
    ),
]

NEW_IDS = sorted({entry_id for _, entry_id in CASES})


class TestBatchEntries3(unittest.TestCase):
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
        self.assertEqual(failures, [], "第三批新词条回归失败：\n" + "\n".join(failures))


if __name__ == "__main__":
    unittest.main()