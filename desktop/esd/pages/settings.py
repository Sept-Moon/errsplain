"""设置页：外观切换、词库与引擎规模、全局热键状态。"""

from __future__ import annotations

import html

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from .. import engine, ocr, theme
from ..widgets import card, divider, dot, keycap, label, tag
from .common import APP_VERSION, 透明, page_header


def _rich_text(值: str) -> str:
    """设置页值文本按富文本渲染；路径/错误信息里的 < & 必须转义，否则会被吞掉。"""
    return html.escape(str(值))


class SettingsPage(QWidget):
    theme_requested = Signal(str)

    def __init__(self, hotkey_ok: bool, hotkey_msg: str) -> None:
        super().__init__()
        layout = QVBoxLayout(self)
        layout.setContentsMargins(28, 24, 28, 24)
        layout.setSpacing(16)

        page_header(layout, "设置", "外观、词库与全局热键")

        self._hotkey_dot: QLabel | None = None
        self._hotkey_badge: QLabel | None = None

        def 行(名称: str, *, 值: str | None = None, 键帽组=None, 状态: str | None = None):
            行布局 = QHBoxLayout()
            行布局.setSpacing(12)
            名 = label(名称, size=12, color="TEXT_DIM")
            名.setFixedWidth(80)
            行布局.addWidget(名)
            if 键帽组 is not None:
                for 键 in 键帽组:
                    行布局.addWidget(keycap(键))
                行布局.addSpacing(4)
            if 值 is not None:
                值标签 = QLabel(_rich_text(值))
                值标签.setTextFormat(Qt.RichText)
                值标签.setWordWrap(True)
                值标签.setStyleSheet(f"{透明} color:{theme.TEXT_SOFT}; font-size:13px;")
                行布局.addWidget(值标签, 1)
            elif 状态 is None:
                # 只有键帽的行：剩余空间给弹性，否则键帽会被拉成一条长框
                行布局.addStretch(1)
            if 状态 is not None:
                self._hotkey_dot = dot("OK")
                self._hotkey_badge = tag(状态, mono=False)
                行布局.addWidget(self._hotkey_dot)
                行布局.addWidget(self._hotkey_badge)
                行布局.addStretch(1)
            return 行布局

        # ---- 外观
        外观卡, 外观布局 = card(margins=(20, 16, 20, 16), spacing=12)
        外观行 = QHBoxLayout()
        外观行.setSpacing(12)
        外观名 = label("外观", size=12, color="TEXT_DIM")
        外观名.setFixedWidth(80)
        外观行.addWidget(外观名)

        分段 = QFrame()
        分段.setStyleSheet(
            f"background:{theme.PANEL}; border:1px solid {theme.BTN_BORDER}; "
            f"border-radius:10px;"
        )
        分段布局 = QHBoxLayout(分段)
        分段布局.setContentsMargins(4, 4, 4, 4)
        分段布局.setSpacing(4)
        for 文本, 模式 in (("深色", "dark"), ("浅色", "light")):
            按钮 = QPushButton(文本)
            按钮.setCheckable(True)
            按钮.setAutoExclusive(True)  # 点已选中的那个不会把它取消
            按钮.setChecked(theme.mode() == 模式)
            按钮.setFixedHeight(28)
            按钮.setCursor(Qt.PointingHandCursor)
            按钮.setStyleSheet(
                f"QPushButton {{ background:transparent; color:{theme.TEXT_SOFT}; "
                f"border:none; border-radius:6px; padding:0 16px; font-size:12px; }}"
                f"QPushButton:hover {{ background:{theme.BTN_HOVER}; }}"
                f"QPushButton:checked {{ background:{theme.PANEL_DEEP}; "
                f"color:{theme.TEXT}; font-weight:600; }}"
            )
            按钮.clicked.connect(lambda _=False, m=模式: self.theme_requested.emit(m))
            分段布局.addWidget(按钮)
        外观行.addWidget(分段)
        外观行.addStretch(1)
        外观布局.addLayout(外观行)
        layout.addWidget(外观卡)

        # ---- 词库与引擎
        count, cats = engine.stats()
        卡一, 布局一 = card(margins=(20, 16, 20, 16), spacing=12)
        布局一.addLayout(行("词库", 值=f"{count} 条词条 · {cats} 个分类"))
        布局一.addWidget(divider())
        布局一.addLayout(行("识别引擎", 值=f"本机离线 · {self._ocr_name()}"))
        布局一.addWidget(divider())
        布局一.addLayout(行("版本", 值=APP_VERSION))
        layout.addWidget(卡一)

        # ---- 全局热键
        卡二, 布局二 = card(margins=(20, 16, 20, 16), spacing=12)
        布局二.addLayout(行("划词热键", 键帽组=["Ctrl", "Alt", "E"]))
        布局二.addWidget(divider())
        布局二.addLayout(行("截图热键", 键帽组=["Ctrl", "Alt", "S"]))
        布局二.addWidget(divider())
        布局二.addLayout(行("热键状态", 状态="已注册" if hotkey_ok else "不可用"))
        layout.addWidget(卡二)

        layout.addStretch(1)

        if not hotkey_ok:
            self.update_hotkey(False, hotkey_msg)

    @staticmethod
    def _ocr_name() -> str:
        """本机 OCR 语言名称（底层枚举结果已由 ocr.language_tags 缓存）。"""
        tags = ocr.language_tags()
        if not tags:
            return "不可用" if not ocr.available() else "无"
        return "、".join(tags)

    def mark_preview(self) -> None:
        """出图/自检模式：本进程没去注册全局热键，界面仍按正常状态显示。"""
        self.update_hotkey(True)

    def update_hotkey(self, ok: bool, message: str = "") -> None:
        色 = theme.OK if ok else theme.DANGER
        if self._hotkey_dot is not None:
            self._hotkey_dot.setStyleSheet(
                f"background:{色}; border:none; border-radius:3px;"
            )
        if self._hotkey_badge is not None:
            文字 = "已注册" if ok else f"不可用：{message or '未知原因'}"
            self._hotkey_badge.setText(文字)
            self._hotkey_badge.setStyleSheet(
                f"{透明} color:{theme.TEXT_DIM if ok else theme.DANGER}; font-size:12px;"
            )
