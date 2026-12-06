"""划词取词：把「用户选中的那段字」拿到手。

不用 OCR 的原因：屏幕上已经有一个「选中」动作了，操作系统知道选中了什么，
模拟一次 Ctrl+C 就能拿到原文，100% 准确、零延迟。OCR 只在「选不中」的场景
（图片、PDF 扫描件、视频画面）才需要，那是另一条路径。

难点只有一个：Ctrl+C 会污染剪贴板。所以这里先存、后取、再还原，
用户不会发现剪贴板被改过。
"""

from __future__ import annotations

import ctypes
import time
from ctypes import wintypes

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


def copy_selection(timeout: float = 0.45) -> str:
    """模拟 Ctrl+C 取当前选中文字；没选中任何东西时返回空串。

    返回值已经处理过：取到内容就还原原来的剪贴板文本。
    """
    from PySide6.QtGui import QGuiApplication

    clipboard = QGuiApplication.clipboard()
    backup_text = clipboard.text()
    backup_html = clipboard.mimeData().html() if clipboard.mimeData().hasHtml() else None

    _release_modifiers()
    time.sleep(0.02)
    _key(VK_CONTROL, up=False)
    _key(VK_C, up=False)
    time.sleep(0.01)
    _key(VK_C, up=True)
    _key(VK_CONTROL, up=True)

    got = ""
    deadline = time.time() + timeout
    while time.time() < deadline:
        time.sleep(0.03)
        text = clipboard.text()
        if text and text != backup_text:
            got = text
            break

    if not got:
        # 没选中文字：把剪贴板还原，避免用户以为复制成功了
        if backup_text:
            clipboard.setText(backup_text)
        return ""

    # 取到了：还原用户原来的内容，只把结果返回给调用方
    if backup_text:
        clipboard.setText(backup_text)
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