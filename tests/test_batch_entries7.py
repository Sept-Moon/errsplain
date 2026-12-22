"""第七批（第四批 200 条）扩充词条回归测试：覆盖 Python 与环境、数据科学、深度学习、Python Web 框架、Java/Spring、关系型数据库、NoSQL 中间件与其他后端语言。"""

import unittest

from errsplain.database import load_entries
from errsplain.matcher import match

NEW_IDS = [
    "py-json-extra-data",
    "py-json-delimiter",
    "py-argparse-unrecognized",
    "py-argparse-expected-one",
    "py-argparse-conflict",
    "py-typeerror-missing-positional",
    "py-typeerror-unexpected-kwarg",
    "py-syntax-positional-after-keyword",
    "py-pickle-attribute",
    "py-pickle-unpickling",
    "py-configparser-no-section",
    "py-configparser-no-option",
    "py-path-not-a-dir",
    "py-file-exists",
    "py-http-404",
    "py-urlopen-error",
    "py-subprocess-timeout",
    "py-broken-process-pool",
    "py-asyncio-task-pending",
    "py-asyncio-loop-closed",
    "py-asyncio-timeout",
    "pip-requires-python",
    "pip-hash-mismatch",
    "pip-wheel-build-fail",
    "conda-packages-not-found",
    "conda-prefix-exists",
    "poetry-pyproject-missing",
    "py-unicode-decode-cp1252",
    "py-unicode-encode-ascii",
    "py-requests-connection",
    "py-requests-read-timeout",
    "py-re-error-flag",
    "py-struct-unpack",
    "py-shutil-error",
    "py-tar-read",
    "py-smtp-recipients-refused",
    "np-flat-index-oob",
    "np-stack-same-shape",
    "np-split-unequal",
    "np-linalg-min2d",
    "np-broadcast-single-shape",
    "pd-to-datetime-unknown",
    "pd-cut-bin-edges",
    "pd-cut-strictly-monotonic",
    "pd-pivot-duplicate",
    "pd-cut-1d",
    "pd-out-of-bounds-datetime",
    "pd-invalid-index",
    "pd-merge-error",
    "mpl-invalid-rgba",
    "sklearn-feature-names",
    "sklearn-feature-count",
    "sklearn-validation-error",
    "torch-view-size-invalid",
    "torch-target-class-out-of-bounds",
    "torch-inplace-grad-modified",
    "cuda-illegal-memory-access",
    "cuda-device-side-assert",
    "hf-repo-not-found",
    "torch-dataloader-pickle",
    "torch-dim-out-of-range",
    "torch-weight-size-mismatch",
    "tf-cannot-load-graph",
    "django-multiple-objects",
    "django-protected-error",
    "django-conflicting-migrations",
    "django-field-expected-number",
    "django-explicit-app-label",
    "django-object-does-not-exist",
    "django-app-registry-not-ready",
    "flask-build-error",
    "flask-invalid-response",
    "java-pattern-syntax",
    "java-rejected-execution",
    "java-unknown-host",
    "java-resultset-closed",
    "java-uri-syntax",
    "java-malformed-url",
    "java-ssl-handshake",
    "java-connect-refused",
    "java-socket-exception",
    "java-concurrent-cancellation",
    "java-concurrent-execution",
    "java-concurrent-timeout",
    "java-zip-exception",
    "java-text-parse-exception",
    "java-sql-integrity",
    "java-sql-syntax",
    "java-sql-batch",
    "java-security-exception",
    "java-no-outer-instance",
    "java-broken-barrier",
    "java-clone-not-supported",
    "java-interrupted",
    "kotlin-missing-parameter",
    "kotlin-platform-clash",
    "kotlin-infer-type",
    "scala-not-enough-args",
    "scala-member-not-found",
    "scala-type-args",
    "spring-app-run-failed",
    "spring-bean-definition-store",
    "spring-conversion-not-supported",
    "spring-type-mismatch-prop",
    "spring-property-reference",
    "spring-no-converter",
    "spring-media-type-unsupported",
    "spring-request-part-missing",
    "mybatis-invalid-bound-statement",
    "mybatis-too-many-results",
    "mybatis-parameter-not-found",
    "spring-bean-in-creation",
    "spring-bind-exception",
    "spring-data-integrity-violation",
    "spring-bad-sql-grammar",
    "mysql-password-expired",
    "mysql-duplicate-key-name",
    "mysql-cant-drop-missing",
    "mysql-1267-collation",
    "pg-duplicate-column",
    "pg-fk-violation",
    "pg-check-violation",
    "pg-identity-column",
    "pg-invalid-text",
    "sqlite-foreign-key-failed",
    "sqlite-check-constraint",
    "ora-01843",
    "ora-01722",
    "ora-00936",
    "ora-00911",
    "ora-02291",
    "ora-01400",
    "mssql-invalid-column",
    "mssql-identity-insert",
    "mssql-pk-violation",
    "mssql-unique-violation",
    "mssql-conversion-failed",
    "mongo-bulk-write-error",
    "mongo-invalid-argument",
    "mongo-network-timeout",
    "redis-invalid-expire",
    "redis-syntax-error",
    "redis-invalid-float",
    "es-index-not-found",
    "es-version-conflict",
    "es-search-phase",
    "es-document-missing",
    "kafka-offset-out-of-range",
    "kafka-producer-fenced",
    "kafka-fetch-session",
    "rabbitmq-invalid-argument",
    "rabbitmq-connection-forced",
    "rabbitmq-frame-error",
    "rails-validation-failed",
    "ruby-argument-error",
    "cs-key-not-found",
    "cs-argument-null",
    "cs-argument-out-of-range",
    "cs-not-supported",
    "cs-http-request-exception",
    "py-argparse-required-missing",
    "py-json-unterminated-string",
    "py-csv-line-contains-nul",
    "pd-merge-no-common-column",
    "mpl-too-many-figures",
    "java-invalid-path",
    "java-file-already-exists",
    "java-directory-not-empty",
    "java-access-denied-nio",
    "java-zip-data-format",
    "java-illegal-format",
    "java-sql-timeout",
    "java-sql-data",
    "java-ssl-exception",
    "java-certificate-exception",
    "java-http-timeout",
    "java-sql-recoverable",
    "java-sql-transient-connection",
    "java-sql-nontransient-connection",
    "java-interrupted-io",
    "spring-http-message-not-writable",
    "spring-no-handler-found",
    "spring-incorrect-result-size",
    "mybatis-incomplete-element",
    "mssql-string-truncated",
    "pg-division-by-zero",
    "sqlite-nested-transaction",
    "mssql-must-declare-scalar",
    "cs-argument-exception",
    "cs-file-not-found",
    "cs-directory-not-found",
    "cs-task-canceled",
    "cs-json-exception",
    "cs-io-exception",
    "cs-overflow-exception",
    "cs-array-type-mismatch",
    "cs-dll-not-found",
    "cs-type-load",
    "cs-bad-image-format",
    "cs-missing-method",
]


def _sample_query(entry):
    """把词条第一条 pattern 转成带中文噪声的报错文本，用于验证 top1 不被带偏。"""
    sample = entry.patterns[0].replace(".*", "xxx")
    return f"运行程序时报错：{sample}，请问是什么原因，怎么解决？"


class TestBatchEntries7(unittest.TestCase):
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
        self.assertEqual(failures, [], "第七批新词条回归失败：\n" + "\n".join(failures))


if __name__ == "__main__":
    unittest.main()
