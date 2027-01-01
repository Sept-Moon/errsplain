"""零依赖的交互式终端浏览器（分页导航）。

只在用户显式指定 ``--interactive`` 且 stdin/stdout 都是真实终端时启动。
普通输出、管道与 JSON 输出不受影响。

页面结构：

    list  ──Enter──▶  detail ──Esc──▶ list
      │                   │
      └──D──▶ diagnosis ◀──┘

绘制（``render_frame``）与按键状态更新（``apply_key``）分离，
便于在没有真实 TTY 的 CI 中测试。
"""

from __future__ import annotations

import os
import shutil
import sys
from dataclasses import dataclass, field
from typing import Callable, Protocol, Sequence

from .diagnose import Finding
from .layout import NBSP, disp_width, protect_code, strip_note_prefix, truncate, wrap
from .matcher import Match

LIST, DETAIL, DIAGNOSIS, HELP = "list", "detail", "diagnosis", "help"
PAGES = (LIST, DETAIL, DIAGNOSIS, HELP)


class PaletteLike(Protocol):
    reset: str
    bold: str
    dim: str
    reverse: str
    red: str
    green: str
    yellow: str
    blue: str
    cyan: str
    muted: str
    danger: str
    ok: str
    warn: str
    info: str
    magenta: str
    bright: str
    accent_fg: str
    panel: str
    rule_bg: str

    def paint(self, text: str, color: str) -> str: ...


@dataclass
class BrowserState:
    """交互界面的全部可变状态。"""

    results: Sequence[Match]
    selected: int = 0
    page: str = LIST
    scroll: int = 0
    deep: bool = False
    findings: list[Finding] = field(default_factory=list)
    diagnosis_loaded: bool = False
    diagnosis_loading: bool = False
    # 这些结果是不是「一条都没认出来」时的弱候选：界面上要标明仅供参考。
    weak: bool = False

    @property
    def current(self) -> Match:
        if not self.results:
            raise ValueError("交互浏览器至少需要一条匹配结果")
        return self.results[self.selected]

    def go(self, page: str) -> None:
        """切换页面：换页一律回到顶部，避免沿用上一页的滚动位置。"""
        self.page = page
        self.scroll = 0


def _open_diagnosis(state: BrowserState) -> None:
    state.go(DIAGNOSIS)
    if not state.diagnosis_loaded:
        state.diagnosis_loading = True


def _move(state: BrowserState, step: int) -> None:
    count = len(state.results)
    if count <= 1:
        return
    state.selected = (state.selected + step) % count
    state.scroll = 0
    state.deep = False


def _scroll(state: BrowserState, delta: int) -> None:
    state.scroll = max(0, state.scroll + delta)


def apply_key(state: BrowserState, key: str) -> str:
    """更新状态；返回 ``quit`` 或空字符串，不接触真实终端。"""
    # raw 终端模式关闭了 ISIG，Ctrl+C 不再产生 SIGINT，而是作为 \x03 交给我们；
    # Windows 的 getwch 同样返回 \x03。所有页面都必须把它当成退出。
    if key in ("\x03", "ctrl+c", "ctrl-c", "\x04", "ctrl+d", "ctrl-d"):
        return "quit"
    if len(key) == 1:
        key = key.lower()

    if state.page == HELP:
        if key == "q":
            return "quit"
        if key in ("?", "enter", "esc", "h"):
            state.go(LIST)
        return ""

    if key == "?":
        state.go(HELP)
        return ""

    if state.page == LIST:
        if key in ("q", "esc"):
            return "quit"
        if key == "enter":
            state.go(DETAIL)
        elif key in ("d", "diagnosis"):
            _open_diagnosis(state)
        elif key in ("up", "left", "k"):
            _move(state, -1)
        elif key in ("down", "right", "j"):
            _move(state, 1)
        return ""

    if state.page == DETAIL:
        if key == "q":
            return "quit"
        if key in ("esc", "h", "backspace"):
            state.go(LIST)
        elif key == "enter":
            _move(state, 1)  # 详情页里 Enter = 看下一条
            if len(state.results) == 1:
                state.go(LIST)
        elif key in ("d", "diagnosis"):
            _open_diagnosis(state)
        elif key in ("e", "expand"):
            state.deep = not state.deep
            state.scroll = 0
        elif key == "left":
            _move(state, -1)
        elif key == "right":
            _move(state, 1)
        elif key in ("up", "k"):
            _scroll(state, -1)
        elif key in ("down", "j"):
            _scroll(state, 1)
        elif key == "pgup":
            _scroll(state, -10)
        elif key == "pgdn":
            _scroll(state, 10)
        elif key == "home":
            state.scroll = 0
        elif key == "end":
            state.scroll = 1_000_000
        return ""

    if state.page == DIAGNOSIS:
        if key == "q":
            return "quit"
        if key in ("esc", "d", "enter", "h", "backspace", "diagnosis"):
            state.go(LIST)
        elif key in ("up", "k"):
            _scroll(state, -1)
        elif key in ("down", "j"):
            _scroll(state, 1)
        elif key == "pgup":
            _scroll(state, -10)
        elif key == "pgdn":
            _scroll(state, 10)
        elif key == "home":
            state.scroll = 0
        elif key == "end":
            state.scroll = 1_000_000
        return ""

    return ""


def _pad(text: str, width: int) -> str:
    return text + " " * max(0, width - disp_width(text))


def _columns(left: str, right: str, width: int) -> str:
    """左右对齐的一行；空间不足时优先保留右侧状态。"""
    if disp_width(left) + disp_width(right) + 1 > width:
        left = truncate(left, max(1, width - disp_width(right) - 1))
    gap = max(1, width - disp_width(left) - disp_width(right))
    return left + " " * gap + right


def _row(text: str, width: int, p: PaletteLike | None = None) -> str:
    inner = width - 4
    if disp_width(text) > inner:
        text = truncate(text, inner)
    pipe = p.paint("│", p.muted) if p else "│"
    return pipe + " " + _pad(text, inner) + " " + pipe


def _separator(width: int, p: PaletteLike | None = None) -> str:
    line = "├" + "─" * (width - 2) + "┤"
    return p.paint(line, p.muted) if p else line


def _wrapped_item(
    lines: list[str], text: str, width: int, first: str, rest: str
) -> None:
    lines.extend(wrap(protect_code(text), width, first_prefix=first, sub_prefix=rest))


def _confidence_color(p: PaletteLike, confidence: str) -> str:
    if confidence == "高":
        return p.ok
    if confidence == "中":
        return p.warn
    return p.muted


# ---------------- 第 1 页：候选列表 ----------------

def _list_body(state: BrowserState, p: PaletteLike, width: int) -> list[str]:
    """候选之间留一行；选中项用整行浅底，而不是再多画一个框。"""
    lines: list[str] = [""]
    for index, match in enumerate(state.results):
        if index:
            lines.append("")
        selected = index == state.selected
        entry = match.entry
        right = _badge(entry.category.upper(), p.info, p.panel) + p.paint(
            f"  {match.confidence_score:.0%}", _confidence_color(p, match.confidence)
        )
        title = truncate(entry.title, max(12, width - 8 - disp_width(right)))
        marker = p.paint("▌", p.bold + p.accent_fg) if selected else " "
        title_text = p.paint(title, p.bold + p.bright) if selected else p.paint(title, p.muted)
        row = "  " + marker + " " + _columns(title_text, right, width - 6) + "  "
        lines.append(_background(row, p.panel) if selected else row)
    return lines


# ---------------- 第 2 页：单条详情 ----------------

def _background(text: str, color: str) -> str:
    """铺背景色，并在内层 reset 后补回背景，保证整行色块不断裂。"""
    if not color:
        return text
    return color + text.replace("\033[0m", "\033[0m" + color) + "\033[0m"


def _badge(text: str, foreground: str, background: str) -> str:
    """深色小标签：复制时只留下文字和空格，不带装饰符号。"""
    return _background(f" {text} ", background + foreground)


def _detail_body(state: BrowserState, p: PaletteLike, width: int) -> list[str]:
    """左栏标签、右栏内容；默认仍然一屏读完，E 才展开全部。"""
    entry = state.current.entry
    lines: list[str] = [""]
    text_width = max(24, width - 2)
    gutter = 8  # 两个外边距 + 四列标签 + 两个间隔

    meaning = entry.meaning
    if disp_width(meaning) > text_width * 3:
        meaning = truncate(meaning, text_width * 3 - 2)
    lines += _code_lines(
        wrap(
            meaning,
            text_width,
            first_prefix="  " + _badge("含义", p.info, p.panel) + "  ",
            sub_prefix=" " * gutter,
        ),
        p,
    )

    if state.deep and entry.causes:
        lines.append("")
        for index, cause in enumerate(entry.causes):
            label = _badge("原因", p.muted, p.panel) if index == 0 else "    "
            lines += _code_lines(
                _clamp(
                    cause,
                    text_width,
                    2,
                    first="  " + label + "  " + p.paint("·", p.muted) + " ",
                    rest=" " * (gutter + 2),
                ),
                p,
            )

    if entry.fixes:
        fixes = entry.fixes if state.deep else entry.fixes[:3]
        lines.append("")
        for index, fix in enumerate(fixes, 1):
            label = _badge("修复", p.ok, p.panel) if index == 1 else "    "
            number = p.paint(f"{index:02}", p.bold + p.ok)
            first = "  " + label + "  " + number + "  "
            lines += _code_lines(
                _clamp(fix, text_width, 2, first=first, rest=" " * (gutter + 4)),
                p,
            )
        hidden = len(entry.fixes) - len(fixes)
        if hidden > 0:
            lines.append(" " * (gutter + 4) + p.paint(f"+{hidden} 条 · E 展开", p.muted))

    cmds = entry.runnable_commands()
    if cmds:
        lines.append("")
        for index, cmd in enumerate(cmds):
            标签 = _badge("命令", p.info, p.panel) if index == 0 else "    "
            lines.append("  " + 标签 + "  " + cmd)

    if entry.note:
        lines.append("")
        lines += _code_lines(
            _clamp(
                strip_note_prefix(entry.note),
                text_width,
                2,
                first="  " + _badge("注意", p.warn, p.panel) + "  ",
                rest=" " * gutter,
            ),
            p,
        )
    return lines


def _detail_meta(state: BrowserState, p: PaletteLike) -> str:
    match = state.current
    return (
        _badge(match.entry.category.upper(), p.info, p.panel)
        + p.paint(f"  {match.confidence_score:.0%}", _confidence_color(p, match.confidence))
    )


# ---------------- 第 3 页：现场诊断 ----------------

_LEAD_SYMBOLS = "❌⚠✅⛔🔴🟡🟢❗❓✔✖×✓⚠️ "
_SENTENCE_ENDS = "。！？；"


def _one_line(text: str, width: int) -> str:
    """压成一行：优先在句号处收尾，实在不行才按宽度截断。

    直接按宽度切会把一句话切在半截（“…是最稳的习”），读起来更累。
    诊断结果的值里常带换行（路径 + 版本各占一行），必须先拍平成空格，
    否则内嵌的 \\n 会把补了空格的整行撑破、边框错位。
    """
    text = " ".join(text.split())
    if disp_width(text) <= width:
        return text
    cut = -1
    for mark in _SENTENCE_ENDS:
        pos = text.find(mark)
        if pos != -1 and (cut == -1 or pos < cut):
            cut = pos
    if cut != -1 and disp_width(text[: cut + 1]) <= width:
        return text[: cut + 1]
    return truncate(text, width)


def _clamp(
    text: str, width: int, max_lines: int, first: str = "  ", rest: str = "  "
) -> list[str]:
    """按宽度折行，但最多给 max_lines 行；超出时在最后一行收尾。

    宁可多给一行，也不要把一条命令切在半个参数上——那样的截断读不懂。
    """
    lines = wrap(protect_code(text), width, first_prefix=first, sub_prefix=rest)
    if len(lines) <= max_lines:
        return lines
    kept = lines[:max_lines]
    kept[-1] = truncate(kept[-1], max(8, width - 1))
    return kept


def _inline_code(line: str, p: PaletteLike) -> str:
    """把词条里的 `code` 渲染成深色行内代码块，宽度和原标记保持一致。"""
    line = line.replace(NBSP, " ")
    if "`" not in line:
        return line
    if not p.panel:
        return line.replace("`", "")
    parts = line.split("`")
    if len(parts) % 2 == 0:  # 奇数个反引号：这段命令被折行劈开了，去掉标记别漏出来
        return line.replace("`", "")
    rendered = parts[0]
    for index, part in enumerate(parts[1:], 1):
        rendered += _background(" " + part + " ", p.panel + p.info) if index % 2 else part
    return rendered


def _code_lines(lines: list[str], p: PaletteLike) -> list[str]:
    return [_inline_code(line, p) for line in lines]


def _plain_value(text: str) -> str:
    """诊断结果里自带 ❌ / ⚠️ 这类符号；界面上已经有 ✓×• 图标，重复了就去掉。"""
    return text.lstrip(_LEAD_SYMBOLS).strip()


def _diagnosis_body(state: BrowserState, p: PaletteLike, width: int) -> list[str]:
    if state.diagnosis_loading:
        return [
            "",
            "  " + _badge("检查中", p.info, p.panel) + p.paint("  正在读取本机环境…", p.info),
            "",
            p.paint("  所有检查均为只读；慢 DNS 或外部命令会在超时后跳过。", p.muted),
        ]
    if not state.findings:
        return [
            "",
            "  " + _badge("诊断", p.accent_fg, p.panel),
            "",
            p.paint("  没有从这段报错中识别出可检查的模块、端口、路径或命令。", p.muted),
        ]

    lines: list[str] = [""]
    for finding in state.findings:
        if finding.ok is True:
            icon, color = "✓", p.ok
        elif finding.ok is False:
            icon, color = "×", p.danger
        else:
            icon, color = "•", p.warn
        if len(lines) > 1:
            lines.append("")
        # 一条检查压成两行：标题一行、结论一行，长值截断——诊断页是速览，不是日志
        lines.append(
            "  " + p.paint(f"{icon} ", color) + _one_line(finding.title, width - 4)
        )
        lines.append("    " + p.paint(_one_line(_plain_value(finding.value), width - 4), p.muted))
        if finding.hint:
            hint = _one_line(_plain_value(finding.hint), width - 6)
            # “安装它：python -m pip install …”里的命令也用行内代码块，
            # 但只有冒号后全是 ASCII 时才认定它是命令，避免误伤中文提示。
            if "：" in hint:
                lead, command = hint.split("：", 1)
                if command.strip() and all(ord(char) < 128 for char in command):
                    hint = f"{lead}：`{command.strip()}`"
            lines.append("    " + p.paint("→ ", p.ok) + _inline_code(hint, p))
    return lines


# ---------------- 第 4 页：帮助 ----------------

def _help_body(p: PaletteLike) -> list[str]:
    rows = [
        ("↑ / ↓", "列表页选择候选；正文页滚动"),
        ("← / →", "详情页直接看上一条 / 下一条"),
        ("Enter", "列表页进入详情"),
        ("Esc", "详情页、诊断页返回列表；列表页直接退出"),
        ("E", "详情页展开全部原因和剩余步骤"),
        ("D", "从任意页面跳到现场诊断，再按 D 或 Esc 回来"),
        ("PgUp / PgDn", "整屏滚动正文"),
        ("Home / End", "跳到正文开头 / 末尾"),
        ("?", "打开 / 关闭这份帮助"),
        ("Q", "退出交互界面"),
    ]
    lines = ["", "  " + _badge("页面与按键", p.info, p.panel), ""]
    for key, description in rows:
        lines.append("  " + p.paint(_pad(key, 14), p.bold + p.ok) + p.paint(description, p.muted))
    lines += ["", "  " + _badge("页面", p.info, p.panel), ""]
    lines.append(p.paint("  列表  → Enter →  详情  → Esc →  列表；任意页按 D 进诊断", p.muted))
    return lines


def _keycap(label: str, p: PaletteLike) -> str:
    if not p.rule_bg:
        return f"[{label}]"
    return _background(p.paint(f" {label} ", p.bold + p.bright), p.rule_bg)


def _actions(items: list[tuple[str, str]], p: PaletteLike) -> str:
    return "   ".join(_keycap(key, p) + p.paint(" " + text, p.muted) for key, text in items)


_PAGE_ACTIONS = {
    LIST: [("↑↓", "选择"), ("Enter", "详情"), ("D", "诊断"), ("?", "帮助"), ("Q", "退出")],
    DETAIL: [("Esc", "返回"), ("E", "全部"), ("←→", "切换"), ("?", "帮助"), ("Q", "退出")],
    DIAGNOSIS: [("Esc", "返回"), ("↑↓", "滚动"), ("?", "帮助"), ("Q", "退出")],
    HELP: [("Esc", "返回"), ("Q", "退出")],
}


def render_frame(
    state: BrowserState,
    p: PaletteLike,
    *,
    width: int = 100,
    height: int = 30,
) -> str:
    """无外框的编辑器式布局；背景色块只由空格构成，复制不带装饰字符。"""
    width = max(40, width)
    height = max(10, height)
    inner = width - 4
    entry = state.current.entry

    brand = (
        p.paint("● ", p.accent_fg)
        + p.paint("ERRSPLAIN", p.bold + p.accent_fg)
        + p.paint("  /  报错导航", p.muted)
    )
    page_no = PAGES.index(state.page) + 1 if state.page in PAGES else 1
    # 帮助页是随时可开的附加页，不占页码，否则会显示成 04 / 03
    position = (
        p.paint("帮助", p.muted)
        if state.page == HELP
        else p.paint(f"{page_no:02} / {len(PAGES) - 1:02}", p.muted)
    )
    header = ["  " + _columns(brand, position, inner)]
    header.append("  " + p.paint("─" * inner, p.muted))

    if state.page == DETAIL:
        right = _detail_meta(state, p)
        left = p.paint(
            truncate(entry.title, max(12, inner - disp_width(right) - 1)),
            p.bold + p.bright,
        )
    elif state.page == LIST:
        if state.weak:
            # 没命中时进来的是「最接近的几条」，标题必须说清这不是结论。
            left = p.paint("没认出这条 · 最接近的几条（仅供参考）", p.bold + p.warn)
        else:
            left = p.paint("候选列表", p.bold + p.info)
        right = p.paint(f"{len(state.results)} 条", p.muted)
    elif state.page == DIAGNOSIS:
        left = p.paint("现场诊断", p.bold + p.accent_fg)
        right = _badge("只读", p.muted, p.panel)
    else:
        left = p.paint("键盘帮助", p.bold + p.warn)
        right = ""
    header.append("  " + _columns(left, right, inner))

    if state.page == DETAIL:
        body = _detail_body(state, p, inner)
    elif state.page == DIAGNOSIS:
        body = _diagnosis_body(state, p, inner)
    elif state.page == HELP:
        body = _help_body(p)
    else:
        body = _list_body(state, p, inner)

    body_height = max(1, height - len(header) - 2)
    max_scroll = max(0, len(body) - body_height)
    state.scroll = max(0, min(state.scroll, max_scroll))
    start = state.scroll
    visible = body[start : start + body_height]
    visible += [""] * (body_height - len(visible))
    frame = header + [truncate(line, width) for line in visible]

    actions = _actions(_PAGE_ACTIONS[state.page], p)
    scroll_text = p.paint(
        f"{start + 1}-{min(start + body_height, len(body))}/{len(body)}" if max_scroll else "",
        p.muted,
    )
    frame.append("  " + p.paint("─" * inner, p.muted))
    frame.append("  " + truncate(_columns(actions, scroll_text, inner), inner))
    return "\n".join(frame)


class Keyboard:
    """Windows / POSIX 非阻塞语义一致的按键读取器。"""

    def __init__(self) -> None:
        self._fd: int | None = None
        self._old_attrs = None

    def __enter__(self) -> "Keyboard":
        if os.name != "nt":
            import termios
            import tty

            self._fd = sys.stdin.fileno()
            self._old_attrs = termios.tcgetattr(self._fd)  # type: ignore[attr-defined]
            tty.setraw(self._fd)  # type: ignore[attr-defined]
        return self

    def __exit__(self, exc_type, exc, traceback) -> None:
        if self._fd is not None and self._old_attrs is not None:
            import termios

            termios.tcsetattr(self._fd, termios.TCSADRAIN, self._old_attrs)

    def read(self) -> str:
        if os.name == "nt":
            return self._read_windows()
        return self._read_posix()

    @staticmethod
    def _read_windows() -> str:
        import msvcrt

        char = msvcrt.getwch()
        if char in ("\x00", "\xe0"):
            code = msvcrt.getwch()
            return {
                "H": "up",
                "P": "down",
                "K": "left",
                "M": "right",
                "I": "pgup",
                "Q": "pgdn",
                "G": "home",
                "O": "end",
            }.get(code, "")
        if char in ("\r", "\n"):
            return "enter"
        if char == "\x03":
            return "ctrl+c"
        if char == "\x04":
            return "ctrl+d"
        if char == "\x1b":
            return "esc"
        if char == "\t":
            return "tab"
        return char

    def _read_posix(self) -> str:
        import select

        assert self._fd is not None
        char = os.read(self._fd, 1).decode("utf-8", errors="ignore")
        if char in ("", "\x04"):
            return "ctrl+d"
        if char == "\x03":
            return "ctrl+c"
        if char in ("\r", "\n"):
            return "enter"
        if char == "\t":
            return "tab"
        if char != "\x1b":
            return char
        if not select.select([self._fd], [], [], 0.04)[0]:
            return "esc"
        second = os.read(self._fd, 1).decode("ascii", errors="ignore")
        if second != "[":
            return "esc"
        third = os.read(self._fd, 1).decode("ascii", errors="ignore")
        simple = {"A": "up", "B": "down", "C": "right", "D": "left", "H": "home", "F": "end"}
        if third in simple:
            return simple[third]
        if third in ("1", "4", "5", "6"):
            final = os.read(self._fd, 1).decode("ascii", errors="ignore")
            if final == "~":
                return {"1": "home", "4": "end", "5": "pgup", "6": "pgdn"}[third]
        return "esc"


def run_interactive(
    query: str,
    results: Sequence[Match],
    p: PaletteLike,
    *,
    diagnosis_loader: Callable[[str], list[Finding]],
    show_diagnosis: bool = False,
    expanded: bool = False,
    weak: bool = False,
) -> int:
    """运行交互界面；非真实终端明确拒绝，避免污染管道输出。

    ``expanded`` 现在只影响进入时停在列表页还是详情页——详情页本身就是完整卡片。
    ``weak`` 标记这些结果是没命中时的弱候选，列表页标题会写明仅供参考。
    """
    if not sys.stdin.isatty() or not sys.stdout.isatty():
        print(
            "交互模式需要真实终端；脚本或管道请使用普通输出或 --json。",
            file=sys.stderr,
        )
        return 2

    state = BrowserState(
        results=results,
        page=DIAGNOSIS if show_diagnosis else LIST,
        weak=weak,
    )
    if show_diagnosis:
        state.diagnosis_loading = True
    elif expanded:
        state.page = DETAIL

    size = shutil.get_terminal_size(fallback=(100, 30))
    card_width = max(40, min(size.columns, 110))
    margin = max(0, (size.columns - card_width) // 2)
    prefix = " " * margin

    def draw() -> None:
        current_size = shutil.get_terminal_size(fallback=(size.columns, size.lines))
        nonlocal card_width, margin, prefix
        card_width = max(40, min(current_size.columns, 110))
        margin = max(0, (current_size.columns - card_width) // 2)
        prefix = " " * margin
        frame = render_frame(state, p, width=card_width, height=current_size.lines)
        body = "\n".join(prefix + line for line in frame.splitlines())
        sys.stdout.write("\033[H\033[2J" + body)
        sys.stdout.flush()

    try:
        with Keyboard() as keyboard:
            sys.stdout.write("\033[?1049h\033[?25l")
            try:
                while True:
                    draw()
                    if state.diagnosis_loading:
                        try:
                            state.findings = list(diagnosis_loader(query))
                        except Exception:
                            state.findings = []
                        state.diagnosis_loading = False
                        state.diagnosis_loaded = True
                        continue
                    if apply_key(state, keyboard.read()) == "quit":
                        break
            finally:
                sys.stdout.write("\033[0m\033[?25h\033[?1049l")
                sys.stdout.flush()
    except KeyboardInterrupt:
        return 130
    return 0