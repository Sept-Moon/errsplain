"""桌面版的视觉定义：深色（默认）+ 压暗浅色两套调色板，可切换。

设计取向：
- 深色是默认：低亮度底、细描边，长时间盯着不刺眼；
- 浅色刻意压暗：窗口底用蓝灰而不是近白，卡片用灰白而不是纯白，避免一屏惨白；
- 只用一种强调色（科技蓝），其余全是灰度；绿 / 橙 / 红只在固定的状态位置出现；
- 卡片靠 1px 描边区分层次，只有贴在桌面上的悬浮卡才用投影。

切换方式：``theme.apply("dark")`` / ``theme.apply("light")``，会把下面所有模块级
颜色名和 ``STYLESHEET`` 一起换成对应调色板。界面代码一律「用到时再读 theme.X」，
不要在导入时把颜色存进变量或常量，否则切换后不会跟着变。
"""

from __future__ import annotations

import json
import os
from pathlib import Path

# 用 "Microsoft YaHei" 而不是 "Microsoft YaHei UI"：
# 后者在本机没有独立粗体字形，Qt 会用「错位描两遍」伪造粗体，
# 20px 的汉字标题会糊成一团；前者带真粗体（msyhbd），笔画干净。
UI_FONT = "Microsoft YaHei"
MONO_FONT = "Consolas"

SETTINGS_FILE = Path.home() / ".errsplain" / "desktop_settings.json"

DARK = {
    "BG": "#0E121B",           # 窗口底
    "SIDEBAR": "#141925",      # 侧栏底
    "PANEL": "#181D2A",        # 卡片底
    "PANEL_DEEP": "#1F2637",   # 输入框 / 代码块底
    "PANEL_HOVER": "#222A3C",
    "BORDER": "#262F42",       # 卡片描边
    "BORDER_SOFT": "#222A3A",  # 更弱一档的分隔
    "LINE": "#222A3A",         # 卡片内部分隔线
    "TEXT": "#E9EEF8",         # 主文字
    "TEXT_SOFT": "#B7C1D2",    # 正文
    "TEXT_DIM": "#7D879B",     # 说明文字
    "TEXT_FAINT": "#4A556B",   # 占位 / 禁用
    "ACCENT": "#5B8CFF",       # 科技蓝（深色下提亮一档）
    "ACCENT_HOVER": "#4A7BF0",
    "ACCENT_PRESSED": "#3D6BE0",
    "ACCENT_SOFT": "#2A3F73",  # 选区底
    "ACCENT_TINT": "#1C2946",  # 选中项 / 徽章底
    "OK": "#34C98A",
    "OK_TINT": "#14332A",
    "WARN": "#FFA53A",
    "WARN_TINT": "#332616",
    "DANGER": "#F2686F",
    "DANGER_TINT": "#3A1D22",
    "INFO": "#5FB3C7",
    "CODE_BG": "#1F2637",
    "CODE_FG": "#CBD5E7",
    "BTN_BG": "#1B2130",
    "BTN_BORDER": "#2B3549",
    "BTN_HOVER": "#222A3C",
    "BTN_PRESSED": "#262F43",
    "SHADOW": "#000000",
    "SCROLL": "#2E374B",
    "SCROLL_HOVER": "#3B465E",
}

# 浅色压暗：BG 是蓝灰而不是 #F0F5FD 那种近白，卡片 #F8FAFD 而不是 #FFFFFF，
# 大面积白会晃眼；徽章底、代码底也各降一档亮度。
LIGHT = {
    "BG": "#E9EEF6",
    "SIDEBAR": "#F1F4FA",
    "PANEL": "#F8FAFD",
    "PANEL_DEEP": "#EDF2F9",
    "PANEL_HOVER": "#E4EAF4",
    "BORDER": "#D9E1EE",
    "BORDER_SOFT": "#E2E8F2",
    "LINE": "#E6EBF3",
    "TEXT": "#1A2233",
    "TEXT_SOFT": "#3C4658",
    "TEXT_DIM": "#6E7889",
    "TEXT_FAINT": "#A3ACBB",
    "ACCENT": "#3B6EF6",
    "ACCENT_HOVER": "#2F5FD8",
    "ACCENT_PRESSED": "#2752BE",
    "ACCENT_SOFT": "#C3D4FB",
    "ACCENT_TINT": "#DDE7FD",
    "OK": "#1E9E63",
    "OK_TINT": "#DCEFE5",
    "WARN": "#C9780A",
    "WARN_TINT": "#F8EAD5",
    "DANGER": "#D64550",
    "DANGER_TINT": "#F9E0E2",
    "INFO": "#3D8FA8",
    "CODE_BG": "#EDF2FA",
    "CODE_FG": "#2A3346",
    "BTN_BG": "#F8FAFD",
    "BTN_BORDER": "#D3DCEB",
    "BTN_HOVER": "#EDF2FB",
    "BTN_PRESSED": "#E1E9F7",
    "SHADOW": "#1A2233",
    "SCROLL": "#C5CEDD",
    "SCROLL_HOVER": "#AEB9CC",
}

_PALETTES = {"dark": DARK, "light": LIGHT}

# 模块级颜色名，导入时先给深色占位，随后 apply() 按模式覆盖
BG = SIDEBAR = PANEL = PANEL_DEEP = PANEL_HOVER = BORDER = BORDER_SOFT = LINE = ""
TEXT = TEXT_SOFT = TEXT_DIM = TEXT_FAINT = ""
ACCENT = ACCENT_HOVER = ACCENT_PRESSED = ACCENT_SOFT = ACCENT_TINT = ""
OK = OK_TINT = WARN = WARN_TINT = DANGER = DANGER_TINT = INFO = ""
CODE_BG = CODE_FG = ""
BTN_BG = BTN_BORDER = BTN_HOVER = BTN_PRESSED = ""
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
    try:
        SETTINGS_FILE.parent.mkdir(parents=True, exist_ok=True)
        SETTINGS_FILE.write_text(
            json.dumps({"theme": mode}, ensure_ascii=False, indent=1), encoding="utf-8"
        )
    except Exception:
        pass  # 写不进去不影响主功能，下次仍按默认深色启动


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
    padding: 5px 9px;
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
    border-radius: 12px;
    padding: 12px 14px;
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
QMenu::item {{ padding: 6px 20px; border-radius: 5px; color: {TEXT_SOFT}; }}
QMenu::item:selected {{ background: {ACCENT_TINT}; color: {ACCENT}; }}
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
