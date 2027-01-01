"""桌面框选遮罩的生命周期测试（离屏 Qt，不依赖真实屏幕）。"""

import os
import pathlib
import sys
import unittest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

_desk = pathlib.Path(__file__).resolve().parents[1] / "desktop"
if str(_desk) not in sys.path:
    sys.path.insert(0, str(_desk))

try:
    from PySide6.QtCore import QEvent, Qt
    from PySide6.QtGui import QKeyEvent
    from PySide6.QtWidgets import QApplication

    from esd import capture
except Exception:  # PySide6 未安装或无显示环境
    QApplication = None
    capture = None


@unittest.skipUnless(capture is not None, "缺少桌面截图依赖（PySide6）")
class TestCaptureOverlayLifecycle(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def test_close_releases_alive_registry(self):
        """Alt+F4/close 等非选中路径也必须回调 None 并清理 _ALIVE。"""
        seen = []
        capture.grab_region(lambda pixmap: seen.append(pixmap))
        self.assertEqual(len(capture._ALIVE), 1)
        capture._ALIVE[0].close()
        self.app.processEvents()
        self.assertEqual(capture._ALIVE, [])
        self.assertEqual(seen, [None])

    def test_escape_emits_cancelled_once(self):
        seen = []
        capture.grab_region(lambda pixmap: seen.append(pixmap))
        overlay = capture._ALIVE[0]
        event = QKeyEvent(QEvent.Type.KeyPress, Qt.Key.Key_Escape, Qt.KeyboardModifier.NoModifier)
        overlay.keyPressEvent(event)
        self.app.processEvents()
        self.assertEqual(capture._ALIVE, [])
        self.assertEqual(seen, [None])

    def test_second_trigger_ignored_while_alive(self):
        seen = []
        capture.grab_region(lambda pixmap: seen.append(pixmap))
        capture.grab_region(lambda pixmap: seen.append("second"))
        self.assertEqual(len(capture._ALIVE), 1)
        capture._ALIVE[0].close()
        self.app.processEvents()
        self.assertEqual(seen, [None])


if __name__ == "__main__":
    unittest.main()
