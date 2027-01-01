"""终端排版：显示宽度感知的折行、截断（零依赖）。

终端里 East Asian Wide/Fullwidth 字符（中文、全角标点、多数 emoji）
占 2 列，其余占 1 列。直接用 ``len()`` 计算或靠终端自动硬折行，
会让续行顶格、编号列表错位。本模块按显示宽度主动折行，并支持
悬挂缩进（续行与首行正文对齐）。
"""

from __future__ import annotations

import re
import unicodedata

# 与 models.normalize 保持一致：清行/隐藏光标 CSI、OSC 与 DCS 等终端控制序列
# 同样是零宽度，不能按普通字符计入排版宽度。
_ANSI_RE = re.compile(
    r"\x1b\][^\x07\x1b]*(?:\x07|\x1b\\)"
    r"|\x1b[P^_][^\x1b]*(?:\x1b\\)"
    r"|\x1b\[[0-?]*[ -/]*[@-~]"
    r"|\x1b[@-_]"
)

# 行内代码里的空格换成不断行空格：折行时整段命令不会被从中间劈开，
# 渲染前再换回普通空格。宽度同样是 1 列，不影响排版计算。
NBSP = "\u2002"

# 行首禁则字符：右括号/引号/标点不应出现在行首，宁可轻微超宽
_NO_LINE_START = set("）】」』〕〉”’！？。，、；：…％·")


def protect_code(text: str) -> str:
    """把成对反引号内 `命令` 的空格替换成不断行空格，让整段命令不可分割。

    奇数个反引号说明有一段没闭合：只保护前面完整的成对片段，最后那段按普通
    文本处理，否则会把后面整段正文都当成不可断行的代码而撑破折行。
    """
    if "`" not in text:
        return text
    parts = text.split("`")
    pairs_complete = len(parts) % 2 == 1
    out = [parts[0]]
    for index in range(1, len(parts)):
        is_code = index % 2 == 1 and (pairs_complete or index < len(parts) - 1)
        out.append("`")
        out.append(parts[index].replace(" ", NBSP) if is_code else parts[index])
    return "".join(out)


def strip_ansi(text: str) -> str:
    return _ANSI_RE.sub("", text)


def strip_note_prefix(note: str) -> str:
    """词条备注常自带「提示：」前缀；已经有标签的地方要剥掉，避免说两遍。"""
    note = note.lstrip()
    for prefix in ("提示：", "提示:", "注意：", "注意:"):
        if note.startswith(prefix):
            return note[len(prefix) :]
    return note


def char_width(ch: str) -> int:
    if unicodedata.combining(ch):
        return 0
    # 零宽连接符/方向控制等格式字符不占终端列；终端里常见于 emoji 序列、
    # 从网页复制的文本，按 1 列算会让截断/折行提前。
    if unicodedata.category(ch) == "Cf":
        return 0
    if unicodedata.east_asian_width(ch) in ("F", "W"):
        return 2
    return 1


def disp_width(text: str) -> int:
    """文本在终端里的显示列数（忽略 ANSI 颜色码）。"""
    return sum(char_width(c) for c in strip_ansi(text))


def truncate(text: str, width: int, ellipsis: str = "…") -> str:
    """按显示宽度截断，超宽时以省略号结尾。

    width 是包含省略号在内的总宽度：width<=0 返回空串；宽度连省略号都放不下
    时宁可返回空串，也不返回超出预算的字符串（例如 width=1 时 ``…`` 占 2 列）。
    """
    if width <= 0:
        return ""
    if disp_width(text) <= width:
        return text
    ell_w = disp_width(ellipsis)
    if ell_w >= width:
        return ellipsis if ell_w == width else ""
    maxw = width - ell_w
    out: list[str] = []
    w = 0
    for ch in strip_ansi(text):
        cw = char_width(ch)
        if w + cw > maxw:
            break
        out.append(ch)
        w += cw
    return "".join(out) + ellipsis


def _atoms(text: str) -> list[tuple[str, str]]:
    """把文本切成可断行的最小单元。

    - 空格/换行：单独成单元（可断行点）
    - 宽字符（中文/全角）：单独成单元（CJK 可在任意字符间断行）
    - 连续窄字符（ASCII 单词）：整体成单元（不在单词中间断开）
    """
    out: list[tuple[str, str]] = []
    buf = ""
    for ch in text:
        if ch in " \t\n":
            if buf:
                out.append(("w", buf))
                buf = ""
            out.append(("s", ch))
        elif char_width(ch) >= 2:
            if buf:
                out.append(("w", buf))
                buf = ""
            out.append(("w", ch))
        else:
            buf += ch
    if buf:
        out.append(("w", buf))
    return out


def _split_to_width(token: str, width: int) -> list[str]:
    """把一个超长单元硬切到指定显示宽度。"""
    width = max(1, width)
    chunks: list[str] = []
    buf = ""
    w = 0
    for ch in token:
        cw = char_width(ch)
        if buf and w + cw > width:
            chunks.append(buf)
            buf = ""
            w = 0
        buf += ch
        w += cw
    if buf:
        chunks.append(buf)
    return chunks


def wrap(
    text: str,
    width: int,
    first_prefix: str = "",
    sub_prefix: str = "",
) -> list[str]:
    """按显示宽度折行，返回带前缀的行列表。

    width 是**包含前缀**的总宽度。sub_prefix 通常与 first_prefix
    等宽（悬挂缩进）。已有换行符会被保留为独立断行。
    """
    width = max(width, 20)
    # 制表符在终端里会跳到下一个 8 列制表位，按 1 列算会撑破行宽；
    # Windows 日志的 \r\n / 旧 Mac 的 \r 统一成 \n，避免续行尾多出控制字符。
    text = text.replace("\r\n", "\n").replace("\r", "\n").expandtabs(8)
    lines: list[str] = []
    cur = first_prefix
    cur_w = disp_width(first_prefix)
    started = False  # 当前行上是否已有可见内容

    def flush() -> None:
        nonlocal cur, cur_w, started
        lines.append(cur.rstrip())
        cur = sub_prefix
        cur_w = disp_width(sub_prefix)
        started = False

    def place(tok: str, tw: int) -> None:
        nonlocal cur, cur_w, started
        avail = max(1, width - cur_w)
        if not started:
            chunks = [tok] if tw <= avail else _split_to_width(tok, avail)
            cur += chunks[0]
            cur_w += disp_width(chunks[0])
            started = True
            for c in chunks[1:]:
                flush()
                cur += c
                cur_w += disp_width(c)
                started = True
        else:
            if cur_w + tw <= width:
                cur += tok
                cur_w += tw
                return
            # 禁则：行首标点宁可让当前行轻微超宽也不换行
            if tok in _NO_LINE_START and cur_w + tw <= width + 2:
                cur += tok
                cur_w += tw
                return
            flush()
            place(tok, tw)

    for kind, tok in _atoms(text):
        if kind == "s":
            if tok == "\n":
                flush()
            elif started:
                cur += tok
                cur_w += 1
            # 行首空格直接跳过
        else:
            place(tok, disp_width(tok))
    lines.append(cur.rstrip())
    return lines
