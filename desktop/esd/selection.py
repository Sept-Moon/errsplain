"""划词取词：把「用户选中的那段字」拿到手。

不用 OCR 的原因：屏幕上已经有一个「选中」动作了，操作系统知道选中了什么，
模拟一次 Ctrl+C 就能拿到原文，100% 准确、零延迟。OCR 只在「选不中」的场景
（图片、PDF 扫描件、视频画面）才需要，那是另一条路径。

难点只有一个：Ctrl+C 会污染剪贴板。所以这里先存、后取、再还原，
用户不会发现剪贴板被改过。
"""

from __future__ import annotations

import ctypes
import math
import time

user32 = ctypes.WinDLL("user32", use_last_error=True)

VK_CONTROL = 0x11
VK_MENU = 0x12
VK_SHIFT = 0x10
VK_C = 0x43

KEYEVENTF_KEYUP = 0x0002


def _key(vk: int, up: bool) -> None:
    user32.keybd_event(vk, 0, KEYEVENTF_KEYUP if up else 0, 0)


def _release_modifiers() -> None:
    """热键按完时 Alt/Ctrl 可能还处于「按下」状态，不松开会导致 Ctrl+C 失效。"""
    for vk in (VK_MENU, VK_CONTROL, VK_SHIFT):
        _key(vk, up=True)


def _snapshot_clipboard(clipboard):
    """完整克隆当前剪贴板的 MIME 数据（文本/HTML/图片/文件列表都能还原）。"""
    from PySide6.QtCore import QMimeData

    mime = clipboard.mimeData()
    if mime is None:
        return None
    snapshot = QMimeData()
    for fmt in mime.formats():
        if fmt == "application/x-qt-image":
            # Qt 的内部图片格式用 data() 取出来是空字节，必须通过 setImageData
            # 单独写入，否则复制图片后还原会得到一张空图。
            continue
        data = mime.data(fmt)
        if data is not None and not data.isEmpty():
            snapshot.setData(fmt, data)
    try:
        image = clipboard.image()
        if image is not None and not image.isNull():
            snapshot.setImageData(image.copy())
    except Exception:
        pass
    return snapshot


def _restore_clipboard(clipboard, snapshot, backup_text: str) -> None:
    """还原 Ctrl+C 之前的剪贴板；备份为空时清空，而不是留下选中的文字。"""
    try:
        if snapshot is not None and snapshot.formats():
            clipboard.setMimeData(snapshot)
            return
    except Exception:
        pass
    if backup_text:
        clipboard.setText(backup_text)
    else:
        clipboard.clear()


def _normalize_timeout(timeout: float) -> float:
    """把等待超时规范化为非负有限秒数；非法值回退默认 0.45 秒。"""
    try:
        value = float(timeout)
    except (TypeError, ValueError):
        return 0.45
    if not math.isfinite(value) or value < 0:
        return 0.0
    return value


def copy_selection(timeout: float = 0.45) -> str:
    """模拟 Ctrl+C 取当前选中文字；没选中任何东西时返回空串。

    无论是否取到内容，最后都完整还原原来的剪贴板（含文本/图片/文件）。
    """
    from PySide6.QtGui import QGuiApplication

    timeout = _normalize_timeout(timeout)
    clipboard = QGuiApplication.clipboard()
    backup = _snapshot_clipboard(clipboard)
    backup_text = clipboard.text()
    got = ""
    try:
        _release_modifiers()
        time.sleep(0.02)
        # 先清空剪贴板：选中内容和原文相同时，文本比对识别不出新复制，
        # 清空后只要取到非空就说明是这次选中的内容。
        clipboard.clear()
        _key(VK_CONTROL, up=False)
        _key(VK_C, up=False)
        time.sleep(0.01)
        _key(VK_C, up=True)
        _key(VK_CONTROL, up=True)

        deadline = time.perf_counter() + timeout
        while time.perf_counter() < deadline:
            time.sleep(0.03)
            text = clipboard.text()
            if text:
                got = text
                break
    finally:
        # 没选中文字时也要还原：之前只还原非空文本，原剪贴板为空时会把选中
        # 文字留在剪贴板里；只存文本还会丢掉用户复制的图片/文件/HTML。
        _restore_clipboard(clipboard, backup, backup_text)
    return got


def looks_like_error(text: str) -> bool:
    """快速判断一段文字是否像报错，用来决定要不要弹窗打扰。"""
    if len(text.strip()) < 6:
        return False
    return any(
        keyword in text
        for keyword in (
            "Error", "error", "ERROR", "Exception", "Traceback", "FAILED", "Failed",
            "failed", "fatal", "panic", "报错", "错误", "异常", "失败", "无法",
        )
    ) or any(code in text for code in ("EACCES", "ENOENT", "TS2", "EADDRINUSE"))
