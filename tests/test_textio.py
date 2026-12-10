"""日志文件读取：BOM 与编码识别测试。"""

import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from errsplain import textio
from errsplain.textio import read_report_file


class TestReadReportFile(unittest.TestCase):
    def _write(self, td: str, name: str, raw: bytes) -> Path:
        p = Path(td) / name
        p.write_bytes(raw)
        return p

    def test_empty_file(self):
        with tempfile.TemporaryDirectory() as td:
            p = self._write(td, "empty.log", b"")
            self.assertEqual(read_report_file(p), "")

    def test_plain_utf8(self):
        with tempfile.TemporaryDirectory() as td:
            p = self._write(td, "u.log", "报错：端口被占用".encode("utf-8"))
            self.assertIn("端口被占用", read_report_file(p))

    def test_utf8_bom(self):
        with tempfile.TemporaryDirectory() as td:
            body = "ModuleNotFoundError: No module named 'flask'".encode("utf-8")
            p = self._write(td, "bom.log", b"\xef\xbb\xbf" + body)
            text = read_report_file(p)
            self.assertIn("ModuleNotFoundError", text)
            self.assertNotIn("﻿", text)

    def test_utf16_le(self):
        with tempfile.TemporaryDirectory() as td:
            body = "端口 8080 被占用".encode("utf-16-le")
            p = self._write(td, "u16le.log", b"\xff\xfe" + body)
            self.assertIn("8080", read_report_file(p))

    def test_utf16_be(self):
        with tempfile.TemporaryDirectory() as td:
            body = "Permission denied".encode("utf-16-be")
            p = self._write(td, "u16be.log", b"\xfe\xff" + body)
            self.assertIn("Permission denied", read_report_file(p))

    def test_utf32(self):
        with tempfile.TemporaryDirectory() as td:
            body = "EADDRINUSE".encode("utf-32-le")
            p = self._write(td, "u32.log", b"\xff\xfe\x00\x00" + body)
            self.assertIn("EADDRINUSE", read_report_file(p))

    def test_gbk_fallback_via_gb18030(self):
        """区域编码失效时，退到 GB18030 仍能还原 GBK 中文。"""
        raw = "找不到模块".encode("gbk")
        with patch.object(textio.locale, "getpreferredencoding", return_value="invalid-enc"):
            text = textio._decode_fallback(raw)
        self.assertIn("找不到模块", text)

    def test_unknown_bytes_do_not_crash(self):
        with tempfile.TemporaryDirectory() as td:
            p = self._write(td, "weird.log", b"\xff\xfe\x00\x01\x02garbage")
            self.assertIsInstance(read_report_file(p), str)


if __name__ == "__main__":
    unittest.main()
