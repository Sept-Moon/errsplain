"""命令行界面。"""

from __future__ import annotations

import argparse
import io
import math
import os
import re
import shutil
import sys
from collections.abc import Sequence
from typing import cast

from . import __version__
from .context import detect_stack
from .database import DatasetError, categories, load_entries_with_overrides
from .layout import NBSP, disp_width, protect_code, strip_note_prefix, truncate, wrap
from .matcher import Match, match, pick_best_line, suggest


def get_text(*args, **kwargs):
    """延迟加载剪贴板模块：只有真的要读剪贴板时才 import 它，省启动开销。"""
    from .clipboard import get_text as _get_text
    return _get_text(*args, **kwargs)


class Palette:
    """ANSI 颜色；在无颜色环境下降级为空串。"""

    def __init__(self, enabled: bool) -> None:
        if enabled:
            self.reset = "\033[0m"
            self.bold = "\033[1m"
            self.dim = "\033[2m"
            self.reverse = "\033[7m"
            self.red = "\033[31m"
            self.green = "\033[32m"
            self.yellow = "\033[33m"
            self.blue = "\033[34m"
            self.magenta = "\033[35m"
            self.cyan = "\033[36m"
            self.bright = "\033[97m"
            # 面板风用：整块底色、左侧强调条、徽章
            self.panel = "\033[48;5;235m"
            self.rule_bg = "\033[48;5;240m"
            self.accent = "\033[48;5;33m"
            self.on_accent = "\033[38;5;16m"
            self.bar = "\033[100m \033[0m"
            # 克莱德风用：暖橙点缀 + 左侧细轨，正文不填底色
            self.accent_fg = "\033[38;5;173m"
            self.mark = "\033[48;5;173m"
            self.rail_bg = "\033[48;5;173m"
            # 可读性优先的一组：不用 SGR 2（dim 在多数深色终端里等于看不见）
            self.muted = "\033[38;5;245m"
            self.danger = "\033[38;5;203m"
            self.ok = "\033[38;5;114m"
            self.warn = "\033[38;5;222m"
            self.info = "\033[38;5;81m"
        else:
            self.reset = self.bold = self.dim = self.reverse = ""
            self.red = self.green = self.yellow = self.blue = self.cyan = ""
            self.magenta = self.bright = ""
            self.panel = self.accent = self.on_accent = ""
            self.rule_bg = ""
            self.accent_fg = self.mark = self.rail_bg = ""
            self.muted = self.danger = self.ok = self.warn = self.info = ""
            self.bar = ""
        self.enabled = enabled

    def paint(self, text: str, color: str) -> str:
        return f"{color}{text}{self.reset}" if color else text

    def badge(self, text: str) -> str:
        """小徽章：蓝底深字。没有颜色时退化成 [text]，信息不丢。"""
        if not self.enabled:
            return f"[{text}]"
        return f"{self.accent}{self.on_accent} {text} {self.reset}"


def _term_width() -> int:
    """终端宽度；过窄时保底，避免排版炸裂。"""
    try:
        cols = int(shutil.get_terminal_size(fallback=(100, 24)).columns or 100)
    except (OSError, ValueError, TypeError):
        cols = 100
    return max(cols, 46)


_ANSI_RE = re.compile(r"\x1b\[[0-9;]*m")


def _vw(text: str) -> int:
    """去掉 ANSI 转义后的显示宽度。"""
    return disp_width(_ANSI_RE.sub("", text))


def _code_style(line: str, p: "Palette | None") -> str:
    """把词条里的 `命令` 渲染成行内代码块。

    宽度不变（左右各补一个空格），复制出去只是空格；行内代码恰好被折行
    切开时（本行反引号是奇数个）直接去掉标记，别让反引号漏在正文里。
    """
    line = line.replace(NBSP, " ")
    if "`" not in line:
        return line
    if p is None or not p.enabled or line.count("`") % 2:
        return line.replace("`", "")
    parts = line.split("`")
    out = [parts[0]]
    for index, part in enumerate(parts[1:], 1):
        out.append(f"{p.panel}{p.info} {part} {p.reset}" if index % 2 else part)
    return "".join(out)


def _text_block(
    label: str, text: str, p: "Palette | None", color: str, width: int, pre: str = ""
) -> list[str]:
    """「标签  正文」块：续行与正文对齐（悬挂缩进），按宽度折行。"""
    lead = pre + " " * disp_width(label) + "  "
    wrapped = wrap(protect_code(text), max(12, width - disp_width(lead)))
    first = p.paint(label, color) if p is not None else label
    lines = [pre + first + "  " + _code_style(wrapped[0], p)]
    lines += [" " * disp_width(lead) + _code_style(ln, p) for ln in wrapped[1:]]
    return lines


def _item_list(
    items: Sequence[str], width: int, pre: str = "  ", color: str = "", p: Palette | None = None
) -> list[str]:
    """编号列表：续行与正文对齐。"""
    out: list[str] = []
    for i, item in enumerate(items, 1):
        prefix = f"{i}. "
        wrapped = wrap(protect_code(item), max(12, width - len(pre) - len(prefix)))
        out.append(pre + p_text(prefix, color) + _code_style(wrapped[0], p))
        out += [pre + " " * len(prefix) + _code_style(ln, p) for ln in wrapped[1:]]
    return out


def _command_lines(cmds: Sequence[str], pre: str = "  ") -> list[str]:
    """命令正文：一条一行，不折行、不加反引号——复制出去就是命令本身。

    折行会把一条命令切成两段，复制出去就跑不通了；宁可让终端自己软折行。
    """
    return [pre + cmd for cmd in cmds]


def _rule(p: Palette, width: int, pre: str = "  ") -> str | None:
    """横向分隔条。

    不用 `─` 这类制表符：复制输出时它们会变成一串怪字符。
    改成「背景色的空格」——终端里是一条实心细线，复制走只是空格。
    没有颜色时干脆不画，靠空行分隔。
    """
    if not p.enabled:
        return None
    return pre + p.paint(" " * max(8, width), p.rule_bg)


def p_text(text: str, color: str) -> str:
    """给片段上色（color 为空时原样返回，省得每处都判断）。"""
    return f"{color}{text}\033[0m" if color else text


# 置信度用点心表示，比 55% / 44% 这种数字好读——没人会去比两个百分数。
_CONFIDENCE_DOTS = {"高": "●●●", "中": "●●○", "低": "●○○"}

STYLES = ("a", "b", "c", "d")


def _note_text(note: str) -> str:
    """兼容旧调用：实现已挪到 layout，静态输出和交互界面共用一份。"""
    return strip_note_prefix(note)


def _head_title(m: Match, index: int | None) -> str:
    return f"{index}. {m.entry.title}" if index is not None else m.entry.title


def _meta_dots(m: Match) -> str:
    return _CONFIDENCE_DOTS.get(m.confidence, "")


def _extra_hint(total: int, shown: int, full: bool) -> str | None:
    if full or total <= shown:
        return None
    return f"另有 {total - shown} 条（--full）"


def _footer_hint(p: Palette, *, diagnosed: bool) -> str:
    """静态输出末尾的一行去处提示：让人知道还能翻页看、还能现场诊断。"""
    bits = ['逐页查看：es -i "报错"']
    if not diagnosed:
        bits.append("现场诊断：加 --diagnose")
    return "  " + p.paint("  ·  ".join(bits), p.muted)


# ---------------- 方案 A：gh 官方风 ----------------
# 层级只靠字重和缩进，不画任何框线（gh 的设计规范就是这么定的）。
def _render_a(m: Match, p: Palette, *, index, full: bool, show_meta: bool) -> str:
    e = m.entry
    W = _term_width()
    lines = [p.paint(_head_title(m, index), p.bold + p.red)]
    if show_meta:
        bits = [e.category]
        if e.patterns:
            bits.append(truncate(e.headline_pattern(), max(16, W - 32)))
        bits.append(_meta_dots(m))
        lines.append(p.paint("  " + "   ".join(b for b in bits if b), p.dim))
    lines.append("")
    lines += _text_block("意思", e.meaning, p, p.bold + p.blue, W, pre="  ")
    if full and e.causes:
        lines.append("")
        lines.append(p.paint("原因", p.bold + p.magenta))
        lines += _item_list(e.causes, W, p=p)
    if e.fixes:
        shown = e.fixes if full else e.fixes[:3]
        lines.append("")
        lines.append(p.paint("修法", p.bold + p.green))
        lines += _item_list(shown, W, color=p.bold + p.green, p=p)
        extra = _extra_hint(len(e.fixes), len(shown), full)
        if extra:
            lines.append(p.paint("  " + extra, p.dim))
    cmds = e.runnable_commands()
    if cmds:
        lines.append("")
        lines.append(p.paint("命令", p.bold + p.cyan))
        lines += _command_lines(cmds, pre="  ")
    if e.note:
        lines.append("")
        lines += _text_block("提示", _note_text(e.note), p, p.bold + p.yellow, W)
    return "\n".join(lines)


# ---------------- 方案 B：编辑器风（默认） ----------------
# 和交互界面同一套语言：细分隔线、左栏标签、编号步骤，不画外框、不铺整块底色。
def _columns(left: str, right: str, width: int) -> str:
    """左右对齐的一行；空间不足时优先保住右侧状态。"""
    if disp_width(left) + disp_width(right) + 1 > width:
        left = truncate(left, max(1, width - disp_width(right) - 1))
    gap = max(1, width - disp_width(left) - disp_width(right))
    return left + " " * gap + right


def _chip(text: str, p: Palette, color: str) -> str:
    """左栏小标签：深底彩字；没有颜色时退化成等宽的两个空格夹住。"""
    if not p.enabled:
        return f" {text} "
    return f"{p.panel}{color} {text} {p.reset}"


_CHIP_COLS = 6  # 「 含义 」的显示宽度，左栏对齐全靠它
_GUTTER = 2 + _CHIP_COLS + 2  # 左边距 + 标签 + 间隔


def _render_b(m: Match, p: Palette, *, index, full: bool, show_meta: bool) -> str:
    e = m.entry
    W = _term_width()
    inner = max(30, W - 4)
    pad = "  "
    lines: list[str] = []

    brand = (
        p.paint("● ", p.accent_fg)
        + p.paint("ERRSPLAIN", p.bold + p.accent_fg)
        + p.paint("  /  报错导航", p.muted)
    )
    lines.append(pad + brand)
    # 没有颜色时这条线只剩一串 ─，复制出去是乱字符，干脆不画
    if p.enabled:
        lines.append(pad + p.paint("─" * inner, p.muted))

    meta = _chip(e.category.upper(), p, p.info) if show_meta else ""
    lines.append(pad + _columns(p.paint(_head_title(m, index), p.bold + p.bright), meta, inner))
    if show_meta and e.patterns:
        tail = p.paint("   " + _meta_dots(m), p.muted)
        lines.append(pad + p.paint(truncate(e.headline_pattern(), inner - 8), p.muted) + tail)

    def block(label: str, color: str, text: str) -> list[str]:
        head = pad + _chip(label, p, color) + "  "
        return [
            _code_style(line, p)
            for line in wrap(protect_code(text), inner, first_prefix=head, sub_prefix=" " * _GUTTER)
        ]

    lines.append("")
    lines += block("含义", p.info, e.meaning)

    if full and e.causes:
        lines.append("")
        for i, cause in enumerate(e.causes):
            label = _chip("原因", p, p.muted) if i == 0 else " " * _CHIP_COLS
            lines += [
                _code_style(line, p)
                for line in wrap(
                    protect_code(cause),
                    inner,
                    first_prefix=pad + label + "  " + p.paint("·", p.muted) + " ",
                    sub_prefix=" " * (_GUTTER + 2),
                )
            ]

    if e.fixes:
        fixes = e.fixes if full else e.fixes[:3]
        lines.append("")
        for i, fix in enumerate(fixes, 1):
            label = _chip("修复", p, p.ok) if i == 1 else " " * _CHIP_COLS
            number = p.paint(f"{i:02}", p.bold + p.ok)
            lines += [
                _code_style(line, p)
                for line in wrap(
                    protect_code(fix),
                    inner,
                    first_prefix=pad + label + "  " + number + "  ",
                    sub_prefix=" " * (_GUTTER + 4),
                )
            ]
        hidden = len(e.fixes) - len(fixes)
        if hidden > 0:
            lines.append(" " * (_GUTTER + 4) + p.paint(f"+{hidden} 条 · --full 展开", p.muted))

    cmds = e.runnable_commands()
    if cmds:
        lines.append("")
        for i, cmd in enumerate(cmds):
            标签 = _chip("命令", p, p.info) if i == 0 else " " * _CHIP_COLS
            lines.append(pad + 标签 + "  " + cmd)

    if e.note:
        lines.append("")
        lines += block("注意", p.warn, _note_text(e.note))
    return "\n".join(lines)


# ---------------- 方案 C：徽章风 ----------------
def _render_c(m: Match, p: Palette, *, index, full: bool, show_meta: bool) -> str:
    e = m.entry
    W = _term_width()
    lines = []
    head = p.paint("▌ ", p.bold + p.red) + p.paint(_head_title(m, index), p.bold + p.bright)
    if show_meta:
        head += "  " + p.badge(e.category) + " " + p.paint(_meta_dots(m), p.dim)
    lines.append(head)
    if show_meta and e.patterns:
        lines.append(p.paint("  " + truncate(e.headline_pattern(), W - 8), p.dim))
    lines.append("")
    lines += _text_block("▸ 意思", e.meaning, p, p.bold + p.blue, W)
    if full and e.causes:
        lines.append("")
        lines.append(p.paint("▸ 原因", p.bold + p.magenta))
        lines += _item_list(e.causes, W, pre="   ", p=p)
    if e.fixes:
        shown = e.fixes if full else e.fixes[:3]
        lines.append("")
        lines.append(p.paint("▸ 修法", p.bold + p.green))
        lines += _item_list(shown, W, pre="   ", color=p.green, p=p)
        extra = _extra_hint(len(e.fixes), len(shown), full)
        if extra:
            lines.append(p.paint("   " + extra, p.dim))
    cmds = e.runnable_commands()
    if cmds:
        lines.append("")
        lines.append(p.paint("▸ 命令", p.bold + p.cyan))
        lines += _command_lines(cmds, pre="   ")
    if e.note:
        lines.append("")
        lines += _text_block("▸ 提示", _note_text(e.note), p, p.bold + p.yellow, W)
    return "\n".join(lines)


# ---------------- 方案 D：暖橙细轨风 ----------------
# 参考 Claude Code 的终端：正文不填底色，靠一条细轨划出归属，
# 暖橙只出现在“标记点”和区块标签上，其余信息一律退到灰。
def _render_d(m: Match, p: Palette, *, index, full: bool, show_meta: bool) -> str:
    e = m.entry
    W = _term_width()
    inner = max(24, W - 4)
    lines: list[str] = []

    # 左侧细轨已经标明“这一块属于谁”，标题就不再额外加标记点
    head = p.paint(_head_title(m, index), p.bold + p.bright)
    lines.append(head)
    if show_meta:
        bits = [e.category]
        if e.patterns:
            bits.append(truncate(e.headline_pattern(), max(16, inner - 26)))
        bits.append(_meta_dots(m))
        lines.append(p.paint("  " + " · ".join(b for b in bits if b), p.dim))
    lines.append("")
    lines += _text_block("意思", e.meaning, p, p.bold + p.accent_fg, inner, pre="  ")
    if full and e.causes:
        lines.append("")
        lines.append(p.paint("  原因", p.bold + p.accent_fg))
        lines += _item_list(e.causes, inner, pre="    ", p=p)
    if e.fixes:
        shown = e.fixes if full else e.fixes[:3]
        lines.append("")
        lines.append(p.paint("  修法", p.bold + p.accent_fg))
        lines += _item_list(shown, inner, pre="    ", color=p.dim, p=p)
        extra = _extra_hint(len(e.fixes), len(shown), full)
        if extra:
            lines.append(p.paint("    " + extra, p.dim))
    cmds = e.runnable_commands()
    if cmds:
        lines.append("")
        lines.append(p.paint("  命令", p.bold + p.accent_fg))
        lines += _command_lines(cmds, pre="    ")
    if e.note:
        lines.append("")
        lines += _text_block("提示", _note_text(e.note), p, p.bold + p.accent_fg, inner, pre="  ")
    return "\n".join(_railize(lines, p))


def _railize(lines: list[str], p: Palette) -> list[str]:
    """左侧细轨：一格背景色空格 + 一个空格。

    背景色只铺在轨道那一格上，正文保持终端原底色——所以要先用 reset 把
    底色截断，不能让它顺着行尾的空格铺满一整行。
    """
    if not p.enabled:
        return ["  " + ln for ln in lines]
    return [p.rail_bg + " " + p.reset + " " + ln for ln in lines]


_RENDERERS = {"a": _render_a, "b": _render_b, "c": _render_c, "d": _render_d}


def _render_match(
    m: Match,
    p: Palette,
    *,
    index: int | None = None,
    full: bool = False,
    show_meta: bool = True,
    style: str = "b",
) -> str:
    """渲染一条解释。四种版式见 `--style`，默认编辑器风。"""
    return _RENDERERS.get(style, _render_b)(m, p, index=index, full=full, show_meta=show_meta)


def _render_collapsed(rest: list[Match], p: Palette, start: int = 2, style: str = "b") -> str:
    """其余候选折成单行：标题够看就行，想看细节用 --full。"""
    width = _term_width()
    row = min(width, 76)
    rows: list[str] = []
    for i, m in enumerate(rest, start):
        dots = _meta_dots(m)
        room = row - 6 - disp_width(dots) - len(str(i))
        title = truncate(m.entry.title, max(12, room))
        cat = m.entry.category
        pad = " " * max(2, row - 6 - disp_width(title) - disp_width(cat) - disp_width(dots) - len(str(i)) + 2)
        if style == "c":
            rows.append(f" {p.badge(str(i))} {title}{pad}{p.paint(cat + ' ' + dots, p.dim)}")
        elif style == "d":
            rows.append(f"  {p.paint(str(i), p.dim)}  {title}{pad}{p.paint(cat + '  ' + dots, p.dim)}")
        else:
            rows.append(f"  {i}  {title}{pad}{p.paint(cat + '  ' + dots, p.dim)}")

    if style == "a":
        head = p.paint(f"另外 {len(rest)} 条", p.bold) + p.paint("   --full 展开", p.dim)
        return "\n".join([head] + rows)
    if style == "d":
        head = "   " + p.paint(f"另外 {len(rest)} 条", p.dim) + p.paint(" · --full 展开", p.dim)
        return "\n".join([head] + rows)
    if style == "c":
        head = p.paint(f" 另外 {len(rest)} 条  ", p.bold) + p.paint("--full 展开", p.dim)
        sep = _rule(p, min(width - 4, 56), pre=" ")
        return "\n".join(([sep] if sep else []) + [head] + rows)
    head = "  " + p.paint(f"另外 {len(rest)} 条", p.bold) + p.paint("   --full 展开", p.dim)
    sep = _rule(p, min(width - 8, 52))
    return "\n".join(([sep] if sep else []) + [head] + rows)


def _render_no_match(p: Palette, suggestions: Sequence[Match] = ()) -> str:
    """一条都没认出来时的兜底文案。

    先给「最接近的几条」弱候选，再给改法建议：用户常常只是报错贴得太碎，
    看到弱候选就能自己判断是差一点还是真没收录，比直接一句「没找到」有用。
    弱候选必须标明仅供参考，免得被当成结论。
    """
    lines = [p.paint("  没找到匹配的词条。", p.bold + p.red)]
    if suggestions:
        width = min(_term_width(), 76)
        lines.append("")
        lines.append(p.paint("  最接近的几条（仅供参考，不保证正确）：", p.muted))
        for m in suggestions:
            dots = _meta_dots(m)
            head = f"{m.score:.2f}  {m.entry.id}  {m.entry.category}  "
            room = max(12, width - 4 - disp_width(head) - disp_width(dots) - 2)
            title = truncate(m.entry.title, room)
            lines.append(
                "    " + p.paint(f"{m.score:.2f}", p.dim) + "  "
                + p.paint(m.entry.id, p.cyan) + "  "
                + title + "  " + p.paint(m.entry.category + " " + dots, p.dim)
            )
        lines.append(p.paint("  若某条看着像，把它对应的完整报错原文贴进来再试。", p.dim))
    lines.extend(
        [
            "",
            "  可以试试：",
            "    · 只贴报错的关键那一行（去掉路径、时间戳等噪声）",
            "    · 用 --list 看看目前收录了哪些报错",
            "    · 这个报错值得收录？欢迎按 CONTRIBUTING.md 提一个词条 PR",
            "      https://github.com/Sept-Moon/errsplain",
        ]
    )
    return "\n".join(lines)


def _to_dict(m: Match) -> dict:
    e = m.entry
    return {
        "id": e.id,
        "category": e.category,
        "title": e.title,
        "confidence": m.confidence,
        "confidence_score": round(m.confidence_score, 3),
        "score": round(m.score, 3),
        "reasons": list(m.reasons),
        "meaning": e.meaning,
        "causes": list(e.causes),
        "fixes": list(e.fixes),
        "commands": list(e.runnable_commands()),
        "tags": list(e.tags),
        "note": e.note,
    }


def _read_query(args: argparse.Namespace) -> str:
    parts: list[str] = []
    if args.error:
        parts.append(" ".join(args.error))
    if args.clip:
        parts.append(get_text())
    if args.file:
        if args.file == "-":
            # 常见 Unix 约定：--file - 表示从标准输入读
            parts.append(sys.stdin.read())
        else:
            from .textio import read_report_file
            parts.append(read_report_file(args.file))
    if args.stdin:
        parts.append(sys.stdin.read())
    text = "\n".join(parts).strip()
    if text:
        return text
    # 管道 / 重定向 / hook：没给显式输入时回退读 stdin，而不是直接报用法。
    # 只有真实终端裸跑才去读剪贴板，避免在终端里停在 stdin 上等粘贴、看起来像卡死。
    if not sys.stdin.isatty():
        return sys.stdin.read().strip()
    try:
        return get_text().strip()
    except Exception as exc:
        from .clipboard import ClipboardError
        if isinstance(exc, ClipboardError):
            return ""
        raise


def _positive_int(value: str) -> int:
    n = int(value)
    if n < 1:
        raise argparse.ArgumentTypeError("必须是正整数")
    return n


def _ratio(value: str) -> float:
    """相关度阈值必须是 0～1 的有限数字，拒绝 nan / inf。"""
    try:
        number = float(value)
    except ValueError as exc:
        raise argparse.ArgumentTypeError("必须是 0 到 1 之间的数字") from exc
    if not math.isfinite(number) or not 0 <= number <= 1:
        raise argparse.ArgumentTypeError("必须是 0 到 1 之间的有限数字")
    return number


def _style(value: str) -> str:
    """输出样式：去掉空白、忽略大小写；非法值直接报错而不是悄悄回退。"""
    样式 = value.strip().lower()
    if 样式 not in STYLES:
        raise argparse.ArgumentTypeError(
            f"不支持的输出样式：{value!r}（可选: {', '.join(STYLES)}）"
        )
    return 样式


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="errsplain",
        description="把天书般的报错翻译成人话。纯离线，零依赖。",
        epilog="示例:\n  errsplain 'fatal: refusing to merge unrelated histories'\n"
        "  errsplain -i 'ModuleNotFoundError: No module named flask'\n"
        "  git push 2>&1 | errsplain\n"
        "  errsplain --file build.log --category npm\n"
        "  errsplain --diagnose 'ModuleNotFoundError: No module named flask'\n"
        "子命令: errsplain hook install | clip | watch | diagnose | cuowu",
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument("error", nargs="*", help="要翻译的报错文本")
    parser.add_argument("--file", "-f", help="从文件读取报错（传 - 表示从标准输入读取）")
    parser.add_argument(
        "--clip",
        action="store_true",
        help="从 Windows 剪贴板读取报错（IDE 里复制后直接用）",
    )
    parser.add_argument("--stdin", action="store_true", help="强制从标准输入读取")
    parser.add_argument("--category", "-c", help="只搜索某个分类，如 git / npm")
    parser.add_argument("--top", "-n", type=_positive_int, default=3, help="最多显示几条结果 (默认 3)")
    parser.add_argument("--threshold", type=_ratio, default=0.22, help="相关度阈值 0～1 (默认 0.22)")
    parser.add_argument("--no-color", action="store_true", help="禁用颜色输出")
    parser.add_argument(
        "--no-context",
        action="store_true",
        help="不看当前目录的项目类型，纯按报错文本匹配（默认会按项目类型微调排序）",
    )
    parser.add_argument(
        "--full",
        action="store_true",
        help="显示完整内容（含全部原因与全部修法），默认精简",
    )
    parser.add_argument("--json", action="store_true", help="以 JSON 输出，方便脚本处理")
    parser.add_argument(
        "--interactive", "-i",
        action="store_true",
        help="交互式浏览：方向键选择、Enter 展开、D 诊断、Q 退出（需真实终端）",
    )
    parser.add_argument("--list", action="store_true", help="列出所有词条")
    parser.add_argument(
        "--style",
        choices=STYLES,
        type=_style,
        default=os.environ.get("ERRSPLAIN_STYLE", "b"),
        help="输出样式：a=纯缩进 b=编辑器 c=徽章 d=细轨（默认 b，可用 ERRSPLAIN_STYLE 固定）",
    )
    parser.add_argument("--stats", action="store_true", help="显示词库统计")
    parser.add_argument("--validate", action="store_true", help="校验词库并返回状态码")
    parser.add_argument(
        "--hook",
        action="store_true",
        help="自动模式：只显示最相关的一条精简解释；没匹配到则完全静默（供 shell hook 调用）",
    )
    parser.add_argument(
        "--diagnose",
        action="store_true",
        help="额外做现场诊断：去你机器上实际检查模块/端口/路径/命令的真实状态",
    )
    parser.add_argument("--version", "-V", action="version", version=f"errsplain {__version__}")
    return parser


def _render_hook(m: Match, p: Palette) -> str:
    """自动模式的精简卡片：一条、几行、能照着做。"""
    e = m.entry
    W = _term_width()
    head = truncate(f"errsplain → [{e.category}] {e.title}  ({m.confidence})", W - 2)
    lines = ["  " + p.paint(head, p.bold + p.red)]
    for ln in wrap(protect_code(e.meaning), W - 4):
        lines.append("    " + _code_style(ln, p))
    if e.fixes:
        for i, ln in enumerate(wrap(protect_code(e.fixes[0]), W - 10)):
            lines.append(
                (p.paint("    试试：", p.bold + p.green) if i == 0 else "          ")
                + _code_style(ln, p)
            )
    return "\n".join(lines)


def _run_diagnosis(query: str):
    """执行诊断；增强功能失败时返回空列表，绝不影响主流程。"""
    try:
        from .diagnose import diagnose

        return diagnose(query)
    except Exception:
        return []


def _print_diagnosis(query: str, p: Palette) -> None:
    """跑现场诊断并打印。诊断失败绝不能影响主流程。"""
    try:
        from .diagnose import render

        findings = _run_diagnosis(query)
        if findings:
            print()
            print(render(findings, palette=p))
    except Exception:
        pass


def _safe_output() -> None:
    """输出被重定向到 cp1252 之类的编码时，打印中文不能直接崩溃。

    保留控制台原有编码，只把编不出来的字符替换成 ?；CI 里再用
    PYTHONIOENCODING=utf-8 拿到正常中文。
    """
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(errors="replace")  # type: ignore[union-attr]
        except (AttributeError, OSError, ValueError):
            pass


def _force_json_utf8() -> None:
    """JSON 面向脚本消费，输出一律走 UTF-8，避免重定向到 GBK 代码页时吐乱码。"""
    try:
        cast(io.TextIOWrapper, sys.stdout).reconfigure(
            encoding="utf-8", errors="replace"
        )
    except (AttributeError, OSError):
        pass


def main(argv: list[str] | None = None) -> int:
    _safe_output()
    # `errsplain hook ...` 子命令：安装/卸载/查看自动翻译 hook
    if argv is None:
        argv = sys.argv[1:]
    if argv and argv[0] == "hook":
        from .hooks import handle_hook_command

        return handle_hook_command(argv[1:])
    if argv and argv[0] == "cuowu":
        # PowerShell 专用短入口：当场读取终端画面，直接打开交互导航。
        from .console_capture import capture_screen_text

        text = capture_screen_text()
        if not text:
            print("当前终端里没有可读取的报错画面。")
            return 1
        argv = ["--interactive", "--", text]
    if argv and argv[0] == "clip":
        from .clipcmd import handle_clip_command

        return handle_clip_command(argv[1:])
    if argv and argv[0] == "watch":
        from .clipcmd import handle_watch_command

        return handle_watch_command(argv[1:])
    if argv and argv[0] == "diagnose":
        from .diagcmd import handle_diagnose_command

        return handle_diagnose_command(argv[1:])

    args = build_parser().parse_args(argv)
    # 分类名统一小写，用户写 -c Git / -c " git " 也能命中
    category = (args.category or "").strip().lower() or None

    use_color = (
        not args.no_color
        and not args.json
        and sys.stdout.isatty()
        and os.environ.get("NO_COLOR") is None
    )
    p = Palette(use_color)

    if args.interactive and args.json:
        print(p.paint("--interactive 不能与 --json 同时使用。", p.red), file=sys.stderr)
        return 2
    if args.stdin and args.file == "-":
        print(
            p.paint("--stdin 与 --file - 都在读取标准输入，请只保留其中一个。", p.red),
            file=sys.stderr,
        )
        return 2

    if args.hook:
        冲突 = [
            名称 for 名称, 开启 in (
                ("--json", args.json),
                ("--interactive", args.interactive),
                ("--list", args.list),
                ("--stats", args.stats),
                ("--validate", args.validate),
                ("--diagnose", args.diagnose),
            ) if 开启
        ]
        if 冲突:
            print(
                p.paint(f"--hook 不能与 {' / '.join(冲突)} 同时使用。", p.red),
                file=sys.stderr,
            )
            return 2

    try:
        entries, overrides = load_entries_with_overrides(validate_builtin=args.validate)
    except DatasetError as exc:
        print(p.paint(f"词库错误: {exc}", p.red), file=sys.stderr)
        return 2

    # 用户词库同 id 顶替内置词条属于有意覆盖；静默发生时用户可能误以为
    # 内置词条失效。这里在 stderr 列出来，不污染 stdout 的查询/JSON 输出。
    if overrides and not args.json:
        shown = "、".join(overrides)
        print(
            p.paint(f"提示：用户词库覆盖了内置词条 {shown}", p.muted),
            file=sys.stderr,
        )

    # 分类名写错时当场说清楚。不校验的话会一路走到「没找到匹配的词条」，
    # 用户会以为是词库没收录，其实只是 -c 拼错了，白白怀疑工具。
    # 放在 --validate / --stats / --list 之前：统计和列表也要按分类过滤。
    if category:
        已知分类 = {e.category for e in entries}
        if category not in 已知分类:
            print(p.paint(f"没有 {category!r} 这个分类。", p.red), file=sys.stderr)
            import difflib
            相近 = difflib.get_close_matches(category, sorted(已知分类), n=3, cutoff=0.5)
            if 相近:
                print("  相近的分类：" + " / ".join(相近), file=sys.stderr)
            print(f"  全部 {len(已知分类)} 个分类用 errsplain --stats 查看。", file=sys.stderr)
            return 2

    if args.validate:
        counts = categories(entries)
        if args.json:
            import json
            _force_json_utf8()
            print(json.dumps(
                {"ok": True, "entries": len(entries), "categories": len(counts)},
                ensure_ascii=False,
            ))
        else:
            print(f"OK: {len(entries)} 条词条校验通过")
        return 0

    if args.stats:
        统计对象 = [e for e in entries if not category or e.category == category]
        counts = categories(统计对象)
        if args.json:
            import json
            _force_json_utf8()
            print(json.dumps(
                {"entries": len(统计对象), "categories": counts},
                ensure_ascii=False,
                indent=2,
            ))
        elif category:
            print(f"分类 {category} 下共 {len(统计对象)} 条词条。")
        else:
            print(f"共 {len(统计对象)} 条词条，{len(counts)} 个分类：")
            for cat, n in counts.items():
                print(f"  {cat:<12} {n}")
        return 0

    if args.list:
        列出的 = [e for e in entries if not category or e.category == category]
        if args.json:
            import json
            _force_json_utf8()
            print(json.dumps([_to_dict(Match(e, 1.0, ())) for e in 列出的], ensure_ascii=False, indent=2))
            return 0
        if category:
            print(f"分类 {category} 下共 {len(列出的)} 条词条。\n")
        else:
            print(f"共 {len(列出的)} 条词条。用 --category 过滤，用 --stats 看分类。\n")
        for e in 列出的:
            # 先按显示宽度补空格再上色：直接 format 会把颜色转义码也算进宽度
            id_pad = " " * max(1, 48 - disp_width(e.id))
            cat_pad = " " * max(1, 10 - disp_width(e.category))
            print("  " + p.paint(e.id, p.cyan) + id_pad + p.paint(e.category, p.dim) + cat_pad + e.title)
        return 0

    try:
        query = _read_query(args)
    except (OSError, ValueError) as exc:
        # ValueError：路径里含 NUL 字节等非法路径参数
        print(p.paint(f"读取报错文件失败：{exc}", p.red), file=sys.stderr)
        return 2
    except Exception as exc:
        from .clipboard import ClipboardError
        if not isinstance(exc, ClipboardError):
            raise
        print(p.paint(f"剪贴板错误：{exc}", p.red), file=sys.stderr)
        return 2
    if not query:
        # 不管 stdin 是不是终端，都别静默退出：用户看到空白只会以为程序坏了
        print("请提供报错文本，或先复制报错再运行（会自动读剪贴板）。")
        print("示例: errsplain 'Module not found'    全部用法: errsplain --help")
        return 1

    # 裸跑（没给任何输入）取到内容时直接进交互界面：剪贴板里的报错通常
    # 需要先看有几条候选、再挑一条展开，静态输出反而要多敲一次命令。
    bare_run = not (args.error or args.clip or args.file or args.stdin)
    if bare_run and not args.json and sys.stdin.isatty():
        args.interactive = True

    # 上下文感知：看当前目录像什么项目，命中词条的分类对得上就加一点分。
    # 只调序、不改门槛；--no-context 或环境变量 ERRSPLAIN_NO_CONTEXT=1 可关掉。
    boost: frozenset[str] = frozenset() if args.no_context else detect_stack()
    # 诊断要基于用户给的完整原文（多行日志里的模块名/端口/路径可能不在被挑中的
    # 那一行），先留一份，后面 pick_best_line 会改写 query。
    原始查询 = query

    # 整段日志/堆栈贴进来时，先挑出最像报错的那一行再匹配：时间戳和 INFO 行
    # 会把重合度稀释到门槛之下（hook 模式于是完全静默）。单行输入不走这一步。
    if "\n" in query:
        narrowed = pick_best_line(
            query, entries, category=category, boost_categories=boost
        )
        if narrowed:
            query = narrowed

    # 自动模式：只用最相关的一条，静默处理未命中（命令失败时不想被"没找到"刷屏）
    if args.hook:
        auto = match(
            query,
            entries,
            category=category,
            top_k=1,
            threshold=0.45,
            boost_categories=boost,
        )
        if auto:
            print(_render_hook(auto[0], p))
            return 0
        return 0  # 静默成功，不打扰

    results = match(
        query,
        entries,
        category=category,
        top_k=max(1, args.top),
        threshold=args.threshold,
        boost_categories=boost,
    )

    # 若第一名明显领先（≥1.4 倍分差），后面那些只是同名错误的其它语言版本，
    # 全列出来反而干扰判断——只保留最相关的一条。
    if len(results) > 1 and results[0].score >= results[1].score * 1.4:
        results = results[:1]

    if args.json:
        import json
        _force_json_utf8()
        payload: list[dict[str, object]] | dict[str, object] = [_to_dict(m) for m in results]
        if args.diagnose:
            payload = {
                "matches": payload,
                "diagnosis": [
                    {
                        "title": f.title,
                        "value": f.value,
                        "hint": f.hint,
                        "ok": f.ok,
                    }
                    for f in _run_diagnosis(原始查询)
                ],
            }
        print(json.dumps(payload, ensure_ascii=False, indent=2))
        return 0 if results else 1

    if not results:
        # 门槛按用户设定等比放低：--threshold 调高时不至于把弱候选也拉得很宽。
        弱候选 = suggest(
            query,
            entries,
            category=category,
            top_k=3,
            floor=max(0.10, args.threshold * 0.6),
            boost_categories=boost,
        )
        if args.interactive and 弱候选:
            # 交互模式下没命中也别直接退出：把「最接近的几条」摆出来让用户自己挑，
            # 界面里标明仅供参考，免得被当成结论。
            from .interactive import run_interactive

            run_interactive(
                query,
                弱候选,
                p,
                diagnosis_loader=_run_diagnosis,
                show_diagnosis=args.diagnose,
                weak=True,
            )
            return 1
        print(_render_no_match(p, 弱候选))
        if args.diagnose:
            _print_diagnosis(原始查询, p)
        return 1

    if args.interactive:
        from .interactive import run_interactive

        return run_interactive(
            query,
            results,
            p,
            diagnosis_loader=_run_diagnosis,
            show_diagnosis=args.diagnose,
            expanded=args.full,
        )

    print()
    if len(results) == 1:
        # 单条结果不需要「找到 1 条」这种废话，直接上正文
        print(_render_match(results[0], p, full=args.full, style=args.style))
    elif args.full:
        for i, m in enumerate(results, 1):
            print(_render_match(m, p, index=i, full=True, style=args.style))
            if i != len(results):
                print()
    else:
        # 只展开第一条，其余折成单行：三条全展开等于没有重点
        print(_render_match(results[0], p, full=False, style=args.style))
        if len(results) > 1:
            print()
            print(_render_collapsed(results[1:], p, start=2, style=args.style))
    if args.diagnose:
        _print_diagnosis(原始查询, p)
    # 只在真终端里提示，管道/重定向出去不该多这两行字
    if sys.stdout.isatty():
        print()
        print(_footer_hint(p, diagnosed=args.diagnose))
    print()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
