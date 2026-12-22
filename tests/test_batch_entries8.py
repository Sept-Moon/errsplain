"""第八批（第五批 200 条）扩充词条回归测试：覆盖 JavaScript/TypeScript、Node 与打包器、前端框架、CSS 与小程序、Android/iOS/Flutter、游戏开发、测试与 CI、办公科研工具与计算机基础课程。"""

import unittest

from errsplain.database import load_entries
from errsplain.matcher import match

NEW_IDS = [
    "js-reduce-no-initial-value",
    "js-failed-to-fetch",
    "js-worker-origin",
    "js-passive-listener",
    "js-invalid-time-value",
    "js-regenerator-runtime",
    "js-invalid-count-value",
    "js-weak-map-key",
    "js-get-head-no-body",
    "js-exports-not-defined",
    "js-jquery-not-defined",
    "js-create-element-invalid",
    "js-redefine-property",
    "js-too-much-recursion",
    "js-const-missing-initializer",
    "js-cross-origin-property",
    "js-btoa-latin1",
    "js-circular-json",
    "js-symbol-to-string",
    "js-promise-resolver-undefined",
    "js-class-needs-new",
    "js-in-operator-null",
    "js-arrow-arguments",
    "ts-2554-arg-count",
    "ts-2769-overload",
    "ts-7053-index",
    "ts-2306-not-module",
    "ts-2688-type-def-file",
    "ts-1016-accessor-ambient",
    "ts-1109-expression-expected",
    "node-err-module-not-found",
    "node-require-esm",
    "node-unknown-file-extension",
    "node-package-exports",
    "npm-404-registry",
    "yarn-lockfile-update",
    "vite-pre-transform-error",
    "vite-outdated-optimize-dep",
    "webpack-build-failed",
    "eslint-oops",
    "eslint-plugin-not-found",
    "rollup-resolve-import",
    "node-out-of-range",
    "node-esm-type-module",
    "node-invalid-url",
    "node-stream-premature-close",
    "browserslist-outdated",
    "node-socket-already-bound",
    "node-invalid-arg-value",
    "pnpm-no-matching-version",
    "react-minified-error",
    "react-uncontrolled-to-controlled",
    "react-router-no-match",
    "vue-define-props-scope",
    "angular-no-value-accessor",
    "angular-expression-changed",
    "react-error-boundary-component",
    "react-missing-displayname",
    "next-router-not-mounted",
    "react-act-warning",
    "angular-cant-find-control",
    "vue-inject-setup",
    "redux-action-type-undefined",
    "angular-circular-dependency",
    "react-form-field-no-onchange",
    "react-suspense-no-fallback",
    "ts-jsx-flag",
    "react-process-not-defined",
    "react-target-container-not-dom",
    "next-font-fetch-failed",
    "react-invalid-ref-prop",
    "angular-pipe-not-found",
    "nuxt-composable-not-defined",
    "vue-router-not-installed",
    "next-config-invalid",
    "css-unknown-property",
    "css-invalid-value",
    "browser-preload-unused",
    "browser-cookie-rejected",
    "wxmp-page-not-registered",
    "wxmp-appjson-invalid",
    "uniapp-page-missing",
    "wxmp-component-not-declared",
    "uniapp-template-root",
    "browser-input-invalid-value",
    "css-invalid-selector",
    "wxmp-navigate-fail",
    "browser-cookie-samesite",
    "harmony-ohpm-dependency",
    "html-missing-alt",
    "android-gradle-jdk-version",
    "android-emulator-terminated",
    "android-exported-required",
    "android-signature-mismatch",
    "android-sdk-license-not-accepted",
    "android-missing-permission-exception",
    "android-ndk-not-configured",
    "android-security-start-service",
    "android-avd-not-found",
    "android-gradle-distribution-download",
    "android-room-migration-missing",
    "android-resource-style-not-found",
    "android-notification-channel-missing",
    "android-install-verification-failed",
    "android-data-binding-not-found",
    "ios-build-input-missing",
    "ios-provisioning-profile",
    "ios-simulator-architecture",
    "swift-missing-argument",
    "swift-type-mismatch",
    "ios-destination-unavailable",
    "flutter-missing-plugin",
    "flutter-build-ios-target",
    "dart-undefined-named-parameter",
    "ios-header-file-not-found",
    "ios-scheme-not-found",
    "dart-required-argument-missing",
    "ios-framework-not-found",
    "swift-package-product",
    "flutter-render-constraint",
    "unity-script-missing-behaviour",
    "unity-animator-state-missing",
    "unity-getcomponent-null",
    "unity-shader-compile-error",
    "unity-missing-asset-reference",
    "godot-signal-connect-error",
    "godot-indentation-error",
    "godot-freed-node-reference",
    "unreal-plugin-load-failed",
    "unreal-missing-import",
    "unreal-shader-map-failed",
    "unity-scene-not-in-build",
    "unity-clip-not-assigned",
    "unreal-engine-crash",
    "unity-monobehaviour-new-keyword",
    "selenium-alert-not-present",
    "unittest-assertion-error",
    "unittest-no-test-method",
    "jest-test-timeout",
    "jest-globals-not-defined",
    "jest-coverage-threshold",
    "selenium-element-not-interactable",
    "selenium-no-such-element",
    "selenium-no-such-frame",
    "selenium-session-not-created",
    "playwright-navigation-failed",
    "playwright-browser-launch",
    "postman-assertion-fail",
    "gha-setup-node",
    "jenkins-git-clone",
    "gha-action-not-found",
    "selenium-timeout-exception",
    "postman-collection-script",
    "cypress-no-test-file",
    "cypress-element-visibility",
    "excel-num-error",
    "excel-getting-data",
    "word-file-unreadable",
    "word-macro-disabled",
    "vba-overflow",
    "vba-div-zero",
    "vba-file-not-found",
    "latex-citation-undefined",
    "latex-package-conflict",
    "latex-bib-not-found",
    "md-heading-space",
    "matlab-parse-error",
    "matlab-unbalanced-paren",
    "r-object-not-found",
    "r-ggplot-object",
    "r-argument-mismatch",
    "latex-missing-document",
    "matlab-cell-contents",
    "r-factor-level",
    "wps-save-format",
    "r-plot-device",
    "md-reference-label-undefined",
    "word-error-bookmark-not-defined",
    "excel-protected-sheet",
    "md-code-block",
    "cs-trace-breakpoint-trap",
    "cs-aborted-signal",
    "oj-address-sanitizer",
    "bison-shift-reduce-conflict",
    "flex-scanner-jammed",
    "flex-unrecognized-char",
    "os-environment-variable",
    "cs-quit-signal",
    "gl-shader-compile-error",
    "gl-link-program-failed",
    "gl-context-creation-failed",
    "ds-out-of-memory",
    "ds-stack-around-corrupted",
    "cs-memory-leak",
    "gl-invalid-framebuffer",
    "js-source-map-load",
    "js-resizeobserver-loop",
    "js-pushstate-origin-null",
    "js-xhr-file-cors",
    "js-postmessage-origin-mismatch",
]


def _sample_query(entry):
    """把词条第一条 pattern 转成带中文噪声的报错文本，用于验证 top1 不被带偏。"""
    sample = entry.patterns[0].replace(".*", "xxx")
    return f"运行程序时报错：{sample}，请问是什么原因，怎么解决？"


class TestBatchEntries8(unittest.TestCase):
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
        self.assertEqual(failures, [], "第八批新词条回归失败：\n" + "\n".join(failures))


if __name__ == "__main__":
    unittest.main()
