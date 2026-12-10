"""历史记录落盘：原子写 + 损坏文件回退（不建可见窗口）。"""

import importlib.util
import json
import pathlib
import sys
import tempfile
import unittest

_desk = pathlib.Path(__file__).resolve().parents[1] / "desktop"
if str(_desk) not in sys.path:
    sys.path.insert(0, str(_desk))

try:
    from esd import app as 桌面app
except Exception:
    桌面app = None

# app.py 顶层依赖 PySide6；CI 默认不装桌面依赖，缺环境时整组跳过。
if importlib.util.find_spec("PySide6") is None:
    桌面app = None


@unittest.skipUnless(桌面app is not None, "桌面依赖不可用")
class TestHistoryAtomicWrite(unittest.TestCase):
    def test_write_then_read_back(self):
        with tempfile.TemporaryDirectory() as 目录:
            路径 = pathlib.Path(目录) / "desktop_history.json"
            记录 = [{"query": "报错一", "time": "10:00"}, {"query": "报错二"}]
            桌面app._atomic_write_text(路径, json.dumps(记录, ensure_ascii=False))

            回读 = json.loads(路径.read_text(encoding="utf-8"))
            self.assertEqual(回读, 记录)
            # 临时文件必须清干净，不留在用户目录里
            self.assertEqual(list(pathlib.Path(目录).iterdir()), [路径])

    def test_failure_keeps_original(self):
        with tempfile.TemporaryDirectory() as 目录:
            路径 = pathlib.Path(目录) / "desktop_history.json"
            路径.write_text('["旧记录"]', encoding="utf-8")

            原替换 = 桌面app.os.replace
            def 坏替换(*_):
                raise OSError("模拟替换失败")

            桌面app.os.replace = 坏替换
            try:
                with self.assertRaises(OSError):
                    桌面app._atomic_write_text(路径, '["新记录"]')
            finally:
                桌面app.os.replace = 原替换

            self.assertEqual(路径.read_text(encoding="utf-8"), '["旧记录"]')
            self.assertEqual(list(pathlib.Path(目录).iterdir()), [路径])


@unittest.skipUnless(桌面app is not None, "桌面依赖不可用")
class TestHistoryLoadFallback(unittest.TestCase):
    def test_corrupted_file_falls_back_to_empty(self):
        from types import SimpleNamespace

        with tempfile.TemporaryDirectory() as 目录:
            路径 = pathlib.Path(目录) / "desktop_history.json"
            路径.write_text("{这不是合法JSON", encoding="utf-8")
            原文件 = 桌面app.HISTORY_FILE
            桌面app.HISTORY_FILE = 路径
            try:
                容器 = SimpleNamespace()
                桌面app.MainWindow._load_history(容器)
                self.assertEqual(容器.history, [])
            finally:
                桌面app.HISTORY_FILE = 原文件

    def test_valid_history_loaded_and_capped(self):
        from types import SimpleNamespace

        with tempfile.TemporaryDirectory() as 目录:
            路径 = pathlib.Path(目录) / "desktop_history.json"
            记录 = [{"query": f"报错 {i}", "time": "09:00"} for i in range(40)]
            路径.write_text(json.dumps(记录, ensure_ascii=False), encoding="utf-8")
            原文件 = 桌面app.HISTORY_FILE
            桌面app.HISTORY_FILE = 路径
            try:
                容器 = SimpleNamespace()
                桌面app.MainWindow._load_history(容器)
                self.assertEqual(len(容器.history), 30)
            finally:
                桌面app.HISTORY_FILE = 原文件


@unittest.skipUnless(桌面app is not None, "桌面依赖不可用")
class TestHistoryFilter(unittest.TestCase):
    def test_filter_matches_query_and_title(self):
        from esd.pages.history import _filter_items

        条目 = [
            {"query": "npm 找不到模块", "title": "模块未安装"},
            {"query": "segfault 段错误", "title": "内存访问违规"},
            {"query": "npm 安装失败", "title": "依赖下载失败"},
        ]
        自匹配 = _filter_items(条目, "npm")
        self.assertEqual([序号 for 序号, _ in 自匹配], [0, 2])
        标题匹配 = _filter_items(条目, "段错误")
        self.assertEqual([序号 for 序号, _ in 标题匹配], [1])

    def test_empty_keyword_keeps_all_indexes(self):
        from esd.pages.history import _filter_items

        条目 = [{"query": "a"}, {"query": "b"}]
        结果 = _filter_items(条目, "   ")
        self.assertEqual([序号 for 序号, _ in 结果], [0, 1])


if __name__ == "__main__":
    unittest.main()