"""结果卡与结果列表：单条结果卡、纯文本导出、平台命令过滤、可复用结果区。

从 widgets.py 拆出来，只管「一条匹配结果怎么展示」；通用小部件留在 widgets.py。
"""

from __future__ import annotations

import re
import sys
from functools import lru_cache

from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QGuiApplication
from PySide6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QScrollArea,
    QVBoxLayout,
    QWidget,
)

from . import theme
from .widgets import divider, dot, inline_html, label, tag, 透明

# 结果卡默认只列这么多条原因 / 修复，其余折叠。词库里中位各 4 条，
# 一次全铺出来就是一大段字；想看全的按「展开全部」。
精简条数 = 2

# 明显只属于某个平台的命令特征：用来在命令条里过滤掉另一平台跑不通的命令。
# 平台专属的「命令词」只在命令开头或 && / || / ; / | 之后才算数，避免把
# `docker service ls` 里的 `ls`、`hive --service metastore` 里的 `service` 误判。
_CMD_START = r"(?:^|&&|\|\||;|\|)\s*"
_WIN_CMD_RE = re.compile(
    _CMD_START + r"(?:where|dir|findstr|tasklist|taskkill|netsh|chcp|cls|copy|xcopy|call|"
    r"ipconfig|wsl|setx|robocopy|winget)\b"
    r"|" + _CMD_START + r"set\s+[A-Za-z_]\w*="
    r"|" + _CMD_START + r"reg\s+(?:add|query|delete)\b"
    r"|" + _CMD_START + r"py(?:\.exe)?(?:\s|$)"
    r"|\bnetstat\s+-ano\b|\\Scripts\\|\.bat\b|\.exe\b|[A-Za-z]:\\"
    r"|%[A-Za-z_]\w*%|\$env:[A-Za-z_]\w*",
    re.IGNORECASE,
)
_POSIX_CMD_RE = re.compile(
    _CMD_START + r"(?:which|source|chmod|chown|chgrp|sudo|brew|apt|apt-get|yum|dnf|pacman|export|"
    r"grep|awk|sed|ls|rm|cp|mv|touch|pwd|whoami|uname|lsof|systemctl|tail|head|df|du|dmesg|"
    r"lsattr|chattr|ulimit|cat|xcode-select|xcodebuild|killall|wc)\b"
    r"|" + _CMD_START + r"service\s+(?:start|stop|restart|status|reload)\b"
    r"|" + _CMD_START + r"ps\s+(?:aux|-[a-z]*e[a-z]*)\b"
    r"|" + _CMD_START + r"netstat\s+-(?:tlnp|tulnp|lntp|tlpn)\b"
    r"|" + _CMD_START + r"kill\s+-"
    r"|/bin/|venv/bin/|\.sh\b|~/|\$(?!(?:env):)(?:\(|\{?[A-Za-z_])",
    re.IGNORECASE,
)

_PLATFORM_WIN = "win"
_PLATFORM_POSIX = "posix"
_平台标签 = {_PLATFORM_WIN: "Windows", _PLATFORM_POSIX: "macOS / Linux", "": ""}


def _flash_reset(
    按钮: QPushButton,
    文字: str,
    样式: str | None = None,
    *,
    延迟毫秒: int = 1200,
) -> None:
    """复制成功反馈：延迟后把按钮恢复原状。

    定时器挂在按钮自己身上：1.2 秒内如果用户重新分析导致卡片被销毁，
    定时器跟着销毁，不会再回调到已删除的 Qt 控件上（QTimer.singleShot
    的 lambda 捕获已被 deleteLater 的按钮会抛 RuntimeError）。
    """
    timer = QTimer(按钮)
    timer.setSingleShot(True)

    def 恢复() -> None:
        按钮.setText(文字)
        按钮.setEnabled(True)
        if 样式 is not None:
            按钮.setStyleSheet(样式)

    timer.timeout.connect(恢复)
    timer.start(max(1, 延迟毫秒))


def _cmd_platform(cmd: str) -> str:
    """判断一条命令明显属于哪个平台；跨平台通用命令返回空串。"""
    文本 = cmd.strip()
    win = bool(_WIN_CMD_RE.search(文本))
    posix = bool(_POSIX_CMD_RE.search(文本))
    if win and not posix:
        return _PLATFORM_WIN
    if posix and not win:
        return _PLATFORM_POSIX
    return ""


@lru_cache(maxsize=256)
def _commands_for_platform_cached(
    commands: tuple[str, ...], is_windows: bool
) -> tuple[tuple[str, str], ...]:
    全部 = [(cmd, _cmd_platform(cmd)) for cmd in commands]
    if is_windows:
        保留 = [(cmd, tag) for cmd, tag in 全部 if tag != _PLATFORM_POSIX]
    else:
        保留 = [(cmd, tag) for cmd, tag in 全部 if tag != _PLATFORM_WIN]
    if not 保留:
        保留 = 全部
    return tuple((cmd, _平台标签[tag]) for cmd, tag in 保留)


def commands_for_platform(
    commands: list[str] | tuple[str, ...], *, is_windows: bool | None = None
) -> list[tuple[str, str]]:
    """按当前系统筛选命令，返回 [(命令, 平台标签)]。

    只滤掉「明显属于另一个平台」的命令（比如 Windows 上的 `which python`）；
    如果滤完一条不剩，就原样保留，宁可多给也不让命令区空着。
    结果按 (命令元组, 是否 Windows) 缓存，避免每次重建卡片都重跑正则。
    """
    if is_windows is None:
        is_windows = sys.platform == "win32"
    有效命令 = tuple(
        cmd.strip() for cmd in commands if isinstance(cmd, str) and cmd.strip()
    )
    if not 有效命令:
        return []
    return list(_commands_for_platform_cached(有效命令, is_windows))


def _commands_of(entry) -> list[str]:
    """词条里可以直接执行的命令；旧版 errsplain 没有这个方法时退回显式 commands。"""
    取 = getattr(entry, "runnable_commands", None)
    if callable(取):
        return list(取())
    return list(getattr(entry, "commands", ()) or ())


def _小按钮样式() -> str:
    """复制类小按钮的统一样式（用到时再读 theme，深浅模式都不用重建）。"""
    return (
        f"QPushButton {{ background:{theme.BTN_BG}; color:{theme.TEXT_SOFT}; "
        f"border:1px solid {theme.BTN_BORDER}; border-radius:8px; "
        f"padding:0 12px; font-size:12px; }}"
        f"QPushButton:hover {{ background:{theme.BTN_HOVER}; }}"
        f"QPushButton:pressed {{ background:{theme.BTN_PRESSED}; }}"
    )


def _plain_text(entry, *, is_windows: bool | None = None) -> str:
    """一条结果的纯文本版本，供复制 / 写回剪贴板。纯拼装，不碰 Qt 控件。"""
    lines = [entry.title, "", f"含义：{entry.meaning}"]
    if entry.causes:
        lines += ["", "原因："] + [f"· {c}" for c in entry.causes]
    if entry.fixes:
        lines += ["", "修复："] + [
            f"{i}. {f}" for i, f in enumerate(entry.fixes, start=1)
        ]
    # 和卡片里命令条保持一致：按当前系统过滤掉另一平台跑不通的命令
    命令 = [cmd for cmd, _ in commands_for_platform(_commands_of(entry), is_windows=is_windows)]
    if 命令:
        lines += ["", "命令："] + 命令
    if entry.note:
        lines += ["", f"注意：{entry.note}"]
    return "\n".join(lines)


plain_text = _plain_text


def _confidence_kind(confidence: str) -> str:
    return {"高": "ok", "中": "warn", "低": "danger"}.get(confidence, "accent")


def _confidence_color(confidence: str) -> str:
    """置信度只用一个状态点表示颜色，文字保持弱档。"""
    return {
        "高": theme.OK,
        "中": theme.WARN,
        "低": theme.DANGER,
    }.get(confidence, theme.TEXT_DIM)


class ResultCard(QFrame):
    """一条匹配结果的完整卡片。"""

    def __init__(
        self, match, *, rank: int = 0, weak: bool = False, parent: QWidget | None = None
    ) -> None:
        super().__init__(parent)
        self._match = match
        self._expanded = False
        self._可折叠: list[tuple[QLabel, str, str]] = []
        self._commands = commands_for_platform(_commands_of(match.entry))

        self.setStyleSheet(
            f"background:{theme.PANEL}; border:1px solid {theme.BORDER}; "
            f"border-radius:16px;"
        )
        outer = QVBoxLayout(self)
        outer.setContentsMargins(24, 18, 24, 18)
        outer.setSpacing(12)

        self._build_header(outer, rank=rank, weak=weak)
        outer.addWidget(
            label(match.entry.title, size=16, color="TEXT", bold=600, wrap=True)
        )
        self._build_sections(outer)
        self._build_command_block(outer)
        self._build_note(outer)
        self._build_foot(outer)

    # ------------------------------------------------------------------ 构建分块
    def _build_header(self, outer: QVBoxLayout, *, rank: int, weak: bool) -> None:
        """顶部：分类 + 首选/参考 + 置信度（状态点 + 统一百分比）。"""
        entry = self._match.entry
        match = self._match
        top = QHBoxLayout()
        top.setSpacing(8)
        top.addWidget(tag(entry.category))
        if weak:
            top.addWidget(tag("参考", mono=False))
        elif rank == 0:
            top.addWidget(tag("首选", mono=False))
        top.addStretch(1)
        top.addWidget(dot(_confidence_color(match.confidence)))
        top.addWidget(
            label(
                f"{match.confidence} · {round(match.confidence_score * 100)}%",
                size=12,
                color="TEXT_DIM",
                mono=True,
            )
        )
        outer.addLayout(top)

    def _build_sections(self, outer: QVBoxLayout) -> None:
        """分段正文：每段带小标题，段与段之间一条细线。

        默认只给「含义 + 2 条原因 + 2 条修复」，其余折叠在「展开全部」后面：
        词库里原因和修复中位各 4 条，一次全铺出来就是一大段字。
        """
        entry = self._match.entry
        段落: list[tuple[str, str, str]] = []   # 小标题, 精简, 完整

        含义文本 = inline_html(entry.meaning)
        段落.append(("这是什么意思", 含义文本, 含义文本))

        if entry.causes:
            def 原因文本(条数: int) -> str:
                return "<br>".join(
                    f'<span style="color:{theme.TEXT_DIM};">•</span>&nbsp;&nbsp;'
                    f"{inline_html(c)}"
                    for c in entry.causes[:条数]
                )

            段落.append(("可能的原因", 原因文本(精简条数), 原因文本(len(entry.causes))))

        if entry.fixes:
            def 修复文本(条数: int) -> str:
                return "<br>".join(
                    f'<span style="color:{theme.TEXT_DIM}; font-family:{theme.MONO_FONT};">'
                    f"{i:02d}</span>&nbsp;&nbsp;{inline_html(fix)}"
                    for i, fix in enumerate(entry.fixes[:条数], start=1)
                )

            段落.append(("怎么修", 修复文本(精简条数), 修复文本(len(entry.fixes))))

        for 序, (小标题, 精简, 完整) in enumerate(段落):
            块 = QVBoxLayout()
            块.setSpacing(5)
            块.addWidget(label(小标题, size=12, color="TEXT_DIM", bold=600))
            正文 = label(精简, wrap=True, rich=True)
            正文.setStyleSheet(
                f"{透明} color:{theme.TEXT_SOFT}; font-size:13px; line-height:160%;"
            )
            块.addWidget(正文)
            outer.addLayout(块)
            if 精简 != 完整:
                self._可折叠.append((正文, 精简, 完整))
            if 序 < len(段落) - 1 or entry.note or self._commands:
                outer.addWidget(divider())

    def _build_command_block(self, outer: QVBoxLayout) -> None:
        """命令：终端条，一条一行 + 平台标签 + 复制按钮。"""
        entry = self._match.entry
        if not self._commands:
            return
        块 = QVBoxLayout()
        块.setSpacing(6)
        块.addWidget(label("命令", size=12, color="TEXT_DIM", bold=600))
        终端 = QFrame()
        终端.setStyleSheet(
            f"background:{theme.CODE_BG}; border:1px solid {theme.BORDER_SOFT}; "
            f"border-radius:10px;"
        )
        终端布局 = QVBoxLayout(终端)
        终端布局.setContentsMargins(12, 10, 10, 10)
        终端布局.setSpacing(6)
        for 命令, 平台 in self._commands:
            行 = QHBoxLayout()
            行.setSpacing(8)
            if 平台:
                徽标 = QLabel(平台)
                徽标.setStyleSheet(
                    f"background:{theme.BTN_BG}; color:{theme.TEXT_DIM}; "
                    f"border:1px solid {theme.BTN_BORDER}; border-radius:5px; "
                    f"padding:1px 6px; font-family:{theme.MONO_FONT}; font-size:11px;"
                )
                行.addWidget(徽标)
            行.addWidget(label("$", size=12, color="TEXT_DIM", mono=True))
            行.addWidget(
                label(命令, size=12, color="CODE_FG", mono=True, wrap=True), 1
            )
            按钮 = QPushButton("复制")
            按钮.setFixedHeight(26)
            按钮.setCursor(Qt.PointingHandCursor)
            按钮.setStyleSheet(_小按钮样式())
            按钮.clicked.connect(
                lambda _=False, c=命令, b=按钮: self._copy_command(c, b)
            )
            行.addWidget(按钮)
            终端布局.addLayout(行)
        块.addWidget(终端)
        outer.addLayout(块)
        if entry.note:
            outer.addWidget(divider())

    def _build_note(self, outer: QVBoxLayout) -> None:
        entry = self._match.entry
        if not entry.note:
            return
        注意条 = QFrame()
        注意条.setStyleSheet(
            f"background:{theme.WARN_TINT}; border:none; border-radius:8px;"
        )
        注意布局 = QHBoxLayout(注意条)
        注意布局.setContentsMargins(16, 12, 16, 12)
        注意文本 = label(inline_html(entry.note), wrap=True, rich=True)
        注意文本.setStyleSheet(
            f"{透明} color:{theme.WARN}; font-size:13px; line-height:155%;"
        )
        注意布局.addWidget(注意文本)
        outer.addWidget(注意条)

    def _build_foot(self, outer: QVBoxLayout) -> None:
        """底部：展开全部 + 复制。"""
        foot = QHBoxLayout()
        foot.setSpacing(8)
        foot.addStretch(1)
        if self._可折叠:
            self._toggle_btn = QPushButton("展开全部")
            self._toggle_btn.setFixedHeight(32)
            self._toggle_btn.setCursor(Qt.PointingHandCursor)
            self._toggle_btn.setStyleSheet(_小按钮样式())
            self._toggle_btn.clicked.connect(self._toggle)
            foot.addWidget(self._toggle_btn)
        self._copy_btn = QPushButton("复制")
        self._copy_btn.setFixedHeight(32)
        self._copy_btn.setCursor(Qt.PointingHandCursor)
        self._copy_btn.setStyleSheet(_小按钮样式())
        self._copy_btn.clicked.connect(self._copy)
        foot.addWidget(self._copy_btn)
        outer.addLayout(foot)

    # ------------------------------------------------------------------
    def _toggle(self) -> None:
        """精简 / 完整 两种正文切换。"""
        self._expanded = not self._expanded
        for 控件, 精简, 完整 in self._可折叠:
            控件.setText(完整 if self._expanded else 精简)
        self._toggle_btn.setText("收起" if self._expanded else "展开全部")

    def plain_text(self) -> str:
        """纯文本版本，供复制 / 写回剪贴板。"""
        return _plain_text(self._match.entry)

    def _copy_command(self, 命令: str, 按钮: QPushButton) -> None:
        """复制单条命令：复制出去就是命令本身，不带反引号和多余空格。"""
        QGuiApplication.clipboard().setText(命令)
        按钮.setText("✓")
        按钮.setEnabled(False)
        _flash_reset(按钮, "复制")

    def _copy(self) -> None:
        QGuiApplication.clipboard().setText(self.plain_text())
        # 复制成功给个明确反馈：按钮变绿，1.2 秒后复原
        btn = self._copy_btn
        btn.setText("✓ 已复制")
        btn.setEnabled(False)
        btn.setStyleSheet(
            f"QPushButton {{ background:{theme.OK_TINT}; color:{theme.OK}; "
            f"border:1px solid {theme.OK}; border-radius:8px; "
            f"padding:0 12px; font-size:12px; }}"
        )
        _flash_reset(btn, "复制", _小按钮样式())


class ResultList(QScrollArea):
    """结果卡片列表：滚动区 + 清空 + matches/weak 渲染 + 空结果占位。

    翻译页和截图页共用；两页原来各写了一遍这段逻辑。
    """

    def __init__(self, *, empty_hint: str = "", parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._empty_hint = empty_hint
        self.setWidgetResizable(True)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        host = QWidget()
        self._layout = QVBoxLayout(host)
        self._layout.setContentsMargins(0, 0, 10, 4)
        self._layout.setSpacing(12)
        self._layout.addStretch(1)
        self.setWidget(host)

    def clear(self) -> None:
        while self._layout.count() > 1:
            item = self._layout.takeAt(0)
            widget = item.widget()
            if widget is not None:
                widget.deleteLater()

    def cards(self) -> list[ResultCard]:
        out: list[ResultCard] = []
        for i in range(self._layout.count()):
            widget = self._layout.itemAt(i).widget()
            if isinstance(widget, ResultCard):
                out.append(widget)
        return out

    def show_analysis(self, analysis, *, show_placeholder: bool = True) -> None:
        self.clear()
        items = analysis.matches or analysis.weak
        weak = not analysis.matches and bool(analysis.weak)
        if not items and show_placeholder and self._empty_hint:
            self._layout.insertWidget(
                0,
                label(self._empty_hint, size=13, color="TEXT_SOFT", wrap=True),
            )
        for i, match in enumerate(items):
            self._layout.insertWidget(i, ResultCard(match, rank=i, weak=weak))
        self.verticalScrollBar().setValue(0)