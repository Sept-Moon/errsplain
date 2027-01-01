"""桌面版的视觉定义：深色（默认）+ 浅色两套调色板，可切换。

设计取向（按 unslop 的做法收敛过一遍）：
- 表面全部走一条中性 ramp（墨色），深浅两套都保持「灰」，蓝色只当强调色用；
- 文字只有三档：主 / 次 / 弱（TEXT_FAINT 与 TEXT_DIM 同值，占位与禁用不再单独一档）；
- 强调色只出现在三处：侧栏选中项、logo 方块、文本选中底；主按钮用中性填充
  （深色是米白底深字，浅色是墨底白字），比彩色按钮更克制；
- 绿 / 橙 / 红只在「状态点」和「注意条」这种有含义的位置出现；
- 卡片靠 1px 细线区分层次，只有贴在桌面上的悬浮卡才用投影。

切换方式：``theme.apply("dark")`` / ``theme.apply("light")``，会把下面所有模块级
颜色名和 ``STYLESHEET`` 一起换成对应调色板。界面代码一律「用到时再读 theme.X」，
不要在导入时把颜色存进变量或常量，否则切换后不会跟着变。
"""

from __future__ import annotations

import json
import os
import tempfile
from pathlib import Path

# 用 "Microsoft YaHei" 而不是 "Microsoft YaHei UI"：
# 后者在本机没有独立粗体字形，Qt 会用「错位描两遍」伪造粗体，
# 20px 的汉字标题会糊成一团；前者带真粗体（msyhbd），笔画干净。
UI_FONT = "Microsoft YaHei"
MONO_FONT = "Consolas"

SETTINGS_FILE = Path.home() / ".errsplain" / "desktop_settings.json"

DARK = {
    "BG": "#0B0D14",           # 页面底
    "SIDEBAR": "#07080D",      # 侧栏底（最深一档）
    "PANEL": "#11141C",        # 卡片底
    "PANEL_DEEP": "#1A1E28",   # 输入框 / 代码块 / 选中行（抬一档）
    "PANEL_HOVER": "#1E2330",
    "NAV_SELECTED": "#1A1E28",  # 侧栏选中行：比侧栏底抬一档
    "BORDER": "#23262D",       # 卡片描边（主文字 8% 叠在卡片上）
    "BORDER_SOFT": "#1E2129",  # 更弱一档的分隔
    "LINE": "#1E2129",         # 卡片内部分隔线
    "TEXT": "#EEF0F5",         # 主文字
    "TEXT_SOFT": "#A3A9B8",    # 正文
    "TEXT_DIM": "#838B9F",     # 弱文字（元信息、标签）
    "TEXT_FAINT": "#838B9F",   # 与弱文字同值：占位 / 禁用不再单独一档
    "ACCENT": "#4C7DFF",       # 强调色，只给选中态 / logo / 文本选中底
    "ACCENT_HOVER": "#5F8DFF",
    "ACCENT_PRESSED": "#3D6BE0",
    "ACCENT_SOFT": "#1C2A4A",  # 文本选中底
    "ACCENT_TINT": "#18233B",
    "OK": "#4CC38A",
    "OK_TINT": "#12261D",
    "WARN": "#D99B3C",
    "WARN_TINT": "#2A2013",
    "DANGER": "#F06A6E",
    "DANGER_TINT": "#2E1619",
    "INFO": "#5FB3C7",
    "CODE_BG": "#1A1E28",
    "CODE_FG": "#D5DBE6",
    "INLINE_BG": "#181D29",
    "INLINE_FG": "#CFE0FF",
    "BTN_BG": "#1A1E28",
    "BTN_BORDER": "#2A2E38",
    "BTN_HOVER": "#222836",
    "BTN_PRESSED": "#262C3B",
    "BTN_PRIMARY_BG": "#EEF0F5",      # 主按钮：米白底 + 深字
    "BTN_PRIMARY_FG": "#0B0D14",
    "BTN_PRIMARY_HOVER": "#D9DEE8",
    "BTN_PRIMARY_PRESSED": "#C6CCD8",
    "SHADOW": "#000000",
    "SCROLL": "#2A2F3A",
    "SCROLL_HOVER": "#3A404D",
}

LIGHT = {
    "BG": "#F5F7FA",
    "SIDEBAR": "#EEF1F6",
    "PANEL": "#FFFFFF",
    "PANEL_DEEP": "#ECEFF4",
    "PANEL_HOVER": "#E6EAF1",
    "NAV_SELECTED": "#FFFFFF",  # 浅色下选中行比侧栏底更亮一档
    "BORDER": "#DDE1E8",        # 白卡片压在浅灰底上，描边要够一档才看得出边界
    "BORDER_SOFT": "#E4E8EF",
    "LINE": "#E3E7EE",
    "TEXT": "#111827",
    "TEXT_SOFT": "#4B5565",
    "TEXT_DIM": "#5F6B7D",
    "TEXT_FAINT": "#5F6B7D",
    "ACCENT": "#2F5FD8",
    "ACCENT_HOVER": "#2752BE",
    "ACCENT_PRESSED": "#1F45A3",
    "ACCENT_SOFT": "#CFDCEB",
    "ACCENT_TINT": "#E6ECFD",
    "OK": "#16A34A",
    "OK_TINT": "#E3F4EA",
    "WARN": "#8A5A06",
    "WARN_TINT": "#F7ECD9",
    "DANGER": "#C81E1E",
    "DANGER_TINT": "#FBE6E6",
    "INFO": "#3D8FA8",
    "CODE_BG": "#ECEFF4",
    "CODE_FG": "#27303F",
    "INLINE_BG": "#EEF2F8",
    "INLINE_FG": "#1F3A6E",
    "BTN_BG": "#FFFFFF",
    "BTN_BORDER": "#DCDFE6",
    "BTN_HOVER": "#F1F3F7",
    "BTN_PRESSED": "#E8EBF1",
    "BTN_PRIMARY_BG": "#111827",      # 主按钮：墨底 + 白字
    "BTN_PRIMARY_FG": "#FFFFFF",
    "BTN_PRIMARY_HOVER": "#1F2937",
    "BTN_PRIMARY_PRESSED": "#273244",
    "SHADOW": "#111827",
    "SCROLL": "#CFD4DD",
    "SCROLL_HOVER": "#B5BCC8",
}

_PALETTES = {"dark": DARK, "light": LIGHT}

# 模块级颜色名，导入时先给深色占位，随后 apply() 按模式覆盖
BG = SIDEBAR = PANEL = PANEL_DEEP = PANEL_HOVER = NAV_SELECTED = BORDER = BORDER_SOFT = LINE = ""
TEXT = TEXT_SOFT = TEXT_DIM = TEXT_FAINT = ""
ACCENT = ACCENT_HOVER = ACCENT_PRESSED = ACCENT_SOFT = ACCENT_TINT = ""
OK = OK_TINT = WARN = WARN_TINT = DANGER = DANGER_TINT = INFO = ""
CODE_BG = CODE_FG = INLINE_BG = INLINE_FG = ""
BTN_BG = BTN_BORDER = BTN_HOVER = BTN_PRESSED = ""
BTN_PRIMARY_BG = BTN_PRIMARY_FG = BTN_PRIMARY_HOVER = BTN_PRIMARY_PRESSED = ""
SHADOW = SCROLL = SCROLL_HOVER = ""

_MODE = "dark"
STYLESHEET = ""


def load_mode() -> str:
    """读出要用的模式：环境变量 ESD_THEME 优先，其次用户设置，默认深色。"""
    env = os.environ.get("ESD_THEME", "").strip().lower()
    if env in _PALETTES:
        return env
    try:
        data = json.loads(SETTINGS_FILE.read_text(encoding="utf-8"))
        mode = str(data.get("theme", "")).strip().lower()
        if mode in _PALETTES:
            return mode
    except Exception:
        pass
    return "dark"


def save_mode(mode: str) -> None:
    if mode not in _PALETTES:
        return
    tmp_name = ""
    try:
        SETTINGS_FILE.parent.mkdir(parents=True, exist_ok=True)
        # 先写同目录临时文件再原子替换：写到一半崩溃/断电不会留下半截 JSON，
        # 把用户原本的主题设置弄丢。
        fd, tmp_name = tempfile.mkstemp(
            dir=str(SETTINGS_FILE.parent),
            prefix=SETTINGS_FILE.name + ".",
            suffix=".tmp",
        )
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            json.dump({"theme": mode}, fh, ensure_ascii=False, indent=1)
            fh.flush()
            os.fsync(fh.fileno())
        os.replace(tmp_name, SETTINGS_FILE)
        tmp_name = ""
    except Exception:
        if tmp_name:
            try:
                os.unlink(tmp_name)
            except OSError:
                pass
        # 写不进去不影响主功能，下次仍按默认深色启动


def mode() -> str:
    return _MODE


def is_dark() -> bool:
    return _MODE == "dark"


def _build_stylesheet() -> str:
    """全局样式表。

    刻意不在 QWidget 上写 font-size：全局字号和控件自身字号叠在一起，
    125% 缩放下汉字会重影。默认字号交给 QApplication.setFont()，
    需要别的字号就在控件自己的样式里写。
    """
    return f"""
QWidget {{
    background: transparent;
    color: {TEXT};
    font-family: "{UI_FONT}";
}}
QLabel {{
    background: transparent;
    border: none;
}}

/* ---------------- 页面底色 ---------------- */
/* 全局 QWidget 是 transparent，所以页面根和主窗口必须自己把 BG 画出来。
   不画的话卡片之间的空隙会直接露出窗口底（Windows 上是黑色），
   深色模式下看不出来，浅色模式就成了「有深有浅」。 */
QWidget#mainWindow {{ background: {BG}; }}
QWidget#page {{ background: {BG}; }}
QToolTip {{
    background: {PANEL};
    color: {TEXT};
    border: 1px solid {BORDER};
    border-radius: 6px;
    padding: 4px 8px;
}}

/* ---------------- 滚动条 ---------------- */
QScrollArea {{ border: none; background: transparent; }}
QScrollBar:vertical {{
    background: transparent;
    width: 8px;
    margin: 2px;
}}
QScrollBar::handle:vertical {{
    background: {SCROLL};
    border-radius: 4px;
    min-height: 32px;
}}
QScrollBar::handle:vertical:hover {{ background: {SCROLL_HOVER}; }}
QScrollBar::add-line, QScrollBar::sub-line {{ height: 0; }}
QScrollBar::add-page, QScrollBar::sub-page {{ background: transparent; }}

/* ---------------- 输入框 ---------------- */
QPlainTextEdit {{
    background: {PANEL_DEEP};
    border: 1px solid {BORDER_SOFT};
    border-radius: 8px;
    padding: 12px 16px;
    color: {TEXT_SOFT};
    font-family: "{MONO_FONT}";
    font-size: 13px;
    selection-background-color: {ACCENT_SOFT};
}}
QPlainTextEdit:focus {{ border: 1px solid {ACCENT}; }}

/* ---------------- 托盘菜单 ---------------- */
QMenu {{
    background: {PANEL};
    border: 1px solid {BORDER};
    border-radius: 8px;
    padding: 4px;
}}
QMenu::item {{ padding: 8px 16px; border-radius: 4px; color: {TEXT_SOFT}; }}
QMenu::item:selected {{ background: {PANEL_DEEP}; color: {TEXT}; }}
QMenu::separator {{ height: 1px; background: {LINE}; margin: 4px 8px; }}
"""


def apply(mode: str | None = None) -> str:
    """把模块级颜色名和 STYLESHEET 全部换成指定模式，返回实际模式。"""
    global _MODE, STYLESHEET
    target = mode if mode in _PALETTES else load_mode()
    _MODE = target
    globals().update(_PALETTES[target])
    STYLESHEET = _build_stylesheet()
    return _MODE


# 导入即按用户设置（默认深色）生效，保证任何时候读 theme.X 都是当前模式的颜色
apply()
