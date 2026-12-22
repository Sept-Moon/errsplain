"""用 PyInstaller 把桌面版打包成单文件 exe。

用法（仓库根目录，需要先装 desktop 依赖和 pyinstaller）：

    python desktop/build_exe.py

产物：dist/errsplain-desktop.exe
"""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent


def main() -> int:
    add = os.pathsep
    cmd = [
        sys.executable,
        "-m",
        "PyInstaller",
        "--noconfirm",
        "--clean",
        "--onefile",
        "--windowed",
        "--name",
        "errsplain-desktop",
        "--paths",
        str(HERE),
        "--add-data",
        f"{ROOT / 'docs' / 'logo.png'}{add}docs",
        "--add-data",
        f"{ROOT / 'errsplain' / 'data' / 'entries.json'}{add}errsplain/data",
        str(HERE / "errsplain_desktop.py"),
    ]
    return subprocess.call(cmd, cwd=str(ROOT))


if __name__ == "__main__":
    raise SystemExit(main())