"""框选截图：全屏盖一层半透明遮罩，拖一个框，把框里的画面交出去。

做法：先把整个虚拟桌面抓成 QPixmap 铺在遮罩上，再压一层暗色蒙版；
用户拖框时，框内重新画原图（不压暗），框外用暗色，视觉上就是「亮出来一块」。
松手后按框的位置从原图裁剪，交给 OCR。
"""

from __future__ import annotations

from PySide6.QtCore import QPoint, QRect, Qt, Signal
from PySide6.QtGui import (
    QColor,
    QGuiApplication,
    QPainter,
    QPen,
    QPixmap,
)
from PySide6.QtWidgets import QWidget

from . import theme


class CaptureOverlay(QWidget):
    """一次性的框选遮罩。selected 发 QPixmap，cancelled 表示放弃。"""

    selected = Signal(QPixmap)
    cancelled = Signal()

    def __init__(self) -> None:
        super().__init__(
            None,
            Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.Tool | Qt.BypassWindowManagerHint,
        )
        self.setAttribute(Qt.WA_DeleteOnClose, True)
        self.setCursor(Qt.CrossCursor)

        self._virtual = QRect()
        for screen in QGuiApplication.screens():
            self._virtual = self._virtual.united(screen.geometry())

        # 每个屏幕单独抓，带各自的设备像素比，避免多屏不同缩放时错位
        self._shots: list[tuple[QRect, QPixmap]] = []
        for screen in QGuiApplication.screens():
            pixmap = screen.grabWindow(0)
            self._shots.append((screen.geometry(), pixmap))

        self._origin: QPoint | None = None
        self._current: QPoint | None = None
        # 防止 selected / cancelled / closeEvent 重复发出结束信号（_ALIVE 要清一次）
        self._finished = False

        self.setGeometry(self._virtual)

    def _finish(self) -> bool:
        if self._finished:
            return False
        self._finished = True
        return True

    # ------------------------------------------------------------------
    def paintEvent(self, event) -> None:  # noqa: N802
        painter = QPainter(self)
        painter.setRenderHint(QPainter.SmoothPixmapTransform)

        # 1) 铺底：每块屏幕的原图
        for geometry, pixmap in self._shots:
            target = QRect(
                geometry.topLeft() - self._virtual.topLeft(), geometry.size()
            )
            painter.drawPixmap(target, pixmap)

        # 2) 压暗
        painter.fillRect(self.rect(), QColor(10, 10, 12, 140))

        rect = self._selection()
        if rect is None or rect.width() < 2:
            painter.setPen(QColor(255, 255, 255, 120))
            painter.drawText(
                self.rect().adjusted(0, 40, 0, 0),
                Qt.AlignHCenter | Qt.AlignTop,
                "拖动鼠标框选要识别的区域    ·    Esc 取消",
            )
            return

        # 3) 框内还原成亮的原图
        for geometry, pixmap in self._shots:
            target = QRect(
                geometry.topLeft() - self._virtual.topLeft(), geometry.size()
            )
            overlap = rect.intersected(target)
            if overlap.isEmpty():
                continue
            ratio = pixmap.devicePixelRatio() or 1.0
            source = QRect(
                int((overlap.left() - target.left()) * ratio),
                int((overlap.top() - target.top()) * ratio),
                int(overlap.width() * ratio),
                int(overlap.height() * ratio),
            )
            painter.drawPixmap(overlap, pixmap, source)

        # 4) 边框 + 尺寸提示
        pen = QPen(QColor(theme.ACCENT))
        pen.setWidth(1)
        painter.setPen(pen)
        painter.drawRect(rect)

        size_text = f"{rect.width()} × {rect.height()}"
        painter.setPen(QColor(220, 220, 226))
        painter.drawText(rect.adjusted(0, -18, 0, 0), Qt.AlignLeft | Qt.AlignBottom, size_text)

    # ------------------------------------------------------------------
    def _selection(self) -> QRect | None:
        if self._origin is None or self._current is None:
            return None
        return QRect(self._origin, self._current).normalized()

    def mousePressEvent(self, event) -> None:  # noqa: N802
        if event.button() == Qt.LeftButton:
            self._origin = event.position().toPoint()
            self._current = self._origin
            self.update()

    def mouseMoveEvent(self, event) -> None:  # noqa: N802
        if self._origin is not None:
            self._current = event.position().toPoint()
            self.update()

    def mouseReleaseEvent(self, event) -> None:  # noqa: N802
        rect = self._selection()
        if rect is None or rect.width() < 4 or rect.height() < 4:
            self._origin = None
            self._current = None
            self.update()
            return
        if not self._finish():
            return
        self.hide()
        self.selected.emit(self._crop(rect))
        self.close()

    def keyPressEvent(self, event) -> None:  # noqa: N802
        if event.key() == Qt.Key_Escape and self._finish():
            self.hide()
            self.cancelled.emit()
            self.close()

    def closeEvent(self, event) -> None:  # noqa: N802
        # 通过 Alt+F4 / 任务栏关闭 / 程序化 close 退出时也必须发 cancelled，
        # 否则 _ALIVE 里留下已销毁的遮罩，之后永远无法再次框选截图。
        if self._finish():
            self.cancelled.emit()
        super().closeEvent(event)

    # ------------------------------------------------------------------
    def _crop(self, rect: QRect) -> QPixmap:
        """按框的位置裁剪；跨屏时取框中心所在的那块屏幕。"""
        center = rect.center() + self._virtual.topLeft()
        chosen: tuple[QRect, QPixmap] | None = None
        for geometry, pixmap in self._shots:
            if geometry.contains(center):
                chosen = (geometry, pixmap)
                break
        if chosen is None:
            chosen = self._shots[0]

        geometry, pixmap = chosen
        target = QRect(geometry.topLeft() - self._virtual.topLeft(), geometry.size())
        ratio = pixmap.devicePixelRatio() or 1.0
        local = rect.translated(-target.topLeft())
        source = QRect(
            int(local.left() * ratio),
            int(local.top() * ratio),
            int(local.width() * ratio),
            int(local.height() * ratio),
        )
        cropped = pixmap.copy(source)
        cropped.setDevicePixelRatio(1.0)
        return cropped


_ALIVE: list[CaptureOverlay] = []


def grab_region(callback) -> None:
    """启动一次框选；callback(QPixmap) 在选中后回调，取消则回调 None。"""
    if _ALIVE:
        # 已有遮罩在框选：连按两次会叠第二层，第二张截图会把遮罩截进去，
        # 直接忽略这次重复触发。
        return
    overlay = CaptureOverlay()

    def _done(pixmap: QPixmap | None) -> None:
        if overlay in _ALIVE:
            _ALIVE.remove(overlay)
        callback(pixmap)

    # 先接好信号再显示：避免刚显示就被关闭时 _done 还没连上、_ALIVE 卡住。
    overlay.selected.connect(_done)
    overlay.cancelled.connect(lambda: _done(None))
    _ALIVE.append(overlay)
    overlay.show()
    overlay.raise_()
    overlay.activateWindow()
    overlay.setFocus()
