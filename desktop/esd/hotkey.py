"""全局热键：不用任何第三方库，直接调 Windows 的 RegisterHotKey。

实现要点：RegisterHotKey 传 hwnd=None 时，WM_HOTKEY 会投递到**调用它的那个线程**
的消息队列，所以必须在同一个线程里 RegisterHotKey + GetMessage 循环。
这里用 QThread 干这件事，取到热键后通过信号回到界面线程。
"""

from __future__ import annotations

import ctypes
from ctypes import wintypes

from PySide6.QtCore import QThread, Signal

user32 = ctypes.WinDLL("user32", use_last_error=True)

MOD_ALT = 0x0001
MOD_CONTROL = 0x0002
MOD_SHIFT = 0x0004
MOD_WIN = 0x0008
MOD_NOREPEAT = 0x4000

WM_HOTKEY = 0x0312
WM_QUIT = 0x0012

user32.RegisterHotKey.argtypes = [wintypes.HWND, ctypes.c_int, wintypes.UINT, wintypes.UINT]
user32.RegisterHotKey.restype = wintypes.BOOL
user32.UnregisterHotKey.argtypes = [wintypes.HWND, ctypes.c_int]
user32.UnregisterHotKey.restype = wintypes.BOOL

VK = {
    "A": 0x41, "B": 0x42, "C": 0x43, "D": 0x44, "E": 0x45, "F": 0x46, "G": 0x47,
    "H": 0x48, "I": 0x49, "J": 0x4A, "K": 0x4B, "L": 0x4C, "M": 0x4D, "N": 0x4E,
    "O": 0x4F, "P": 0x50, "Q": 0x51, "R": 0x52, "S": 0x53, "T": 0x54, "U": 0x55,
    "V": 0x56, "W": 0x57, "X": 0x58, "Y": 0x59, "Z": 0x5A,
    "0": 0x30, "1": 0x31, "2": 0x32, "3": 0x33, "4": 0x34,
    "5": 0x35, "6": 0x36, "7": 0x37, "8": 0x38, "9": 0x39,
    "F1": 0x70, "F2": 0x71, "F3": 0x72, "F4": 0x73, "F5": 0x74, "F6": 0x75,
    "F7": 0x76, "F8": 0x77, "F9": 0x78, "F10": 0x79, "F11": 0x7A, "F12": 0x7B,
}

MOD_NAME = {"CTRL": MOD_CONTROL, "ALT": MOD_ALT, "SHIFT": MOD_SHIFT, "WIN": MOD_WIN}


def parse(spec: str) -> tuple[int, int]:
    """'Ctrl+Alt+E' -> (修饰键掩码, 虚拟键码)。"""
    if not spec or not spec.strip():
        raise ValueError(f"热键写法不对：{spec}")
    原始片段 = spec.split("+")
    if any(not part.strip() for part in 原始片段):
        # 末尾多写一个 +、连续两个 +（如 Ctrl++E）都属于写错，静默忽略会让人以为生效
        raise ValueError(f"热键写法不对：{spec}")
    parts = [p.strip().upper() for p in 原始片段]
    key = parts[-1]
    if key not in VK:
        raise ValueError(f"不认识的按键：{key}")
    mods = 0
    seen: set[str] = set()
    for part in parts[:-1]:
        if part not in MOD_NAME:
            raise ValueError(f"不认识的修饰键：{part}")
        if part in seen:
            raise ValueError(f"重复的修饰键：{part}")
        seen.add(part)
        mods |= MOD_NAME[part]
    return mods | MOD_NOREPEAT, VK[key]


class HotkeyThread(QThread):
    """注册一组全局热键，按下时发信号。"""

    triggered = Signal(str)
    failed = Signal(str)

    def __init__(self, bindings: dict[str, str], parent=None) -> None:
        super().__init__(parent)
        self._bindings = dict(bindings)
        self._registered: list[int] = []
        self._thread_id: int | None = None
        self._names: dict[int, str] = {}

    def run(self) -> None:
        kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
        self._thread_id = kernel32.GetCurrentThreadId()

        try:
            for hotkey_id, (name, spec) in enumerate(self._bindings.items(), start=1):
                try:
                    mods, vk = parse(spec)
                except ValueError as exc:
                    self.failed.emit(str(exc))
                    continue
                if user32.RegisterHotKey(None, hotkey_id, mods, vk):
                    self._registered.append(hotkey_id)
                    self._names[hotkey_id] = name
                else:
                    err = ctypes.get_last_error()
                    self.failed.emit(f"{spec} 被其他程序占用了（错误码 {err}）")

            if not self._registered:
                return

            msg = wintypes.MSG()
            while True:
                got = user32.GetMessageW(ctypes.byref(msg), None, 0, 0)
                if got == 0 or got == -1:
                    break
                if msg.message == WM_HOTKEY:
                    name = self._names.get(int(msg.wParam))
                    if name:
                        self.triggered.emit(name)
        finally:
            # 无论是正常退出还是循环里抛出异常，都不能把已经注册的全局热键
            # 留在系统里（否则其他程序会一直提示热键被占用）。
            self._cleanup()

    def _cleanup(self) -> None:
        for hotkey_id in self._registered:
            user32.UnregisterHotKey(None, hotkey_id)
        self._registered.clear()
        self._names.clear()

    def stop(self) -> None:
        if not self.isRunning():
            self._cleanup()
            return
        if self._thread_id:
            user32.PostThreadMessageW(self._thread_id, WM_QUIT, 0, 0)
        self.wait(1500)