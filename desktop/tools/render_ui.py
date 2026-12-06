"""把界面渲染成 PNG，用来自检和交付预览图。

不是截屏——直接让 Qt 把自己画出来（widget.grab()），所以不需要占用鼠标键盘，
也不受屏幕分辨率影响。
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

# 出图必须 1:1：屏幕是 125% 缩放，直接 grab() 会得到 1.25 倍的图，
# 再被看图软件按 DPI 缩放一次，字就糊成一片。
os.environ["QT_SCALE_FACTOR"] = "1"
os.environ["QT_SCALE_FACTOR_ROUNDING_POLICY"] = "Round"
os.environ["QT_ENABLE_HIGHDPI_SCALING"] = "0"
os.environ["ESD_HEADLESS"] = "1"

from PIL import Image
from PySide6.QtGui import QColor, QPixmap
from PySide6.QtWidgets import QApplication

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from esd import engine, ocr, theme  # noqa: E402
from esd.app import FloatingCard, MainWindow  # noqa: E402

OUT = ROOT / ".preview"
SAMPLE_TEXT = (
    'Traceback (most recent call last):\n'
    '  File "D:\\work\\main.py", line 12, in <module>\n'
    "    import requests\n"
    "ModuleNotFoundError: No module named 'requests'"
)


def sample_png() -> bytes:
    """现场画一张「终端报错截图」，用真图跑 OCR，不依赖外部素材。"""
    from PIL import ImageDraw, ImageFont

    font = ImageFont.truetype(r"C:\Windows\Fonts\consola.ttf", 20)
    lines = SAMPLE_TEXT.splitlines()
    img = Image.new("RGB", (780, 40 + 30 * len(lines)), (12, 12, 12))
    draw = ImageDraw.Draw(img)
    for i, line in enumerate(lines):
        draw.text((16, 16 + 30 * i), line, font=font, fill=(214, 214, 214))
    import io

    buffer = io.BytesIO()
    img.save(buffer, "PNG")
    return buffer.getvalue()


def settle(app: QApplication, rounds: int = 6) -> None:
    for _ in range(rounds):
        app.processEvents()


def shot(widget) -> QPixmap:
    """按 1:1 重新绘制一遍再导出。

    这里必须用 render() 而不是 grab()：grab() 取的是窗口那块后台缓冲，
    本机屏幕 125% 缩放下 buffer 是被缩放过的，20px 汉字会被重采样成重影；
    render() 让 Qt 直接按逻辑尺寸重新画，像素和标准渲染逐点一致。
    """
    pixmap = QPixmap(widget.size())
    pixmap.fill(QColor(theme.BG))
    widget.render(pixmap)
    return pixmap


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    app = QApplication(sys.argv)
    window = MainWindow()
    window.resize(1120, 720)
    window.show()
    settle(app, 12)

    # ① 报错翻译页（有结果）
    window.translate_page.input.setPlainText(SAMPLE_TEXT)
    analysis = engine.analyze(SAMPLE_TEXT, source="输入")
    window.translate_page.show_analysis(analysis)
    settle(app, 10)
    path1 = OUT / "01_translate.png"
    shot(window).save(str(path1))
    print("saved", path1, path1.stat().st_size)

    # ② 截图翻译页（真的跑一遍 OCR，验证整条链路）
    import io

    sample = Image.open(io.BytesIO(sample_png()))
    result = ocr.recognize(sample, set(engine.keywords()))
    shot_analysis = engine.analyze(result.repaired, source="截图", joined=True)
    window.switch_page(1)
    window.capture_page.show_captured(shot_analysis, result.text, result.millis)
    settle(app, 10)
    path2 = OUT / "02_capture.png"
    shot(window).save(str(path2))
    print("saved", path2, path2.stat().st_size)

    # ③ 设置页
    window.switch_page(3)
    settle(app, 8)
    path3 = OUT / "03_settings.png"
    shot(window).save(str(path3))
    print("saved", path3, path3.stat().st_size)

    # ④ 悬浮卡
    card = FloatingCard(analysis)
    card.show()
    settle(app, 8)
    path4 = OUT / "04_floating.png"
    shot(card).save(str(path4))
    print("saved", path4, path4.stat().st_size)
    card.close()

    window.close()


if __name__ == "__main__":
    main()
