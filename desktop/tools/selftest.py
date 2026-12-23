"""自检：不依赖鼠标键盘，把能测的逻辑都跑一遍。

跑法：python tools/selftest.py
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

os.environ["ESD_HEADLESS"] = "1"
os.environ["QT_SCALE_FACTOR"] = "1"
os.environ["QT_SCALE_FACTOR_ROUNDING_POLICY"] = "Round"

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from PIL import Image
from PySide6.QtWidgets import QApplication

from esd import engine, hotkey, ocr, ocrfix

FAILS: list[str] = []


def check(name: str, ok: bool, detail: str = "") -> None:
    print(("  OK   " if ok else "  FAIL ") + name + (f"  {detail}" if detail else ""))
    if not ok:
        FAILS.append(name)


def main() -> int:
    app = QApplication(sys.argv)  # noqa: F841 需要 QApplication 才能建控件

    print("[1] 词库")
    count, cats = engine.stats()
    check("词条数不少于 300", count >= 300, str(count))
    check("关键词可用", len(engine.keywords()) > 500, str(len(engine.keywords())))

    print("[2] 匹配")
    a = engine.analyze("ModuleNotFoundError: No module named 'requests'", source="输入")
    check("Python 模块缺失命中首位", bool(a.best) and a.best.entry.id == "python-modulenotfound",
          a.best.entry.id if a.best else "无")
    b = engine.analyze("""2026-12-06 10:00 INFO starting
2026-12-06 10:00 INFO loading config
Error: listen EADDRINUSE: address already in use :::8080
2026-12-06 10:00 INFO exiting""", source="输入")
    check("多行日志挑出错行", bool(b.best), b.used_line[:50])
    c = engine.analyze("今天天气不错，出去走走", source="输入")
    check("无关文本不乱命中", not c.matches, f"命中 {len(c.matches)} 条")

    print("[3] OCR 纠错")
    fixed = ocrfix.repair("Modu1eNotFoundError: NO module named 'requestS'",
                          set(engine.keywords()))
    check("Modu1e -> Module", "ModuleNotFoundError" in fixed, fixed[:40])
    check("requests 不被误改", "requestS" in fixed or "requests" in fixed.lower(), fixed[-20:])
    joined = ocrfix.join_lines("ModuleNotFoundError :\nNO module named")
    check("行拼回一行", joined == "ModuleNotFoundError : NO module named", joined)

    print("[4] OCR 真实识别")
    # 样图现画，不依赖外部文件（以前依赖一张 _ocr_test.png，一删就整段跳过）
    import io

    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from render_ui import sample_png

    r = ocr.recognize(Image.open(io.BytesIO(sample_png())), set(engine.keywords()))
    check("识别出文本", len(r.repaired) > 20, f"{r.millis}ms")
    a2 = engine.analyze(r.repaired, source="截图", joined=True)
    check("OCR 结果命中 Python 词条",
          bool(a2.best) and a2.best.entry.id == "python-modulenotfound",
          a2.best.entry.id if a2.best else "无")
    check("行号误认已纠正", "line 12," in r.repaired, r.repaired[:60])

    print("[5] 热键解析")
    mods, vk = hotkey.parse("Ctrl+Alt+E")
    check("Ctrl+Alt+E", mods == (hotkey.MOD_CONTROL | hotkey.MOD_ALT | hotkey.MOD_NOREPEAT)
          and vk == 0x45, f"mods={mods} vk={vk}")
    try:
        hotkey.parse("Foo+Bar")
        check("非法热键应报错", False)
    except ValueError:
        check("非法热键报错", True)

    print("[6] 界面装配")
    from esd.app import FloatingCard, MainWindow

    w = MainWindow()
    w.resize(1120, 720)
    w.show()
    for _ in range(8):
        app.processEvents()
    check("四页齐全", w.stack.count() == 4, str(w.stack.count()))

    inp = w.translate_page.input
    inp.setPlainText("ModuleNotFoundError: No module named 'requests'")
    for _ in range(4):
        app.processEvents()
    check("单行输入框不超高", inp.height() < 100, f"{inp.height()}px")
    inp.setPlainText("\n".join(["line"] * 60))
    for _ in range(4):
        app.processEvents()
    check("长日志输入框封顶", inp.height() == inp._max_height, f"{inp.height()}px")
    inp.setPlainText("ModuleNotFoundError: No module named 'requests'")
    for _ in range(4):
        app.processEvents()

    w.translate_page.show_analysis(a)
    for _ in range(4):
        app.processEvents()
    cards = w.translate_page.result_list.cards()
    check("结果卡渲染", len(cards) >= 2, str(len(cards)))
    期望置信 = f"{a.best.confidence} · {round(a.best.confidence_score * 100)}%"
    check("顶部置信度使用校准映射", 期望置信 in w.translate_page.meta.text(),
          w.translate_page.meta.text())
    from PySide6.QtWidgets import QLabel
    首卡 = cards[0]
    check("结果卡置信度使用校准映射",
          any(期望置信 in lbl.text() for lbl in 首卡.findChildren(QLabel)), 期望置信)
    check("结果卡默认精简", hasattr(首卡, "_toggle_btn") and not 首卡._expanded)
    展开前 = 首卡._可折叠[0][0].text()
    首卡._toggle()
    展开后 = 首卡._可折叠[0][0].text()
    check("展开全部生效", len(展开后) > len(展开前), f"{len(展开前)} -> {len(展开后)}")
    首卡._toggle()
    card = FloatingCard(a)
    card.adjustSize()
    check("悬浮卡有尺寸", card.width() > 200 and card.height() > 80,
          f"{card.width()}x{card.height()}")
    toast = FloatingCard(title="没有选中文字", detail="先选中一段报错再按热键。")
    check("提示卡可用", toast.width() > 100)

    print("[7] 深浅模式切换")
    from esd import theme as _theme

    原模式 = _theme.mode()
    w.set_theme("light", persist=False)
    for _ in range(4):
        app.processEvents()
    check("切到浅色", _theme.mode() == "light")
    check("切后四页仍在", w.stack.count() == 4)
    check("切后结果还在", len(w.translate_page.result_list.cards()) >= 2)
    w.set_theme(原模式, persist=False)
    for _ in range(4):
        app.processEvents()
    check("切回原模式", _theme.mode() == 原模式)

    w.close()

    print()
    if FAILS:
        print("失败项：", "、".join(FAILS))
        return 1
    print("全部通过")
    return 0


if __name__ == "__main__":
    sys.exit(main())