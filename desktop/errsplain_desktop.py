"""PyInstaller 打包入口：等价于在 desktop/ 目录里执行 `python -m esd`。"""

from esd.app import main

if __name__ == "__main__":
    raise SystemExit(main())