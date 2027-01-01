"""diagnose 命令测试：参数读取、空输入、无检查对象、渲染与退出码。"""

import io
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest.mock import patch

from errsplain import diagcmd
from errsplain.diagnose import Finding


class TestInputReading(unittest.TestCase):
    def test_no_input_returns_one(self):
        err = io.StringIO()
        with patch("sys.stdin", io.StringIO("")), redirect_stderr(err):
            code = diagcmd.handle_diagnose_command([])
        self.assertEqual(code, 1)
        self.assertIn("请提供要诊断的报错文本", err.getvalue())

    def test_positional_args_are_joined(self):
        with patch("errsplain.diagcmd.diagnose", return_value=[]) as diag, patch(
            "errsplain.diagcmd.has_checkable", return_value=False
        ), redirect_stdout(io.StringIO()):
            diagcmd.handle_diagnose_command(["No", "module", "named", "flask"])
        diag.assert_called_once_with("No module named flask")

    def test_reads_from_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "build.log"
            p.write_text("ModuleNotFoundError: No module named 'flask'", encoding="utf-8")
            with patch("errsplain.diagcmd.diagnose", return_value=[]) as diag, patch(
                "errsplain.diagcmd.has_checkable", return_value=False
            ), redirect_stdout(io.StringIO()):
                diagcmd.handle_diagnose_command(["--file", str(p)])
            self.assertIn("flask", diag.call_args[0][0])

    def test_missing_file_returns_two(self):
        err = io.StringIO()
        with redirect_stderr(err):
            code = diagcmd.handle_diagnose_command(["--file", "Z:/definitely/not/here.log"])
        self.assertEqual(code, 2)
        self.assertIn("读取文件失败", err.getvalue())

    def test_file_dash_reads_stdin(self):
        with patch("sys.stdin", io.StringIO("ModuleNotFoundError: flask")), patch(
            "errsplain.diagcmd.diagnose", return_value=[]
        ) as diag, patch("errsplain.diagcmd.has_checkable", return_value=False), redirect_stdout(
            io.StringIO()
        ):
            code = diagcmd.handle_diagnose_command(["--file", "-"])
        self.assertEqual(code, 1)
        self.assertEqual(diag.call_args[0][0], "ModuleNotFoundError: flask")

    def test_nul_path_returns_two_without_traceback(self):
        err = io.StringIO()
        with redirect_stderr(err):
            code = diagcmd.handle_diagnose_command(["--file", "bad\0name.log"])
        self.assertEqual(code, 2)
        self.assertIn("读取文件失败", err.getvalue())
        self.assertNotIn("Traceback", err.getvalue())

    def test_stdin_flag_reads_pipe(self):
        with patch("sys.stdin", io.StringIO("SyntaxError: boom")), patch(
            "errsplain.diagcmd.diagnose", return_value=[]
        ) as diag, patch("errsplain.diagcmd.has_checkable", return_value=False), redirect_stdout(
            io.StringIO()
        ):
            diagcmd.handle_diagnose_command(["--stdin"])
        self.assertEqual(diag.call_args[0][0], "SyntaxError: boom")


class TestDiagnoseOutput(unittest.TestCase):
    def test_no_findings_returns_one(self):
        out = io.StringIO()
        with patch("errsplain.diagcmd.diagnose", return_value=[]), patch(
            "errsplain.diagcmd.has_checkable", return_value=False
        ), redirect_stdout(out):
            code = diagcmd.handle_diagnose_command(["SyntaxError: invalid syntax"])
        self.assertEqual(code, 1)
        self.assertIn("没有可实地检查", out.getvalue())

    def test_no_findings_suggests_translate_when_not_checkable(self):
        """确实没有可检查对象时，提示改走翻译。"""
        out = io.StringIO()
        with patch("errsplain.diagcmd.diagnose", return_value=[]), patch(
            "errsplain.diagcmd.has_checkable", return_value=False
        ), redirect_stdout(out):
            diagcmd.handle_diagnose_command(["listen EADDRINUSE :::3000"])
        self.assertIn("可以试试直接翻译", out.getvalue())

    def test_findings_are_rendered(self):
        out = io.StringIO()
        假结论 = [Finding(title="端口 3000", value="空闲", hint="可以直接用", ok=True)]
        with patch("errsplain.diagcmd.diagnose", return_value=假结论), redirect_stdout(out):
            code = diagcmd.handle_diagnose_command(["listen EADDRINUSE :::3000"])
        self.assertEqual(code, 0)
        self.assertIn("端口 3000", out.getvalue())

    def test_no_color_flag_disables_palette(self):
        with patch(
            "errsplain.diagcmd.diagnose",
            return_value=[Finding(title="t", value="v", hint="", ok=True)],
        ), patch("errsplain.cli.Palette") as 调色板, patch(
            "errsplain.diagcmd.render", return_value=""
        ), redirect_stdout(io.StringIO()):
            diagcmd.handle_diagnose_command(["--no-color", "some error"])
        调色板.assert_called_once_with(False)

    def test_json_output_machine_readable(self):
        import json

        out = io.StringIO()
        假结论 = [
            Finding(title="端口 3000", value="被占用", hint="换端口", ok=False),
            Finding(title="模块 flask", value="能找到", ok=True),
        ]
        with patch("errsplain.diagcmd.diagnose", return_value=假结论), redirect_stdout(out):
            code = diagcmd.handle_diagnose_command(["--json", "listen EADDRINUSE :::3000"])
        self.assertEqual(code, 0)
        data = json.loads(out.getvalue())
        self.assertEqual(len(data["findings"]), 2)
        self.assertEqual(data["findings"][0]["title"], "端口 3000")
        self.assertIs(data["findings"][0]["ok"], False)

    def test_json_empty_findings_returns_one(self):
        import json

        out = io.StringIO()
        with patch("errsplain.diagcmd.diagnose", return_value=[]), redirect_stdout(out):
            code = diagcmd.handle_diagnose_command(["--json", "SyntaxError: x"])
        self.assertEqual(code, 1)
        self.assertEqual(json.loads(out.getvalue()), {"findings": []})

    def test_stdin_and_file_dash_conflict_rejected(self):
        err = io.StringIO()
        with redirect_stderr(err), patch("errsplain.diagcmd.diagnose") as diagnose_mock:
            code = diagcmd.handle_diagnose_command(["--stdin", "--file", "-"])
        self.assertEqual(code, 2)
        self.assertIn("只保留其中一个", err.getvalue())
        diagnose_mock.assert_not_called()


if __name__ == "__main__":
    unittest.main()
