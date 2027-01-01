"""报错文本文件读取：识别 BOM 与常见编码，避免中文日志乱码。

历史上 ``--file`` 只按 UTF-8 读：GBK（cp936）日志里的中文会变成替换字符，
PowerShell 5.1 重定向默认写出的 UTF-16LE 文件更是直接读不出匹配项。
这里按 BOM → UTF-8 严格解码 → 区域编码兜底的顺序识别，最后才允许 replace。
"""

from __future__ import annotations

import locale
import os
from pathlib import Path

# 构建日志动辄几十 MB；报错几乎都在末尾，只读尾部这一段既够用又不会把内存吃满。
_MAX_REPORT_BYTES = 4 * 1024 * 1024


def _read_bytes_capped(path: Path) -> bytes:
    """读日志文件；超过上限时只保留尾部，并避开 UTF-8 多字节字符的中间。"""
    with path.open("rb") as fh:
        fh.seek(0, os.SEEK_END)
        size = fh.tell()
        if size > _MAX_REPORT_BYTES:
            fh.seek(size - _MAX_REPORT_BYTES)
            raw = fh.read()
            # 从文件中间截断时，开头可能落在某个 UTF-8 字符的续字节上；
            # 丢掉这几个续字节，避免整段被误判成非 UTF-8 而走错编码。
            while raw and raw[0] & 0xC0 == 0x80:
                raw = raw[1:]
            return raw
        fh.seek(0)
        return fh.read()


def _decode_fallback(raw: bytes) -> str:
    """UTF-8 失败后按区域编码、GB18030 严格探测，都失败才 replace。

    注意不能在区域编码就是 UTF-8 时直接 ``errors="replace"``：Linux 等 UTF-8
    locale 下读 GBK 日志会把每个汉字都替换成乱码，而 GB18030 严格解码本可
    无损还原。区域编码是 UTF-8/ASCII 时跳过它，直接尝试 GB18030。
    """
    enc = (locale.getpreferredencoding(False) or "gb18030").strip()
    规范名 = enc.lower().replace("_", "-")
    candidates: list[str] = []
    if 规范名 not in ("utf-8", "utf8", "ascii"):
        candidates.append(enc)
    candidates.append("gb18030")
    for name in candidates:
        try:
            return raw.decode(name)
        except (LookupError, UnicodeDecodeError):
            continue
    try:
        return raw.decode(enc, errors="replace")
    except LookupError:
        return raw.decode("gb18030", errors="replace")


def _decode_bomless_utf16(raw: bytes) -> str | None:
    """识别没有 BOM 的 UTF-16 文本。

    Windows 的某些重定向/日志采集器只写 UTF-16 字节而省掉 BOM。英文报错在
    UTF-16 里每两个字节就夹一个 NUL，按 UTF-8/GB18030 读会变成乱码；这里用
    NUL 的奇偶分布判断字节序，并拒绝控制字符过多的误判。中文 UTF-16 没有
    足够 NUL 时仍按原流程走 GB18030，无损且不冒险。
    """
    if len(raw) < 4 or len(raw) % 2:
        return None
    zeros = raw.count(0)
    if zeros < max(2, len(raw) // 8):
        return None
    even_zeros = sum(1 for i in range(0, len(raw), 2) if raw[i] == 0)
    odd_zeros = sum(1 for i in range(1, len(raw), 2) if raw[i] == 0)
    order = ("utf-16-le", "utf-16-be") if odd_zeros >= even_zeros else ("utf-16-be", "utf-16-le")
    for encoding in order:
        try:
            text = raw.decode(encoding)
        except UnicodeDecodeError:
            continue
        乱码控制符 = any(
            ord(ch) < 0x20 and ch not in "\t\r\n\f" for ch in text
        )
        if text and not 乱码控制符:
            return text
    return None


def read_report_file(path: str | Path) -> str:
    """读取报错日志文件，尽量保留原文文字。"""
    p = Path(path)
    raw = _read_bytes_capped(p)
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

    bomless = _decode_bomless_utf16(raw)
    if bomless is not None:
        return bomless

    try:
        return raw.decode("utf-8")
    except UnicodeDecodeError:
        return _decode_fallback(raw)
