"""离线 OCR：走 Windows 自带引擎，不联网、不装额外组件。

为什么是这条路：
- Windows 10/11 自带 Windows.Media.Ocr，识别在本机跑，断网也能用；
- 这台机器已经装了 winrt-runtime 与 Windows.Media.Ocr 的 Python 绑定；
- 框选一次的图通常只有几十万像素，实测 120ms 出结果，够快。

已知限制：本机只装了中文识别引擎（zh-Hans-CN），认英文会犯 l→1 这类错，
所以 recognize() 之后一律要过 ocrfix.repair()。
"""

from __future__ import annotations

import asyncio
import io
import time
from dataclasses import dataclass
from functools import lru_cache

from PIL import Image

from . import ocrfix


class OcrUnavailable(RuntimeError):
    """这台机器没有可用的 OCR 引擎。"""


@dataclass
class OcrResult:
    text: str          # 原始识别结果，按行用 \n 连接
    repaired: str      # 修复后的结果，交给匹配引擎用这个
    lines: int
    engine: str
    millis: int


@lru_cache(maxsize=1)
def language_tags() -> tuple[str, ...]:
    """本机 OCR 引擎支持的语言标签（只枚举一次，供设置页/截图页复用）。"""
    try:
        from winrt.windows.media.ocr import OcrEngine

        return tuple(lang.language_tag for lang in OcrEngine.available_recognizer_languages)
    except Exception:
        return ()


@lru_cache(maxsize=1)
def _has_engine() -> bool:
    return bool(language_tags())


async def _recognize_async(png: bytes, keywords: set[str]) -> OcrResult:
    from winrt.windows.graphics.imaging import BitmapDecoder
    from winrt.windows.media.ocr import OcrEngine
    from winrt.windows.storage.streams import DataWriter, InMemoryRandomAccessStream

    engine = OcrEngine.try_create_from_user_profile_languages()
    if engine is None:
        raise OcrUnavailable("系统没有可用的 OCR 识别语言")

    stream = InMemoryRandomAccessStream()
    writer = DataWriter(stream.get_output_stream_at(0))
    writer.write_bytes(png)
    await writer.store_async()
    await writer.flush_async()
    stream.seek(0)

    decoder = await BitmapDecoder.create_async(stream)
    bitmap = await decoder.get_software_bitmap_async()

    started = time.perf_counter()
    result = await engine.recognize_async(bitmap)
    millis = int((time.perf_counter() - started) * 1000)

    raw = "\n".join(line.text for line in result.lines)
    return OcrResult(
        text=raw,
        repaired=ocrfix.prepare(raw, keywords),
        lines=len(result.lines),
        engine=engine.recognizer_language.language_tag,
        millis=millis,
    )


def recognize(image: Image.Image, keywords: set[str] | None = None) -> OcrResult:
    """同步接口：传一张 PIL 图片，拿回识别结果。"""
    if getattr(image, "width", 0) <= 0 or getattr(image, "height", 0) <= 0:
        raise OcrUnavailable("图片尺寸为空，无法识别")
    if image.mode not in ("RGB", "L"):
        image = image.convert("RGB")
    # 小图放大一点精度更好，但超过 2 倍没有收益，只会变慢
    if image.width < 800:
        scale = min(2.0, 800 / max(image.width, 1))
        image = image.resize(
            (int(image.width * scale), int(image.height * scale)), Image.LANCZOS
        )
    buffer = io.BytesIO()
    image.save(buffer, "PNG")
    return asyncio.run(_recognize_async(buffer.getvalue(), keywords or set()))


def available() -> bool:
    return _has_engine()