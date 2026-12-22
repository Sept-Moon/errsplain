"""2026-12 第五批（第二批 200 条）扩充词条回归测试：覆盖构建工具、云原生、移动端、桌面软件、函数式语言与 Node 生态。"""

import unittest

from errsplain.database import load_entries
from errsplain.matcher import match

NEW_IDS = [
    "github-terminal-prompts-disabled",
    "ci-workflow-unexpected-value",
    "cmake-no-build-program",
    "cmake-cache-dir-mismatch",
    "ninja-missing-rule",
    "autotools-cxx-cannot-create",
    "powershell-cannot-find-path",
    "powershell-cannot-overwrite-variable",
    "linux-find-paths-precede",
    "linux-inotify-watch-limit",
    "shell-bad-substitution",
    "shell-heredoc-eof",
    "pg-statement-timeout",
    "mysql-invalid-default",
    "sqlite-no-column",
    "redis-auth-no-password",
    "es-index-read-only",
    "kafka-coordinator-not-available",
    "spark-table-or-view-not-found",
    "docker-bind-source-missing",
    "docker-network-not-found",
    "k8s-taint-not-tolerated",
    "k8s-image-required-value",
    "nginx-bio-new-file-failed",
    "ansible-module-not-found",
    "aws-listbuckets-access-denied",
    "gcp-no-active-account",
    "graphql-cannot-query-field",
    "yarn-package-not-found",
    "venv-ensurepip-failed",
    "java-jvm-create-failed",
    "sklearn-input-nan",
    "tf-resource-exhausted",
    "tf-cudart-missing",
    "matplotlib-agg-backend",
    "matplotlib-no-display",
    "csv-field-limit",
    "pandas-multiple-columns-single",
    "pandas-data-1d",
    "numpy-concat-dimensions",
    "spring-circular-view",
    "java-unsatisfied-link",
    "maven-no-pom",
    "gradle-implementation-method",
    "vba-1004-app-defined",
    "django-no-session-table",
    "django-import-failed",
    "flask-duplicate-endpoint",
    "fastapi-multipart-missing",
    "go-goproxy-off",
    "c-struct-redefinition",
    "c-for-decl-c99",
    "cpp-to-string-old-std",
    "vue-directive-unresolved",
    "vue-missing-template-render",
    "vue-prop-type-check",
    "vuex-unknown-action",
    "pinia-no-active",
    "react-unmounted-setstate",
    "react-too-many-renders",
    "js-dataclone-error",
    "js-invalid-string-length",
    "fe-axios-network-error",
    "arm-armcc-open-source",
    "arm-openocd-init-failed",
    "arm-cube-programmer-activate-ko",
    "ios-undefined-symbols-arm64",
    "fpga-quartus-top-undefined",
    "vhdl-infer-register-edge",
    "unity-dictionary-duplicate-key",
    "godot-invalid-property-access",
    "unreal-access-violation",
    "android-network-main-thread",
    "android-inflate-exception",
    "android-internet-permission",
    "android-cleartext-blocked",
    "android-fragment-not-attached",
    "android-appcompat-theme",
    "android-class-not-found-dex",
    "android-adb-server-down",
    "ios-codesign-failed",
    "ios-multiple-commands-produce",
    "excel-spill-error",
    "excel-calc-error",
    "vba-object-required",
    "excel-xlsx-corrupt-open",
    "excel-csv-num-convert",
    "latex-env-undefined",
    "latex-env-mismatch",
    "latex-paragraph-ended-before",
    "latex-double-superscript",
    "latex-extra-brace-forgotten-dollar",
    "matlab-index-position-bounds",
    "matlab-undefined-function-type",
    "matlab-script-as-function",
    "matlab-array-size-assignment",
    "matlab-vertcat-dimensions",
    "matlab-singular-working-precision",
    "matlab-vectors-plot-length",
    "r-differing-row-numbers",
    "r-more-columns-than-names",
    "r-need-finite-xlim",
    "r-missing-value-if",
    "r-no-applicable-method-predict",
    "julia-package-deps-missing",
    "julia-premature-end-input",
    "haskell-non-exhaustive-patterns",
    "haskell-read-no-parse",
    "erlang-badarith",
    "elixir-no-match-rhs",
    "elixir-function-clause",
    "perl-strict-refs-hash",
    "perl-uninitialized-value",
    "pascal-syntax-semicolon",
    "fortran-array-dim-index",
    "java-illegal-monitor-state",
    "python-cannot-unpack-none",
    "python-none-format-unsupported",
    "numpy-reshape-size-mismatch",
    "numpy-zero-size-reduction",
    "python-winerror-32-file-lock",
    "cv2-src-empty-error",
    "mysql-host-not-allowed",
    "yaml-mapping-values-not-allowed",
    "docker-compose-undefined-service",
    "k8s-unauthorized-server",
    "k8s-no-matches-for-kind",
    "k8s-selector-immutable",
    "terraform-undeclared-resource",
    "nginx-proxy-pass-uri-regex",
    "fe-csp-blocked",
    "fe-mixed-content",
    "fe-element-click-intercepted",
    "fe-chromedriver-not-in-path",
    "fe-devtools-active-port",
    "fe-chromedriver-version-mismatch",
    "test-pytest-fixture-not-found",
    "vscode-exit-code-minus-one",
    "vscode-prelaunchtask-failed",
    "vscode-program-exe-missing",
    "vscode-cannot-find-module-vscode",
    "node-eaddrinuse-3000",
    "node-cannot-find-node-protocol",
    "node-read-econnreset",
    "node-client-network-error",
    "node-fetch-failed",
    "node-unsupported-platform",
    "git-github-port443-timeout",
    "git-not-work-tree",
    "git-unable-write-index",
    "docker-image-in-use-stopped",
    "docker-mounts-denied",
    "docker-manifest-arm64-missing",
    "k8s-missing-selector",
    "nginx-location-not-allowed",
    "nginx-conflicting-server-name",
    "torch-no-kernel-image",
    "py-connection-reset-error",
    "py-winerror-10060-timeout",
    "redis-not-integer",
    "redis-readonly-replica",
    "kafka-unknown-topic-partition",
    "react-invalid-element-type",
    "next-image-invalid-src",
    "next-image-hostname-not-configured",
    "node-webpack-cli-missing",
    "tailwind-unknown-utility",
    "browser-err-blocked-by-client",
    "browser-err-internet-disconnected",
    "browser-err-cert-date-invalid",
    "node-openssl-digital-envelope",
    "node-openssl-legacy-provider",
    "node-unhandled-error-event",
    "node-enospc-device",
    "node-eperm-mkdir",
    "node-pre-gyp",
    "node-binding-gyp-missing",
    "node-gyp-rebuild",
    "node-gyp-python-missing",
    "node-gyp-stack-error",
    "node-unhandled-rejection",
    "fe-aborterror",
    "node-eai-again",
    "node-self-signed-chain",
    "node-socket-io-client",
    "node-tls-insecure-skip-verify",
    "dart-expected-value-type",
    "aws-s3-no-such-key",
    "react-dom-nesting",
    "fe-play-request-interrupted",
    "fe-cross-origin-frame",
    "py-concat-str-bytes",
    "py-fstring-missing-brace",
    "py-assign-function-call",
    "py-unindent-mismatch",
    "py-none-group-attr",
    "react-unknown-dom-prop",
    "torch-device-tensor-mismatch",
    "py-list-no-shape",
    "docker-no-such-image",
]


def _sample_query(entry):
    """把词条第一条 pattern 转成带中文噪声的报错文本，用于验证 top1 不被带偏。"""
    sample = entry.patterns[0].replace(".*", "xxx")
    return f"运行程序时报错：{sample}，请问是什么原因，怎么解决？"


class TestBatchEntries5(unittest.TestCase):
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
        self.assertEqual(failures, [], "第五批新词条回归失败：\n" + "\n".join(failures))


if __name__ == "__main__":
    unittest.main()
