"""报错文本文件读取：识别 BOM 与常见编码，避免中文日志乱码。

历史上 ``--file`` 只按 UTF-8 读：GBK（cp936）日志里的中文会变成替换字符，
PowerShell 5.1 重定向默认写出的 UTF-16LE 文件更是直接读不出匹配项。
这里按 BOM → UTF-8 严格解码 → 区域编码兜底的顺序识别，最后才允许 replace。
"""

from __future__ import annotations

import locale
from pathlib import Path


def _decode_fallback(raw: bytes) -> str:
    """UTF-8 失败后走区域编码；区域编码不认识再退到 GB18030。"""
    enc = locale.getpreferredencoding(False) or "gb18030"
    try:
        return raw.decode(enc, errors="replace")
    except LookupError:
        return raw.decode("gb18030", errors="replace")


def read_report_file(path: str | Path) -> str:
    """读取报错日志文件，尽量保留原文文字。"""
    p = Path(path)
    raw = p.read_bytes()
    if not raw:
        return ""

    # BOM 优先：带 BOM 的编码按 BOM 解，避免把 BOM 当 UTF-8 解码失败。
    if raw.startswith(b"\xef\xbb\xbf"):
        return raw[3:].decode("utf-8", errors="replace")
    if raw.startswith(b"\xff\xfe\x00\x00") or raw.startswith(b"\x00\x00\xfe\xff"):
        return raw.decode("utf-32", errors="replace")
    if raw.startswith(b"\xff\xfe"):
        return raw[2:].decode("utf-16-le", errors="replace")
    if raw.startswith(b"\xfe\xff"):
        return raw[2:].decode("utf-16-be", errors="replace")

    try:
        return raw.decode("utf-8")
    except UnicodeDecodeError:
        return _decode_fallback(raw)
