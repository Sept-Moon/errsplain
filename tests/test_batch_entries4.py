"""2026-12 第四批（第一批 200 条）扩充词条回归测试：覆盖主流语言、前端、数据库、容器、嵌入式与工具链。"""

import unittest

from errsplain.database import load_entries
from errsplain.matcher import match

NEW_IDS = [
    "c-msvc-c2143",
    "c-msvc-c2660",
    "c-msvc-c2664",
    "c-msvc-c2512",
    "c-msvc-c3646",
    "c-msvc-lnk1104",
    "c-gcc-array-assign",
    "c-null-undeclared",
    "c-msvc-c2059",
    "java-illegal-thread-state",
    "java-no-such-field",
    "java-abstract-method-error",
    "java-generic-array-creation",
    "java-super-must-be-first",
    "java-constant-expression-required",
    "java-illegal-escape",
    "java-duplicate-class",
    "go-nil-map-assign",
    "go-imported-not-used",
    "go-no-required-module",
    "go-cannot-range-over",
    "go-concurrent-map-write",
    "rust-unresolved-import",
    "rust-temporary-dropped",
    "rust-fn-args",
    "rust-return-local-ref",
    "rust-main-not-found",
    "rust-unsafe-required",
    "rust-use-while-mut-borrowed",
    "node-socket-hang-up",
    "node-invalid-header-value",
    "node-invalid-arg-type",
    "node-write-after-end",
    "node-dir-import",
    "node-tls-altname",
    "node-max-listeners",
    "node-ebusy",
    "py-int-not-subscriptable",
    "py-list-indices-str",
    "py-tuple-indices-str",
    "py-nan-to-int",
    "py-bad-operand-unary",
    "py-format-index-out-of-range",
    "py-pop-empty-list",
    "py-substring-not-found",
    "py-none-not-iterable",
    "py-nonlocal-no-binding",
    "py-await-outside-async",
    "py-break-outside-loop",
    "py-invalid-character-identifier",
    "py-invalid-open-mode",
    "py-write-bytes-error",
    "py-gbk-encode",
    "pd-merge-dtype-mismatch",
    "curl-bad-url-format",
    "curl-transfer-closed",
    "curl-local-file-read",
    "curl-too-many-redirects",
    "curl-empty-reply",
    "curl-login-denied",
    "curl-ssl-ca-paths",
    "fe-react-max-update-depth",
    "fe-react-hooks-deps",
    "fe-react-render-different",
    "fe-react-fewer-hooks",
    "fe-vite-export-not-found",
    "fe-webpack-loader-missing",
    "fe-localstorage-quota",
    "fe-localstorage-blocked",
    "fe-appendchild-type",
    "fe-removechild-not-child",
    "fe-set-properties-null",
    "fe-undefined-not-object",
    "fe-getoptions-not-function",
    "fe-eslint-import-reserved",
    "fe-vue-mutating-prop",
    "fe-vue-redundant-nav",
    "fe-vue-render-undefined",
    "mysql-ambiguous-column",
    "mysql-operand-one-column",
    "mysql-command-denied",
    "mysql-data-truncated",
    "mysql-group-function",
    "mysql-safe-update-mode",
    "git-cannot-lock-ref",
    "git-remote-head-broken",
    "git-branch-already-exists",
    "git-untracked-would-overwrite",
    "git-push-fetch-first",
    "linux-no-installation-candidate",
    "linux-sudo-no-tty",
    "linux-illegal-instruction",
    "linux-bus-error",
    "linux-unmet-dependencies",
    "docker-no-such-container",
    "docker-invalid-reference-format",
    "docker-unknown-flag",
    "docker-read-dockerfile",
    "docker-pull-rate-limit",
    "docker-manifest-unknown",
    "k8s-not-found",
    "k8s-already-exists",
    "k8s-localhost-8080",
    "k8s-create-container-config-error",
    "win-0xc0000142",
    "win-cannot-access-path",
    "win-vcruntime140",
    "win-smb-guest-blocked",
    "win-smartscreen",
    "win-entry-point-missing",
    "win-0x80070057",
    "mcu-esp-partition-table",
    "mcu-esp-md5-mismatch",
    "arduino-avrdude-verify",
    "verilog-vrfc-syntax",
    "xsim-elaboration-fail",
    "fpga-vivado-ucio",
    "fpga-vivado-nstd",
    "fpga-modelsim-vsim3033",
    "fpga-modelsim-vsim3170",
    "verilog-iverilog-unable-bind",
    "verilator-module-not-found",
    "fpga-vivado-no-ports-matched",
    "csharp-cs1002",
    "csharp-cs1513",
    "csharp-cs1003",
    "csharp-cs0117",
    "csharp-nullable-no-value",
    "csharp-cs0136",
    "csharp-json-array-deser",
    "kotlin-null-not-allowed",
    "kotlin-safe-call-required",
    "kotlin-smart-cast-impossible",
    "kotlin-overload-ambiguity",
    "swift-nil-unwrap",
    "swift-protocol-conformance",
    "swift-self-immutable",
    "swift-missing-return",
    "dart-lateinit",
    "dart-deactivated-ancestor",
    "dart-stream-closed",
    "ruby-nil-undefined-method",
    "ruby-unexpected-eof",
    "ruby-table-not-found",
    "ruby-json-parser",
    "powershell-execution-policy",
    "powershell-invalid-json",
    "powershell-ie-engine",
    "powershell-bind-parameter-null",
    "latex-runaway-argument",
    "spark-cannot-resolve-column",
    "hive-semantic-table",
    "godot-parse-error-eos",
    "haskell-not-in-scope",
    "elixir-unexpected-reserved-word",
    "objc-property-not-found",
    "sed-unknown-command",
    "android-resource-linking-failed",
    "android-default-activity",
    "android-multidex",
    "android-duplicate-class",
    "ios-no-such-module",
    "ios-phasescript-failed",
    "nginx-unknown-directive",
    "nginx-upstream-timeout",
    "nginx-pid-failed",
    "mongo-buffering-timeout",
    "mongo-cast-objectid",
    "unity-instantiate-null",
    "cmake-no-cmakelists",
    "pip-could-not-build-wheels",
    "gradle-determine-java-version",
    "docker-compose-no-config",
    "tar-not-recoverable",
    "oauth-invalid-grant",
    "win-invalid-win32-app",
    "unzip-no-zip-directory",
    "c-unknown-escape",
    "c-hex-escape-range",
    "ssh-kex-identification",
    "js-invalid-regex",
    "js-uri-malformed",
    "fe-autoplay-policy",
    "fe-dynamic-import-failed",
    "docker-socket-permission",
    "c-msvc-c4700",
    "csharp-cs0128",
    "cpp-nullptr-not-declared",
    "cpp-string-to-char-ptr",
    "js-tdz-before-init",
    "numpy-array-element-sequence",
    "py-none-subscript",
    "pandas-all-arrays-same-length",
    "pandas-unable-parse-string",
    "py-unmatched-paren",
    "linux-mount-wrong-fs-type",
    "git-bad-line-length-protocol",
    "rust-os-error-2",
    "java-bound-must-be-positive",
    "py-multiply-sequence-float",
]


def _sample_query(entry):
    """把词条第一条 pattern 转成带中文噪声的报错文本，用于验证 top1 不被带偏。"""
    sample = entry.patterns[0].replace(".*", "xxx")
    return f"运行程序时报错：{sample}，请问是什么原因，怎么解决？"


class TestBatchEntries4(unittest.TestCase):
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

    def test_noisy_queries_hit_expected_entry(self):
        failures = []
        for entry_id in NEW_IDS:
            e = self.by_id[entry_id]
            query = _sample_query(e)
            results = match(query, self.entries, top_k=3, threshold=0.45)
            if not results:
                failures.append(f"  {entry_id}: 完全没命中 -> {query[:70]!r}")
                continue
            top = results[0]
            if top.entry.id != entry_id:
                runners = "  ".join(f"{m.entry.id}:{m.score:.2f}" for m in results[1:])
                failures.append(
                    f"  {entry_id}: 实际 {top.entry.id}({top.score:.2f})"
                    + (f"，次选 {runners}" if runners else "")
                )
        self.assertEqual(failures, [], "第四批新词条回归失败：\n" + "\n".join(failures))


if __name__ == "__main__":
    unittest.main()
