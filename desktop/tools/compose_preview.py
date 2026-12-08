"""把界面截图做成交付预览。

踩过的坑：早先把三张图竖着拼成 1212×2192，看图端为了塞进一屏会整体缩小，
字全都糊掉——图本身是清楚的，是尺寸太大被压缩了。
所以这里只出「一屏以内」的图：主图放最有代表性的那一页，悬浮卡另出一张原尺寸。
"""

from __future__ import annotations

from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
SHOTS = ROOT / ".preview"
OUT = SHOTS / "errsplain-桌面版.png"
OUT_CARD = SHOTS / "errsplain-划词悬浮卡.png"

BG = (14, 18, 27)
CARD_BG = (24, 29, 42)
TEXT = (233, 238, 248)
DIM = (125, 135, 155)
ACCENT = (91, 140, 255)

FONT_CN = r"C:\Windows\Fonts\msyh.ttc"
FONT_MONO = r"C:\Windows\Fonts\consola.ttf"


def font(size: int, mono: bool = False) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(FONT_MONO if mono else FONT_CN, size)


def panel(shot: Path, caption: str, note: str) -> Image.Image:
    """一张 1:1 的界面截图，顶上配一条说明，不做任何缩放。"""
    img = Image.open(shot)
    pad = 22
    head = 62
    out = Image.new("RGB", (img.width + pad * 2, head + img.height + pad), BG)
    draw = ImageDraw.Draw(out)
    draw.rounded_rectangle([0, 0, out.width - 1, out.height - 1], 14, fill=CARD_BG)
    draw.text((pad, 14), caption, font=font(20), fill=TEXT)
    draw.text((pad, 42), note, font=font(13), fill=DIM)
    out.paste(img, (pad, head))
    return out


def main() -> None:
    main_block = panel(
        SHOTS / "01_translate.png",
        "① 报错翻译",
        "贴一段报错进去，卡片直接给「含义 / 原因 / 修复 / 注意」。多行堆栈自动挑关键行。",
    )

    width = main_block.width + 48
    total_h = 96 + main_block.height + 40
    canvas = Image.new("RGB", (width, total_h), (12, 12, 14))
    draw = ImageDraw.Draw(canvas)
    draw.text((30, 26), "ERRSPLAIN", font=font(22, mono=True), fill=ACCENT)
    draw.text((150, 30), "报错翻译 · 桌面版", font=font(19), fill=TEXT)
    draw.text(
        (30, 62),
        "纯离线 · 917 条词条 · 四页：报错翻译 / 截图翻译 / 历史 / 设置",
        font=font(13),
        fill=DIM,
    )
    canvas.paste(main_block, ((width - main_block.width) // 2, 96))
    canvas.save(OUT)
    print("saved", OUT, canvas.size)

    # 悬浮卡本身就是小图，原尺寸给出，1:1 看细节
    card = Image.open(SHOTS / "05_floating.png")
    lead = 16
    pad = 18
    out = Image.new(
        "RGB", (card.width + pad * 2, card.height + lead + 30 + pad), (12, 12, 14)
    )
    d = ImageDraw.Draw(out)
    d.text((pad, 12), "Ctrl+Alt+E 划词后贴在鼠标旁的卡片", font=font(13), fill=DIM)
    out.paste(card, (pad, lead + 26))
    out.save(OUT_CARD)
    print("saved", OUT_CARD, out.size)


if __name__ == "__main__":
    main()