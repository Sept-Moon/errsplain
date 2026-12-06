"""桌面版的视觉定义：颜色、字号、圆角、样式表。

设计取向：做成一个「工具」而不是「玩具」——
- 深色底、低对比分隔线，长时间盯着不刺眼；
- 只用一种强调色（暖橙），其余全是灰度，避免花花绿绿；
- 卡片靠 1px 描边区分层次，不用大圆角和阴影，这样在 Windows 上不会显得假。
"""

from __future__ import annotations

# ------------------------------------------------------------------ 颜色

BG = "#151518"          # 窗口底
SIDEBAR = "#111113"     # 侧栏底色，比主区更深
PANEL = "#1C1C20"       # 卡片底
PANEL_DEEP = "#17171B"  # 输入框 / 悬浮行底，比卡片再深一档
PANEL_HOVER = "#232328"
BORDER = "#2A2A30"
BORDER_SOFT = "#232328"

TEXT = "#E8E8EA"        # 主文字
TEXT_SOFT = "#C2C2CC"   # 次要文字（正文用它，再暗就会显得发灰）
TEXT_DIM = "#8B8B96"    # 说明文字
TEXT_FAINT = "#5E5E68"  # 占位 / 禁用 / 弱化的破折号

ACCENT = "#D98A5B"      # 暖橙，和命令行版同一个品牌色
ACCENT_SOFT = "#8A5B3C"
ACCENT_TINT = "rgba(217,138,91,0.12)"  # 选中项的浅橙底
OK = "#6FBF73"
WARN = "#E0B15A"
DANGER = "#E06C75"
INFO = "#5FB3C7"

CODE_BG = "#26262C"
CODE_FG = "#8FD3CB"

# 用 "Microsoft YaHei" 而不是 "Microsoft YaHei UI"：
# 后者在本机没有独立粗体字形，Qt 会用「错位描两遍」伪造粗体，
# 20px 的汉字标题会糊成一团；前者带真粗体（msyhbd），笔画干净。
UI_FONT = "Microsoft YaHei"
MONO_FONT = "Consolas"

# 分类色：和命令行版的分类徽章保持一致的取向
CATEGORY_COLORS = {
    "python": "#5FA8D3",
    "npm": "#CB5B5B",
    "node": "#7FA650",
    "git": "#D98A5B",
    "docker": "#4FA3D1",
    "linux": "#B58BD1",
    "java": "#D1A24F",
    "rust": "#C77B4F",
    "lua": "#5B7FC7",
    "general": "#8C8C98",
}

STYLESHEET = f"""
QWidget {{
    background: transparent;
    color: {TEXT};
    font-family: "{UI_FONT}";
    font-size: 13px;
}}

#Root {{
    background: {BG};
    border: 1px solid {BORDER};
    border-radius: 10px;
}}

/* ---------------- 侧栏 ---------------- */
#Sidebar {{
    background: {SIDEBAR};
    border-top-left-radius: 10px;
    border-bottom-left-radius: 10px;
    border-right: 1px solid {BORDER_SOFT};
}}

#Brand {{
    color: {TEXT};
    font-size: 15px;
    font-weight: 600;
    letter-spacing: 1.2px;
}}

#BrandSub {{
    color: {TEXT_DIM};
    font-size: 11px;
}}

QPushButton#Nav {{
    text-align: left;
    padding: 9px 12px 9px 10px;
    border: none;
    border-left: 3px solid transparent;
    border-radius: 7px;
    color: {TEXT_DIM};
    font-size: 13px;
    background: transparent;
}}
QPushButton#Nav:hover {{
    background: {PANEL_DEEP};
    color: {TEXT_SOFT};
}}
QPushButton#Nav:checked {{
    background: {ACCENT_TINT};
    border-left: 3px solid {ACCENT};
    color: {ACCENT};
    font-weight: 600;
}}

#NavMark {{
    color: {ACCENT};
}}

#SideFoot {{
    color: {TEXT_DIM};
    font-size: 11px;
}}

/* ---------------- 通用 ---------------- */
QPlainTextEdit#Input {{
    background: {PANEL_DEEP};
    border: 1px solid {BORDER};
    border-radius: 8px;
    padding: 12px;
    color: {TEXT};
    font-family: "{MONO_FONT}";
    font-size: 13px;
    selection-background-color: {ACCENT_SOFT};
}}
QPlainTextEdit#Input:focus {{
    border: 1px solid {ACCENT};
}}

QPushButton#Primary {{
    background: {ACCENT};
    color: #17171A;
    border: none;
    border-radius: 8px;
    padding: 9px 20px;
    font-weight: 600;
}}
QPushButton#Primary:hover {{ background: #E39A6C; }}
QPushButton#Primary:pressed {{ background: #C77A4D; }}
QPushButton#Primary:disabled {{ background: {ACCENT_SOFT}; color: #8C8C98; }}

QPushButton#Ghost {{
    background: rgba(255,255,255,0.04);
    border: 1px solid {BORDER};
    border-radius: 8px;
    padding: 8px 14px;
    color: {TEXT_SOFT};
}}
QPushButton#Ghost:hover {{
    border: 1px solid #3A3A42;
    color: {TEXT};
    background: rgba(255,255,255,0.08);
}}
QPushButton#Ghost:pressed {{
    background: rgba(255,255,255,0.05);
}}

QScrollArea {{ border: none; }}
QScrollBar:vertical {{
    background: transparent;
    width: 6px;
    margin: 2px;
}}
QScrollBar::handle:vertical {{
    background: #33333B;
    border-radius: 3px;
    min-height: 30px;
}}
QScrollBar::handle:vertical:hover {{ background: #43434D; }}
QScrollBar::add-line, QScrollBar::sub-line {{ height: 0; }}
QScrollBar::add-page, QScrollBar::sub-page {{ background: transparent; }}

/* ---------------- 结果卡片 ---------------- */
#Card {{
    background: {PANEL};
    border: 1px solid {BORDER_SOFT};
    border-radius: 10px;
}}
#HistoryRow {{
    background: {PANEL};
    border: 1px solid {BORDER_SOFT};
    border-radius: 8px;
}}
#HistoryRow:hover {{
    background: {PANEL_DEEP};
}}
#CardTitle {{
    color: {TEXT};
    font-size: 17px;
    font-weight: 600;
}}
#CardBody {{
    color: {TEXT_SOFT};
    font-size: 13px;
}}
#SectionLabel {{
    color: {TEXT_DIM};
    font-size: 11px;
    letter-spacing: 0.6px;
}}
#OcrBox {{
    background: {PANEL};
    border: 1px solid {BORDER_SOFT};
    border-radius: 7px;
    padding: 9px 11px;
    color: {TEXT_SOFT};
    font-family: "{MONO_FONT}";
    font-size: 12px;
}}
#Meta {{
    color: {TEXT_DIM};
    font-size: 11px;
}}
#CodeBlock {{
    background: {CODE_BG};
    border: 1px solid #32323A;
    border-radius: 6px;
    padding: 8px 10px;
    color: {CODE_FG};
    font-family: "{MONO_FONT}";
    font-size: 12px;
}}

/* ---------------- 输入提示 ---------------- */
#Hint {{
    color: {TEXT_DIM};
    font-size: 12px;
}}
#Empty {{
    color: {TEXT_DIM};
    font-size: 13px;
}}
"""