"""诊断引擎测试：文本抽取准确性 + 检查函数不崩 + CLI 分派。"""

import io
import json
import socket
import tempfile
import threading
import time
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from errsplain import diagnose as dg
from errsplain.cli import main


class TestExtraction(unittest.TestCase):
    def test_extract_module(self):
        cases = [
            ("ModuleNotFoundError: No module named 'flask'", "flask"),
            ('No module named "numpy"', "numpy"),
            ("Cannot find module 'lodash'", "lodash"),
            ("No module named 'a.b.c'", "a.b.c"),
        ]
        for text, expect in cases:
            with self.subTest(text=text[:40]):
                self.assertEqual(dg.extract_module(text), expect)

    def test_extract_port(self):
        cases = [
            ("listen EADDRINUSE :::3000", 3000),
            ("listen EADDRINUSE ::: 51548", 51548),
            ("Failed to connect to localhost port 8080", 8080),
            ("127.0.0.1:5432 refused", 5432),
            ("时间是 12:30 开会", None),  # 不能把时间当端口
            ("10:00-11:00", None),
            ("2026-12-09 12:30:45", None),  # 时间戳秒数不能当端口
            ("2026-12-09T12:30:45Z", None),
            ("[2026-12-09 08:15:30] 启动服务", None),
            ("错误: 端口 8080 被占用", 8080),
            ("could not connect to server: port=5432", 5432),
            ("server.port: 9090 failed", 9090),
            ("import port 12345", 12345),
        ]
        for text, expect in cases:
            with self.subTest(text=text[:34]):
                self.assertEqual(dg.extract_port(text), expect)

    def test_extract_path(self):
        self.assertEqual(dg.extract_path("Permission denied: /var/log/app.log"), "/var/log/app.log")
        self.assertEqual(
            dg.extract_path("open C:\\Windows\\hosts failed"), "C:\\Windows\\hosts"
        )
        self.assertEqual(
            dg.extract_path("No such file or directory: 'config.yaml'"), "config.yaml"
        )
        self.assertEqual(
            dg.extract_path(r'cannot open "C:\Program Files\App\app.exe" for reading'),
            r"C:\Program Files\App\app.exe",
        )
        self.assertEqual(
            dg.extract_path(r'failed to read "\\server\share\logs\build.log"'),
            r"\\server\share\logs\build.log",
        )
        # URL 不应被当路径
        self.assertIsNone(dg.extract_path("GET http://example.com/a/b failed"))

    def test_extract_command(self):
        self.assertEqual(dg.extract_command("bash: foo: command not found"), "foo")
        self.assertEqual(dg.extract_command("'npm' 不是内部或外部命令"), "npm")

    def test_extract_host(self):
        self.assertEqual(
            dg.extract_host("curl: (6) Could not resolve host: example.com"), "example.com"
        )
        self.assertEqual(
            dg.extract_host("Error: getaddrinfo ENOTFOUND api.example.com"),
            "api.example.com",
        )
        self.assertEqual(
            dg.extract_host("dial tcp: lookup db.example.com: no such host"),
            "db.example.com",
        )
        self.assertEqual(
            dg.extract_host("socket.gaierror: [Errno -2] getaddrinfo EAI_NONAME bad.example.org"),
            "bad.example.org",
        )

    def test_extract_env_vars(self):
        cases = [
            ("KeyError: 'DATABASE_URL'", ["DATABASE_URL"]),
            ("process.env.STRIPE_SECRET_KEY is undefined", ["STRIPE_SECRET_KEY"]),
            ("$JAVA_HOME: unbound variable", ["JAVA_HOME"]),
            ("hello world", []),
        ]
        for text, expect in cases:
            with self.subTest(text=text[:38]):
                self.assertEqual(dg.extract_env_vars(text), expect)

    def test_extract_tool(self):
        self.assertEqual(dg.extract_tool("bash: docker: command not found"), "docker")
        self.assertEqual(dg.extract_tool("kubectl get pods error"), "kubectl")
        self.assertIsNone(dg.extract_tool("just a normal sentence"))


class TestSecretsNeverLeak(unittest.TestCase):
    """环境变量的值绝不能出现在输出里——这是安全底线。"""

    def test_env_value_masked(self):
        import os

        os.environ["ERRSPLAIN_TEST_SECRET"] = "super-secret-value-12345"
        try:
            f = dg.check_env_var("ERRSPLAIN_TEST_SECRET")
            self.assertTrue(f.ok)
            self.assertNotIn("super-secret-value-12345", f.value)
            self.assertIn("***", f.value)
        finally:
            del os.environ["ERRSPLAIN_TEST_SECRET"]

    def test_proxy_credentials_masked(self):
        import os

        os.environ["HTTPS_PROXY"] = "http://user:password@proxy.corp:8080"
        try:
            f = dg.check_proxy_env()
            self.assertNotIn("password", f.value)
            self.assertIn("***@", f.value)
        finally:
            os.environ.pop("HTTPS_PROXY", None)

    def test_short_secret_still_masked(self):
        import os

        os.environ["ERRSPLAIN_TINY"] = "ab"
        try:
            f = dg.check_env_var("ERRSPLAIN_TINY")
            self.assertNotIn("ab", f.value.replace("***", ""))
        finally:
            del os.environ["ERRSPLAIN_TINY"]


class TestChecksDoNotCrash(unittest.TestCase):
    """任何检查都不该抛异常——诊断是增强功能，不能拖垮主流程。"""

    def test_module_check(self):
        f = dg.check_module("json")  # 内置模块，必然存在
        self.assertTrue(f.ok)
        f2 = dg.check_module("definitely_not_a_real_module_xyz")
        self.assertFalse(f2.ok)

    def test_node_module_skips_python_check(self):
        """Node 包不能开 pip 药方，也不该跑 Python import 探测。"""
        findings = dg.diagnose("Error: Cannot find module 'lodash'")
        titles = [f.title for f in findings]
        self.assertTrue(any(t.startswith("node_modules/lodash") for t in titles))
        self.assertFalse(any(t.startswith("模块 lodash") for t in titles))
        self.assertFalse(any(t == "Python 包 lodash" for t in titles))
        for f in findings:
            self.assertNotIn("pip install", f.hint)

    def test_python_module_skips_node_check(self):
        findings = dg.diagnose("ModuleNotFoundError: No module named 'definitely_not_real_xyz'")
        titles = [f.title for f in findings]
        self.assertTrue(any(t.startswith("模块 definitely_not_real_xyz") for t in titles))
        self.assertFalse(any("node_modules" in t for t in titles))

    def test_command_check(self):
        f = dg.check_command("definitely_not_a_real_command_xyz")
        self.assertFalse(f.ok)

    def test_path_check_missing(self):
        f = dg.check_path("/definitely/not/a/real/path/xyz")
        self.assertFalse(f.ok)
        self.assertIn("不存在", f.value)

    def test_disk_and_memory(self):
        self.assertTrue(dg.check_disk().value)
        self.assertTrue(dg.check_memory().value)

    def test_darwin_memory_parses_vm_stat(self):
        """macOS 没有 /proc/meminfo，要走 sysctl + vm_stat 这条分支。"""
        vm_stat = (
            "Mach Virtual Memory Statistics: (page size of 4096 bytes)\n"
            "Pages free:                              100000.\n"
            "Pages active:                            200000.\n"
            "Pages inactive:                          150000.\n"
            "Pages speculative:                        10000.\n"
        )

        def fake_run(cmd, **kwargs):
            if cmd[0] == "sysctl" and cmd[-1] == "hw.pagesize":
                return SimpleNamespace(stdout="4096\n")
            if cmd[0] == "sysctl":
                return SimpleNamespace(stdout=str(16 * 1024 ** 3) + "\n")
            return SimpleNamespace(stdout=vm_stat)

        with patch.object(dg, "IS_WINDOWS", False), patch.object(
            dg.sys, "platform", "darwin"
        ), patch.object(dg.subprocess, "run", side_effect=fake_run):
            finding = dg.check_memory()
        self.assertIn("共 16.0 GB", finding.value)
        self.assertNotIn("无法检测", finding.value)

    def test_darwin_memory_degrades_when_tools_missing(self):
        """没有 sysctl / vm_stat 时只标「无法检测」，绝不抛异常。"""
        with patch.object(dg, "IS_WINDOWS", False), patch.object(
            dg.sys, "platform", "darwin"
        ), patch.object(dg.subprocess, "run", side_effect=OSError("没有 sysctl")):
            finding = dg.check_memory()
        self.assertIn("无法检测", finding.value)

    def test_port_free(self):
        # 找一个确定空闲的端口
        s = socket.socket()
        s.bind(("127.0.0.1", 0))
        free = s.getsockname()[1]
        s.close()
        f = dg.check_port(free)
        self.assertIsNotNone(f.value)

    def test_diagnose_empty_returns_empty(self):
        self.assertEqual(dg.diagnose("hello world"), [])

    def test_dns_success(self):
        infos = [(socket.AF_INET, socket.SOCK_STREAM, 6, "", ("192.0.2.1", 0))]
        with patch.object(dg.socket, "getaddrinfo", return_value=infos):
            finding = dg.check_dns("example.test")
        self.assertTrue(finding.ok)
        self.assertIn("192.0.2.1", finding.value)

    def test_dns_timeout_returns_promptly(self):
        release = threading.Event()

        def slow_resolve(host, port):
            release.wait(5)
            return []

        try:
            with patch.object(dg.socket, "getaddrinfo", side_effect=slow_resolve), \
                    patch.object(dg, "_TIMEOUT", 0.02):
                started = time.perf_counter()
                finding = dg.check_dns("slow.example")
                elapsed = time.perf_counter() - started
        finally:
            release.set()
        self.assertLess(elapsed, 1.0)
        self.assertIn("超时", finding.value)

    def test_diagnose_never_raises(self):
        for text in ["", "??", "a" * 5000, "No module named", ":99999", "C:\\"]:
            with self.subTest(text=text[:20]):
                dg.diagnose(text)  # 不抛异常即通过

    def test_tool_check_missing(self):
        f = dg.check_tool("definitely_not_a_tool_xyz")
        self.assertFalse(f.ok)

    def test_tool_check_present(self):
        # node 在本机存在（由环境确认过）；不存在也不应崩
        f = dg.check_tool("node")
        self.assertIsNotNone(f.value)

    def test_pip_package_present(self):
        f = dg.check_pip_package("pip")
        self.assertTrue(f.ok)

    def test_pip_package_missing(self):
        f = dg.check_pip_package("definitely_not_installed_pkg_xyz")
        self.assertFalse(f.ok)

    def test_proxy_env_no_crash(self):
        f = dg.check_proxy_env()
        self.assertIsNotNone(f.value)

    def test_docker_graceful_when_missing(self):
        """没装 docker 时应明确报告，而不是抛异常。"""
        findings = dg.check_docker()
        self.assertTrue(findings)
        if not dg.shutil.which("docker"):
            self.assertFalse(findings[0].ok)

    def test_inode_check(self):
        f = dg.check_inode()
        self.assertIsNotNone(f.value)

    def test_disk_zero_total_does_not_crash(self):
        with patch.object(
            dg.shutil, "disk_usage",
            return_value=SimpleNamespace(total=0, used=0, free=0),
        ):
            finding = dg.check_disk()
        self.assertIn("无法检测", finding.value)

    def test_disk_relative_path_checks_current_drive(self):
        import os

        with tempfile.TemporaryDirectory() as td:
            old_cwd = os.getcwd()
            try:
                os.chdir(td)
                with patch.object(
                    dg.shutil, "disk_usage",
                    return_value=SimpleNamespace(total=10 * 1024**3, used=1, free=9 * 1024**3),
                ) as 用量:
                    dg.check_disk("build.log")
                expected = Path(td).anchor or ("C:\\" if dg.IS_WINDOWS else "/")
                self.assertEqual(str(用量.call_args.args[0]), expected)
            finally:
                os.chdir(old_cwd)

    def test_port_out_of_range_is_rejected(self):
        for value in (0, 70000, -1):
            with self.subTest(value=value):
                finding = dg.check_port(value)
                self.assertIn("无法检测", finding.value)

    def test_win_proc_name_ignores_tasklist_info_message(self):
        fake = SimpleNamespace(stdout="信息: 没有运行的任务匹配指定标准。\n")
        with patch.object(dg.subprocess, "run", return_value=fake):
            self.assertEqual(dg._win_proc_name("99999"), "")

    def test_win_proc_name_parses_csv(self):
        fake = SimpleNamespace(stdout='"chrome.exe","1234","Console","1","100,000 K"\n')
        with patch.object(dg.subprocess, "run", return_value=fake):
            self.assertEqual(dg._win_proc_name("1234"), "chrome.exe")

    def test_node_modules_rejects_traversal(self):
        for pkg in ("../secret", "..\\secret", "/etc/passwd"):
            with self.subTest(pkg=pkg):
                finding = dg.check_node_modules(pkg)
                self.assertIn("不合法", finding.value)

    def test_npm_package_reads_utf8_bom_json(self):
        import os

        with tempfile.TemporaryDirectory() as td:
            old_cwd = os.getcwd()
            try:
                os.chdir(td)
                Path("package.json").write_bytes(
                    b"\xef\xbb\xbf"
                    + json.dumps({"dependencies": {"demo-pkg": "^1.2.0"}}).encode("utf-8")
                )
                nm = Path("node_modules") / "demo-pkg"
                nm.mkdir(parents=True)
                (nm / "package.json").write_bytes(
                    b"\xef\xbb\xbf" + json.dumps({"version": "1.2.3"}).encode("utf-8")
                )
                finding = dg.check_npm_package("demo-pkg")
                self.assertIn("已装 1.2.3", finding.value)
                self.assertIn("^1.2.0", finding.value)
            finally:
                os.chdir(old_cwd)

    def test_npm_package_malformed_dependencies_does_not_crash(self):
        import os

        with tempfile.TemporaryDirectory() as td:
            old_cwd = os.getcwd()
            try:
                os.chdir(td)
                Path("package.json").write_text(
                    json.dumps({"dependencies": ["not", "a", "dict"]}),
                    encoding="utf-8",
                )
                finding = dg.check_npm_package("demo-pkg")
                self.assertIn("未安装", finding.value)
            finally:
                os.chdir(old_cwd)

    def test_port_owner_unix_filters_ss_by_port(self):
        """ss 输出全部监听，必须只挑目标端口的行。"""
        ss_out = (
            "State  Recv-Q Send-Q Local Address:Port Peer Address:Port Process\n"
            "LISTEN 0      128    0.0.0.0:3000       0.0.0.0:*         users:((\"app3000\",pid=111,fd=3))\n"
            "LISTEN 0      128    0.0.0.0:3001       0.0.0.0:*         users:((\"app3001\",pid=222,fd=4))\n"
            "LISTEN 0      128    0.0.0.0:80800      0.0.0.0:*         users:((\"other\",pid=333,fd=5))\n"
        )

        def fake_run(cmd, **kwargs):
            if cmd[0] == "lsof":
                raise FileNotFoundError("no lsof")
            return SimpleNamespace(returncode=0, stdout=ss_out)

        with patch.object(dg, "IS_WINDOWS", False), patch.object(
            dg.subprocess, "run", side_effect=fake_run
        ):
            f3001 = dg.check_port_owner(3001)
            f8080 = dg.check_port_owner(8080)
        self.assertIn("app3001", f3001.value)
        self.assertNotIn("app3000", f3001.value)
        self.assertIn("未发现", f8080.value)
        self.assertNotIn("other", f8080.value)

    def test_port_owner_lsof_header_only_falls_back_to_ss(self):
        def fake_run(cmd, **kwargs):
            if cmd[0] == "lsof":
                return SimpleNamespace(returncode=0, stdout="COMMAND PID USER FD TYPE DEVICE SIZE/OFF NODE NAME\n")
            return SimpleNamespace(
                returncode=0,
                stdout="LISTEN 0 128 127.0.0.1:5432 0.0.0.0:* users:((\"postgres\",pid=9,fd=3))\n",
            )

        with patch.object(dg, "IS_WINDOWS", False), patch.object(
            dg.subprocess, "run", side_effect=fake_run
        ):
            finding = dg.check_port_owner(5432)
        self.assertIn("postgres", finding.value)

    def test_port_owner_windows_only_uses_listening_rows(self):
        netstat = (
            "  TCP    127.0.0.1:50000    127.0.0.1:8080    ESTABLISHED    111\n"
            "  TCP    0.0.0.0:8080       0.0.0.0:0       LISTENING      222\n"
        )
        fake = SimpleNamespace(stdout=netstat)
        with patch.object(dg, "IS_WINDOWS", True), patch.object(
            dg.subprocess, "run", return_value=fake
        ), patch.object(dg, "_win_proc_name", return_value="python.exe"):
            finding = dg.check_port_owner(8080)
        self.assertIn("PID 222", finding.value)
        self.assertNotIn("111", finding.value)
        self.assertIn("taskkill /PID 222 /F", finding.hint)

    def test_npm_package_rejects_traversal_before_touching_files(self):
        for name in ("../secret", "..\\secret", "/etc/passwd", "C:\\Windows"):
            with self.subTest(name=name):
                finding = dg.check_npm_package(name)
                self.assertIn("不合法", finding.value)
                self.assertFalse(finding.ok)


class TestDiagnoseCli(unittest.TestCase):
    def test_diagnose_module(self):
        buf = io.StringIO()
        with redirect_stdout(buf), redirect_stderr(buf):
            rc = main(["diagnose", "ModuleNotFoundError: No module named 'definitely_not_real_xyz'"])
        out = buf.getvalue()
        self.assertEqual(rc, 0)
        self.assertIn("当前解释器", out)

    def test_diagnose_no_checkable(self):
        buf = io.StringIO()
        with redirect_stdout(buf), redirect_stderr(buf):
            rc = main(["diagnose", "hello world"])
        self.assertEqual(rc, 1)

    def test_diagnose_file_strips_utf8_bom(self):
        with tempfile.TemporaryDirectory() as td:
            path = Path(td) / "error.log"
            path.write_bytes(
                b"\xef\xbb\xbfModuleNotFoundError: No module named 'demo'"
            )
            buf = io.StringIO()
            with patch("errsplain.diagcmd.diagnose", return_value=[]) as mocked:
                with redirect_stdout(buf), redirect_stderr(buf):
                    rc = main(["diagnose", "--file", str(path)])
            self.assertEqual(rc, 1)
            text = mocked.call_args.args[0]
            self.assertTrue(text.startswith("ModuleNotFoundError"))

    def test_diagnose_help(self):
        buf = io.StringIO()
        with redirect_stdout(buf), redirect_stderr(buf), self.assertRaises(SystemExit) as cm:
            main(["diagnose", "--help"])
        self.assertEqual(cm.exception.code, 0)
        self.assertIn("只读", buf.getvalue())

    def test_diagnose_flag_with_query(self):
        buf = io.StringIO()
        with redirect_stdout(buf):
            rc = main(["ModuleNotFoundError: No module named 'flask'", "--diagnose", "--no-color"])
        out = buf.getvalue()
        self.assertEqual(rc, 0)
        self.assertIn("现场诊断", out)

    def test_json_remains_list_without_diagnose(self):
        buf = io.StringIO()
        with redirect_stdout(buf):
            rc = main(["--json", "ModuleNotFoundError: No module named 'flask'"])
        self.assertEqual(rc, 0)
        self.assertIsInstance(json.loads(buf.getvalue()), list)

    def test_json_includes_structured_diagnosis(self):
        buf = io.StringIO()
        with redirect_stdout(buf):
            rc = main([
                "--json",
                "--diagnose",
                "ModuleNotFoundError: No module named 'definitely_not_real_xyz'",
            ])
        self.assertEqual(rc, 0)
        payload = json.loads(buf.getvalue())
        self.assertIsInstance(payload["matches"], list)
        self.assertTrue(payload["matches"])
        self.assertTrue(
            any(
                finding["title"] == "模块 definitely_not_real_xyz"
                for finding in payload["diagnosis"]
            )
        )


class TestPureHelpers(unittest.TestCase):
    """不依赖本机环境的纯函数：脱敏、可检查对象判定、结果渲染。"""

    def test_mask_empty(self):
        self.assertEqual(dg._mask(""), "(空字符串)")
        self.assertEqual(dg._mask("   "), "(空字符串)")

    def test_mask_short(self):
        self.assertEqual(dg._mask("ab"), "***（已设置，长度 2）")

    def test_mask_long(self):
        out = dg._mask("secret12345")
        self.assertTrue(out.startswith("se***"))
        self.assertIn("长度 11", out)
        self.assertNotIn("secret12345", out)

    def test_mask_url_creds(self):
        url = "http://user:password@proxy.corp:8080/x"
        self.assertEqual(dg._mask_url_creds(url), "http://***@proxy.corp:8080/x")
        self.assertEqual(dg._mask_url_creds("https://example.com/a"), "https://example.com/a")

    def test_mask_url_query_secrets(self):
        cases = [
            (
                "https://api.test/x?token=abc123&foo=bar",
                "https://api.test/x?token=***&foo=bar",
            ),
            (
                "https://api.test/x?a=1&API_KEY=xyz&password=p@ss#frag",
                "https://api.test/x?a=1&API_KEY=***&password=***#frag",
            ),
            (
                "http://user:p@ss@proxy.corp:8080/x?secret=s1&access_token=t1",
                "http://***@proxy.corp:8080/x?secret=***&access_token=***",
            ),
            # 查询里的邮箱不是 userinfo，不能被误伤成 //***@
            (
                "https://example.com/login?email=a@b.com",
                "https://example.com/login?email=a@b.com",
            ),
        ]
        for raw, expected in cases:
            with self.subTest(raw=raw):
                out = dg._mask_url_creds(raw)
                self.assertEqual(out, expected)
                for secret in ("abc123", "xyz", "p@ss", "s1", "t1"):
                    self.assertNotIn(secret, out)

    def test_cert_expiry_parse_handles_garbage(self):
        self.assertIsNone(dg._parse_cert_expiry("not a date"))
        self.assertIsNone(dg._parse_cert_expiry(""))
        parsed = dg._parse_cert_expiry("Jan 01 00:00:00 2030 GMT")
        self.assertIsNotNone(parsed)
        self.assertEqual(parsed.year, 2030)

    def test_has_checkable(self):
        self.assertTrue(dg.has_checkable("No module named 'flask'"))
        self.assertTrue(dg.has_checkable("listen EADDRINUSE :::3000"))
        self.assertTrue(dg.has_checkable("Permission denied: /var/log/app.log"))
        self.assertTrue(dg.has_checkable("bash: foo: command not found"))
        self.assertTrue(dg.has_checkable("Could not resolve host: example.com"))
        self.assertFalse(dg.has_checkable("hello world, have a nice day"))

    def test_render_empty(self):
        self.assertEqual(dg.render([]), "")

    def test_render_finding(self):
        f = dg.Finding("模块 flask", "✅ 已安装", "无需处理", ok=True)
        out = dg.render([f])
        self.assertIn("模块 flask", out)
        self.assertIn("已安装", out)
        self.assertIn("无需处理", out)
        self.assertNotIn("\033[", out)


class TestDiskCheckGuards(unittest.TestCase):
    def test_expanduser_runtime_error_returns_finding_instead_of_raising(self):
        with patch.object(dg.Path, "expanduser", side_effect=RuntimeError("no home")):
            finding = dg.check_disk("~/build.log")
        self.assertIn("无法检测", finding.value)

    def test_certificate_rejects_empty_host_and_invalid_port(self):
        self.assertIn("域名", dg.check_certificate("  ").value)
        for port in (0, 65536, -1, True, "443"):
            with self.subTest(port=port):
                finding = dg.check_certificate("example.com", port)  # type: ignore[arg-type]
                self.assertIn("端口", finding.value)

    def test_port_owner_rejects_out_of_range_port(self):
        for port in (0, 70000, -1, True):
            with self.subTest(port=port):
                finding = dg.check_port_owner(port)
                self.assertIn("无法检测", finding.value)

    def test_docker_port_rejects_invalid_port(self):
        for port in (0, 65536, -2, False):
            with self.subTest(port=port):
                finding = dg.check_docker_port(port)
                self.assertIn("无法检测", finding.value)

    def test_inode_expanduser_runtime_error_does_not_raise(self):
        with patch.object(dg, "IS_WINDOWS", False), patch.object(
            dg.Path, "expanduser", side_effect=RuntimeError("no home")
        ):
            finding = dg.check_inode("~/x")
        self.assertIn("无法检测", finding.value)

    def test_docker_ps_failure_is_reported(self):
        ok = SimpleNamespace(returncode=0, stdout="1.27.0\n")
        bad = SimpleNamespace(returncode=1, stdout="")
        with patch.object(dg.shutil, "which", return_value="docker"), patch.object(
            dg.subprocess, "run", side_effect=[ok, bad]
        ):
            findings = dg.check_docker()
        self.assertTrue(any("无法查询" in f.value for f in findings))


if __name__ == "__main__":
    unittest.main()
