"""自动翻译 hook 的测试：安装幂等、卸载干净、CLI 分派、静默模式。"""

import io
import os
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from errsplain import hooks
from errsplain.cli import main


class TestHookHelpers(unittest.TestCase):
    def test_bom_detection(self):
        self.assertEqual(hooks._bom(b"\xef\xbb\xbfabc")[0], "utf-8-sig")
        self.assertEqual(hooks._bom(b"\xff\xfeabc")[0], "utf-16-le")
        self.assertEqual(hooks._bom(b"plain")[0], "utf-8")

    def test_line_ending(self):
        self.assertEqual(hooks._line_ending(b"a\r\nb"), b"\r\n")
        self.assertEqual(hooks._line_ending(b"a\nb"), b"\n")

    def test_decode_utf16le(self):
        raw = b"\xff\xfe" + "配置".encode("utf-16-le")
        self.assertIn("配置", hooks._decode(raw))

    def test_remove_block_without_block_returns_raw(self):
        raw = "# 原配置\nexport FOO=1\n".encode("utf-8")
        self.assertEqual(hooks._remove_block(raw), raw)

    def test_replace_empty_raw(self):
        out = hooks._replace_block(b"", hooks.SCRIPTS["bash"])
        self.assertIn(hooks.BEGIN, out.decode("utf-8"))

    def test_bom_crlf_append_keeps_crlf_only(self):
        """UTF-8 BOM + CRLF 配置追加块时，不能混入裸 LF。"""
        profile = "# 我的配置\r\n$env:FOO = '1'\r\n"
        raw = b"\xef\xbb\xbf" + profile.encode("utf-8")
        out = hooks._replace_block(raw, hooks.SCRIPTS["powershell"])
        self.assertTrue(out.startswith(b"\xef\xbb\xbf"))
        text = out[3:].decode("utf-8")
        self.assertIn("# 我的配置", text)
        self.assertIn(hooks.BEGIN, text)
        self.assertEqual(text.replace("\r\n", "").count("\n"), 0, "出现裸 LF")

    def test_utf16_crlf_append_keeps_crlf_only(self):
        raw = b"\xff\xfe" + "我的配置\r\n".encode("utf-16-le")
        out = hooks._replace_block(raw, hooks.SCRIPTS["powershell"])
        text = out[2:].decode("utf-16-le")
        self.assertIn("我的配置", text)
        self.assertEqual(text.replace("\r\n", "").count("\n"), 0)

    def test_ansi_crlf_append_keeps_crlf_only(self):
        raw = b"# cfg\r\nexport FOO=1\r\n"
        out = hooks._replace_block(raw, hooks.SCRIPTS["bash"])
        self.assertEqual(out.replace(b"\r\n", b"").count(b"\n"), 0)

    def test_remove_block_leaves_no_bom_only_file(self):
        raw = b"\xef\xbb\xbf" + hooks.SCRIPTS["powershell"].encode("utf-8")
        self.assertEqual(hooks._remove_block(raw), b"")
        raw16 = b"\xff\xfe" + hooks.SCRIPTS["bash"].encode("utf-16-le")
        self.assertEqual(hooks._remove_block(raw16), b"")

    def test_reversed_markers_are_not_treated_as_installed_block(self):
        raw = b"\xef\xbb\xbf" + (hooks.END + "\n原本配置\n" + hooks.BEGIN).encode("utf-8")
        self.assertFalse(hooks._has_block(raw))
        self.assertEqual(hooks._remove_block(raw), raw)
        replaced = hooks._replace_block(raw, hooks.SCRIPTS["powershell"])
        text = replaced[3:].decode("utf-8")
        self.assertIn("原本配置", text)

    def test_partial_block_without_end_not_counted(self):
        raw = b"\xef\xbb\xbf" + (hooks.BEGIN + "\n旧片段\n").encode("utf-8")
        self.assertFalse(hooks._has_block(raw))
        replaced = hooks._replace_block(raw, hooks.SCRIPTS["powershell"])
        self.assertTrue(hooks._has_block(replaced))

    def test_status_partial_block_reports_not_installed(self):
        with tempfile.TemporaryDirectory() as td:
            target = Path(td) / ".bashrc"
            target.write_text(hooks.BEGIN + "\n旧片段\n", encoding="utf-8")
            self.assertIn("未安装", hooks.status("bash", target=target))

    def test_backup_same_second_does_not_overwrite(self):
        with tempfile.TemporaryDirectory() as td:
            target = Path(td) / ".bashrc"
            target.write_text("first", encoding="utf-8")
            fake_now = SimpleNamespace(strftime=lambda _fmt: "20270101-120000")
            with patch.object(hooks, "datetime") as dt:
                dt.now.return_value = fake_now
                first = hooks._backup(target)
                target.write_text("second", encoding="utf-8")
                second = hooks._backup(target)
            self.assertIsNotNone(first)
            self.assertIsNotNone(second)
            self.assertNotEqual(first, second)
            self.assertEqual(first.read_bytes(), b"first")
            self.assertEqual(second.read_bytes(), b"second")

    def test_detect_shell(self):
        with patch.dict(os.environ, {"ZSH_VERSION": "5.9"}):
            self.assertEqual(hooks.detect_shell(), "zsh")
        with patch.dict(os.environ, {"SHELL": "/bin/bash", "ZSH_VERSION": ""}):
            self.assertEqual(hooks.detect_shell(), "bash")

    def test_status_missing_file(self):
        with tempfile.TemporaryDirectory() as td:
            target = Path(td) / "nope.bashrc"
            self.assertIn("不存在", hooks.status("bash", target=target))

    def test_status_not_installed(self):
        with tempfile.TemporaryDirectory() as td:
            target = Path(td) / ".bashrc"
            target.write_text("# 原配置\n", encoding="utf-8")
            self.assertIn("未安装", hooks.status("bash", target=target))

    def test_uninstall_missing_file(self):
        with tempfile.TemporaryDirectory() as td:
            target = Path(td) / "nope.bashrc"
            self.assertIn("无需卸载", hooks.uninstall("bash", target=target))

    def test_uninstall_without_block(self):
        with tempfile.TemporaryDirectory() as td:
            target = Path(td) / ".bashrc"
            target.write_text("# 原配置\n", encoding="utf-8")
            self.assertIn("没有找到", hooks.uninstall("bash", target=target))


class TestHookInstall(unittest.TestCase):
    def test_install_then_idempotent(self):
        with tempfile.TemporaryDirectory() as td:
            target = Path(td) / ".bashrc"
            target.write_text("# my original config\nexport FOO=1\n", encoding="utf-8")

            hooks.install("bash", target=target)
            first = target.read_text(encoding="utf-8")
            self.assertIn(hooks.BEGIN, first)
            self.assertIn("export FOO=1", first, "原配置必须保留")

            hooks.install("bash", target=target)  # 再装一次
            second = target.read_text(encoding="utf-8")
            self.assertEqual(second.count(hooks.BEGIN), 1, "重复安装不应产生多个块")

    def test_uninstall_leaves_original(self):
        with tempfile.TemporaryDirectory() as td:
            target = Path(td) / ".bashrc"
            target.write_text("# my original config\nexport FOO=1\n", encoding="utf-8")
            hooks.install("bash", target=target)
            hooks.uninstall("bash", target=target)
            after = target.read_text(encoding="utf-8")
            self.assertNotIn(hooks.BEGIN, after)
            self.assertIn("export FOO=1", after)

    def test_install_preserves_utf16le_profile(self):
        """UTF-16LE 的 PowerShell profile 装 hook 不能丢 BOM、不能吃中文。"""
        with tempfile.TemporaryDirectory() as td:
            target = Path(td) / "Microsoft.PowerShell_profile.ps1"
            raw = b"\xff\xfe" + "我的 PowerShell 配置\nexport FOO=1\n".encode("utf-16-le")
            target.write_bytes(raw)
            hooks.install("powershell", target=target)
            after = target.read_bytes()
            self.assertTrue(after.startswith(b"\xff\xfe"))
            text = after.decode("utf-16-le", errors="replace")
            self.assertIn("我的 PowerShell 配置", text)
            self.assertIn("export FOO=1", text)
            self.assertIn(hooks.BEGIN, text)

    def test_install_preserves_gbk_bashrc(self):
        """GBK 配置里的中文不能被替换成乱码。"""
        with tempfile.TemporaryDirectory() as td:
            target = Path(td) / ".bashrc"
            target.write_bytes("我的 bash 配置\nexport FOO=1\n".encode("gb18030"))
            hooks.install("bash", target=target)
            after = target.read_bytes().decode("gb18030", errors="replace")
            self.assertIn("我的 bash 配置", after)
            self.assertIn("export FOO=1", after)

    def test_uninstall_restores_original_text(self):
        with tempfile.TemporaryDirectory() as td:
            target = Path(td) / ".bashrc"
            target.write_bytes("我的配置\nexport FOO=1\n".encode("gb18030"))
            hooks.install("bash", target=target)
            hooks.uninstall("bash", target=target)
            after = target.read_bytes().decode("gb18030", errors="replace")
            self.assertNotIn(hooks.BEGIN, after)
            self.assertIn("我的配置", after)
            self.assertIn("export FOO=1", after)

    def test_script_has_interactive_guard(self):
        """bash/zsh 脚本必须只在交互式 shell 生效，绝不污染 CI/脚本。"""
        self.assertIn("case $- in", hooks.SCRIPTS["bash"])
        self.assertIn("*i*", hooks.SCRIPTS["bash"])
        self.assertIn("interactive", hooks.SCRIPTS["zsh"])

    def test_all_shells_supported(self):
        for shell in ("bash", "zsh"):
            self.assertIn(hooks.BEGIN, hooks.SCRIPTS[shell])
            self.assertIn("errsplain --hook", hooks.SCRIPTS[shell])
            self.assertIn("_ERRSPLAIN_LAST", hooks.SCRIPTS[shell])
        # PowerShell 不改 prompt，只保留 cuowu 一个函数
        script = hooks.SCRIPTS["powershell"]
        self.assertIn(hooks.BEGIN, script)
        self.assertIn("errsplain cuowu", script)
        self.assertNotIn("function global:prompt", script)

    def test_cuowu_available_in_all_shells(self):
        """失败命令的报错必须能被 cuowu 打开为交互导航。"""
        for shell in ("bash", "zsh"):
            script = hooks.SCRIPTS[shell]
            with self.subTest(shell=shell):
                self.assertIn("cuowu", script)
                self.assertIn("上一条命令没有可用的报错", script)
                self.assertIn("--interactive", script)
                self.assertIn("--file", script)
        script = hooks.SCRIPTS["powershell"]
        self.assertIn("cuowu", script)
        self.assertIn("errsplain cuowu", script)

    def test_cuowu_does_not_override_existing_command(self):
        self.assertIn("command -v cuowu", hooks.SCRIPTS["bash"])
        self.assertIn("command -v cuowu", hooks.SCRIPTS["zsh"])
        self.assertIn("Get-Command cuowu", hooks.SCRIPTS["powershell"])


class TestPowerShellProfilePath(unittest.TestCase):
    """Documents 被 OneDrive 重定向时，必须问 PowerShell 要 $PROFILE。"""

    def setUp(self):
        hooks._powershell_profile_candidates.cache_clear()
        self.addCleanup(hooks._powershell_profile_candidates.cache_clear)

    def test_uses_profile_reported_by_shell(self):
        redirected = r"C:\Users\me\OneDrive\Documents\PowerShell\Microsoft.PowerShell_profile.ps1"
        with patch.object(hooks.subprocess, "run") as run:
            run.return_value = SimpleNamespace(returncode=0, stdout=redirected + "\n")
            self.assertEqual(hooks.profile_path("powershell"), Path(redirected))

    def test_falls_back_to_documents_when_shell_missing(self):
        with patch.object(hooks.subprocess, "run", side_effect=OSError("没有 pwsh")):
            path = hooks.profile_path("powershell")
        self.assertEqual(path.name, "Microsoft.PowerShell_profile.ps1")
        self.assertIn("Documents", str(path))

    def test_ignores_garbage_output(self):
        with patch.object(hooks.subprocess, "run") as run:
            run.return_value = SimpleNamespace(returncode=0, stdout="不是路径\n")
            path = hooks.profile_path("powershell")
        self.assertEqual(path.name, "Microsoft.PowerShell_profile.ps1")

    def test_prefers_existing_file(self):
        with tempfile.TemporaryDirectory() as td:
            existing = Path(td) / "Microsoft.PowerShell_profile.ps1"
            existing.write_text("# 配置\n", encoding="utf-8")
            with patch.object(hooks.subprocess, "run") as run:
                run.return_value = SimpleNamespace(returncode=0, stdout=str(existing))
                hooks._powershell_profile_candidates.cache_clear()
                self.assertEqual(hooks.profile_path("powershell"), existing)


class TestHookCli(unittest.TestCase):
    def test_hook_subcommand_status(self):
        buf = io.StringIO()
        with redirect_stdout(buf):
            rc = main(["hook", "status", "bash"])
        self.assertEqual(rc, 0)
        self.assertIn("[bash]", buf.getvalue())

    def test_hook_subcommand_show(self):
        buf = io.StringIO()
        with redirect_stdout(buf):
            rc = main(["hook", "show", "bash"])
        self.assertEqual(rc, 0)
        self.assertIn("PROMPT_COMMAND", buf.getvalue())

    def test_hook_mode_compact_and_silent(self):
        buf = io.StringIO()
        with redirect_stdout(buf):
            rc = main(["--hook", "fatal: refusing to merge unrelated histories"])
        self.assertEqual(rc, 0)
        self.assertIn("errsplain →", buf.getvalue())
        self.assertIn("试试：", buf.getvalue())

        # 没匹配到必须完全静默
        buf2 = io.StringIO()
        with redirect_stdout(buf2):
            rc2 = main(["--hook", "asdfqwer random nonsense xyz xyz"])
        self.assertEqual(rc2, 0)
        self.assertEqual(buf2.getvalue(), "", "未命中时不应有任何输出")

    def test_unknown_hook_command(self):
        buf = io.StringIO()
        with redirect_stdout(buf):
            rc = main(["hook", "bogus"])
        self.assertEqual(rc, 2)
        self.assertIn("未知 hook 命令", buf.getvalue())

    def test_show_unsupported_shell(self):
        err = io.StringIO()
        with redirect_stderr(err):
            rc = main(["hook", "show", "fish"])
        self.assertEqual(rc, 2)

    def test_install_unsupported_shell(self):
        err = io.StringIO()
        with redirect_stderr(err):
            rc = main(["hook", "install", "fish"])
        self.assertEqual(rc, 2)

    def test_block_span_rejects_reversed_or_overlapping_markers(self):
        from errsplain.hooks import BEGIN, END, _block_span

        self.assertIsNone(_block_span(END + "\n" + BEGIN))
        self.assertEqual(_block_span(BEGIN + END), (0, len(BEGIN) + len(END)))
        self.assertEqual(_block_span("前\n" + BEGIN + "\n后\n" + END + "\n尾")[0], 2)


if __name__ == "__main__":
    unittest.main()
