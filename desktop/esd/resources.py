"""资源路径解析：源码运行时从仓库根目录找，PyInstaller 冻结后从解包目录找。"""

from __future__ import annotations

import sys
from pathlib import Path


def resource_path(*parts: str) -> Path:
    """返回随仓库/打包分发的资源路径，如 docs/logo.png、errsplain/data/entries.json。"""
    meipass = getattr(sys, "_MEIPASS", None)
    if getattr(sys, "frozen", False) and meipass:
        return Path(meipass, *parts)
    return Path(__file__).resolve().parents[2].joinpath(*parts)