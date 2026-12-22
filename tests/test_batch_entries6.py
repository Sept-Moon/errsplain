"""第六批（第三批 200 条）扩充词条回归测试：覆盖 C/C++ 与构建工具、Rust/Go、嵌入式与单片机、FPGA、Linux/Shell、Windows、网络工具、Git、Docker 与安全编码。"""

import unittest

from errsplain.database import load_entries
from errsplain.matcher import match

NEW_IDS = [
    "c-switch-duplicate-case",
    "c-global-initializer-not-constant",
    "c-typedef-redefinition",
    "c-function-not-prototype",
    "c-returning-incompatible-pointer",
    "cpp-use-of-deleted-function",
    "cpp-reference-binding-mismatch",
    "cpp-missing-override",
    "cpp-non-virtual-dtor",
    "cpp-unused-private-field",
    "cpp-ambiguous-conversion",
    "cpp-overloaded-virtual-hides",
    "ld-relocation-truncated",
    "msvc-lnk1181",
    "msvc-c1001",
    "cmake-package-not-found",
    "cmake-source-dir-missing",
    "gcc-unrecognized-option",
    "gcc-internal-compiler-error",
    "gdb-no-symbol-table",
    "valgrind-invalid-read",
    "valgrind-invalid-write",
    "valgrind-conditional-jump-uninit",
    "valgrind-mismatched-free",
    "ld-file-wrong-format",
    "rust-result-expect-err",
    "rust-panicked-at",
    "rust-string-index-boundary",
    "rust-non-exhaustive-match",
    "cargo-build-script-failed",
    "rust-borrow-mut-error",
    "rust-conflicting-implementations",
    "go-too-many-arguments",
    "go-not-enough-arguments",
    "go-no-new-variables-var",
    "go-cannot-assign",
    "go-constant-overflow",
    "go-no-field-or-method",
    "go-interface-conversion-nil",
    "go-json-unmarshal",
    "go-data-race",
    "zig-reached-unreachable",
    "zig-index-out-of-bounds",
    "ld-missing-entry-symbol",
    "cortex-m-bus-fault",
    "cortex-m-memmanage-fault",
    "cortex-m-usage-fault",
    "cortex-m-unaligned-access",
    "keil-armcc-too-few-args",
    "keil-armcc-expected-declaration",
    "mcu-c51-xdata-too-large",
    "stm32-hal-timeout",
    "stm32-hal-busy",
    "stm32-hal-error",
    "esp32-component-not-found",
    "esp32-resolve-component-failed",
    "esptool-unknown-chip",
    "avrdude-signature-mismatch",
    "pio-platform-not-installed",
    "freertos-malloc-failed-hook",
    "freertos-stack-overflow-hook",
    "freertos-task-create-failed",
    "arm-l6242e-attributes-incompatible",
    "arm-l6221e-region-overlap",
    "arm-l6286e-relocation-out-range",
    "arm-l6314w-no-section-match",
    "arm-l6967e-thumb-entry",
    "arm-l6226e-scatter-preprocess",
    "arm-l6220e-region-exceeds-limit",
    "arm-l6788e-scatter-corrupted",
    "stm32-i2c-busy-lock",
    "stm32-dma-transfer-error",
    "stm32-watchdog-reset",
    "stm32-debug-swd-disabled",
    "keil-pack-missing",
    "esp-idf-build-env-not-set",
    "esp-idf-python-requirements",
    "armcc-function-never-referenced",
    "fpga-vivado-illegal-port-connection",
    "fpga-vivado-filemgmt-56-176",
    "fpga-vivado-bd-41-237",
    "fpga-vivado-spawn-failed-17-180",
    "fpga-vivado-internal-data-exception",
    "fpga-probes-file-mismatch",
    "fpga-clock-on-inappropriate-pin",
    "vivado-output-port-no-driver",
    "vivado-signal-not-used",
    "quartus-synthesis-unsuccessful",
    "quartus-object-not-declared",
    "quartus-undefined-entity",
    "quartus-identifier-already-declared",
    "iverilog-event-expression-fail",
    "quartus-full-compilation-unsuccessful",
    "shell-unbound-variable",
    "shell-ambiguous-redirect",
    "shell-redirection-unexpected",
    "shell-bad-array-subscript",
    "shell-integer-expression-expected",
    "shell-operand-expected",
    "cp-target-not-directory",
    "mv-cannot-stat",
    "rm-cannot-remove",
    "cp-cannot-open-reading",
    "ls-cannot-access",
    "mkdir-cannot-create",
    "touch-cannot-touch",
    "chown-invalid-user",
    "tar-exiting-failure",
    "date-invalid-date",
    "basename-missing-operand",
    "dirname-missing-operand",
    "systemd-unit-not-found",
    "dpkg-error-processing",
    "dpkg-dependency-problems",
    "dnf-package-not-available",
    "yum-invalid-baseurl",
    "mount-special-device-missing",
    "kill-no-such-process",
    "shell-not-valid-identifier",
    "shell-source-arg-missing",
    "awk-fatal-cannot-open",
    "grep-no-such-file",
    "win-not-enough-storage",
    "win-path-syntax-incorrect",
    "win-directory-name-invalid",
    "win-file-already-exists",
    "ps-invalid-datetime",
    "ps-cannot-convert-type",
    "ps-positional-parameter-missing",
    "ps-method-invocation-failed",
    "ps-null-valued-expression",
    "cmd-syntax-incorrect",
    "cmd-missing-operand",
    "cmd-batch-label-missing",
    "wsl-kernel-missing-0x800701bc",
    "wsl-feature-disabled-0x8007019e",
    "win-0x80004005",
    "win-winerror-183",
    "cmd-drive-not-ready",
    "ps-property-not-found",
    "win-requires-elevation",
    "win-service-cannot-start",
    "ssh-connection-closed",
    "ssh-negotiate-failed",
    "ssh-no-kex-method",
    "ssh-no-hostkey-type",
    "ssh-no-mutual-signature",
    "scp-lost-connection",
    "curl-resolve-proxy",
    "net-getaddrinfo-failed",
    "ssh-no-auth-methods",
    "net-http-429",
    "net-http-400",
    "net-http-415",
    "net-http-409",
    "net-ssh-protocol-version",
    "git-branch-not-ancestor",
    "git-unborn-branch",
    "git-divergent-branches",
    "git-stash-no-local-changes",
    "git-remote-ref-not-found",
    "git-push-protected-branch",
    "git-tag-already-exists",
    "git-repository-not-found",
    "git-not-a-git-repo-remote",
    "git-cannot-delete-branch",
    "git-branch-not-found",
    "git-unknown-command",
    "git-delete-current-branch",
    "git-no-stash-entry",
    "git-not-ff-only",
    "docker-build-context-missing",
    "docker-invalid-publish",
    "docker-no-such-volume",
    "docker-volume-in-use",
    "docker-network-in-use",
    "docker-no-such-object",
    "docker-container-not-running",
    "dockerfile-parse-error",
    "dockerfile-unknown-instruction",
    "docker-unable-find-image",
    "docker-registry-auth-required",
    "docker-network-name-exists",
    "docker-cannot-remove-running",
    "docker-registry-insecure",
    "docker-build-target-missing",
    "crypto-cert-unknown-authority",
    "enc-base64-decode",
    "archive-central-directory",
    "hash-digest-mismatch",
    "gpg-bad-signature",
    "encoding-invalid-utf8",
    "tar-not-a-tar-archive",
    "gzip-unexpected-eof",
    "gpg-no-secret-key",
    "bzip2-unexpected-eof",
    "net-curl-55",
    "net-http-405",
    "linux-ln-symlink",
    "makefile-missing-separator",
]


def _sample_query(entry):
    """把词条第一条 pattern 转成带中文噪声的报错文本，用于验证 top1 不被带偏。"""
    sample = entry.patterns[0].replace(".*", "xxx")
    return f"运行程序时报错：{sample}，请问是什么原因，怎么解决？"


class TestBatchEntries6(unittest.TestCase):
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
        self.assertEqual(failures, [], "第六批新词条回归失败：\n" + "\n".join(failures))


if __name__ == "__main__":
    unittest.main()
