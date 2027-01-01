"""桌面划词取词的剪贴板备份/还原测试（离屏 Qt，不触发真实按键）。"""

import os
import pathlib
import sys
import unittest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

_desk = pathlib.Path(__file__).resolve().parents[1] / "desktop"
if str(_desk) not in sys.path:
    sys.path.insert(0, str(_desk))

try:
    if sys.platform != "win32":
        raise ImportError("selection 仅 Windows")
    from PySide6.QtCore import QMimeData
    from PySide6.QtGui import QColor, QImage, QGuiApplication

    from esd import selection
except Exception:
    QMimeData = None
    QGuiApplication = None
    QImage = None
    QColor = None
    selection = None


@unittest.skipUnless(selection is not None, "缺少桌面 selection 依赖（Windows + PySide6）")
class TestClipboardSnapshot(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QGuiApplication.instance() or QGuiApplication([])

    def setUp(self):
        self.clipboard = QGuiApplication.clipboard()
        self.clipboard.clear()
        self.app.processEvents()

    def tearDown(self):
        self.clipboard.clear()
        self.app.processEvents()

    def test_restores_plain_text(self):
        self.clipboard.setText("原始文本")
        snapshot = selection._snapshot_clipboard(self.clipboard)
        backup_text = self.clipboard.text()
        self.clipboard.clear()
        self.clipboard.setText("新复制的内容")
        selection._restore_clipboard(self.clipboard, snapshot, backup_text)
        self.assertEqual(self.clipboard.text(), "原始文本")

    def test_empty_backup_clears_selection_text(self):
        self.clipboard.clear()
        snapshot = selection._snapshot_clipboard(self.clipboard)
        self.clipboard.setText("选中的文字")
        selection._restore_clipboard(self.clipboard, snapshot, "")
        self.assertEqual(self.clipboard.text(), "")

    def test_restores_html(self):
        mime = QMimeData()
        mime.setText("粗体原文")
        mime.setHtml("<b>粗体原文</b>")
        self.clipboard.setMimeData(mime)
        self.app.processEvents()
        snapshot = selection._snapshot_clipboard(self.clipboard)
        backup_text = self.clipboard.text()
        self.clipboard.setText("覆盖文本")
        selection._restore_clipboard(self.clipboard, snapshot, backup_text)
        self.app.processEvents()
        self.assertEqual(self.clipboard.text(), "粗体原文")
        self.assertIn("粗体原文", self.clipboard.mimeData().html())

    def test_restores_image(self):
        image = QImage(4, 4, QImage.Format.Format_RGB32)
        image.fill(QColor("red"))
        self.clipboard.setImage(image)
        snapshot = selection._snapshot_clipboard(self.clipboard)
        backup_text = self.clipboard.text()
        self.clipboard.clear()
        selection._restore_clipboard(self.clipboard, snapshot, backup_text)
        restored = self.clipboard.image()
        self.assertFalse(restored.isNull())
        self.assertEqual(restored.size().width(), 4)
        self.assertEqual(restored.size().height(), 4)

    def test_normalize_timeout(self):
        self.assertEqual(selection._normalize_timeout(0.8), 0.8)
        self.assertEqual(selection._normalize_timeout(0), 0.0)
        self.assertEqual(selection._normalize_timeout(-3), 0.0)
        self.assertEqual(selection._normalize_timeout(float("nan")), 0.0)
        self.assertEqual(selection._normalize_timeout(float("inf")), 0.0)
        self.assertEqual(selection._normalize_timeout("bad"), 0.45)


if __name__ == "__main__":
    unittest.main()
