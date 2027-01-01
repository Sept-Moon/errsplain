"""把 OCR 认错的字符救回来。

背景：这台机器只装了中文识别引擎（zh-Hans-CN），拿它认英文报错会稳定犯三类错：

    ModuleNotFoundError  ->  Modu1eNotFoundError   （l 认成 1）
    import               ->  lmport                （i 认成 l）
    line 12, in          ->  line 12J in           （逗号认成 J）

报错匹配靠的是关键词，「ModuleNotFoundError」错一个字符就整条落空，
所以 OCR 之后必须先做一轮修复，再交给 matcher。

修复分三步，都是纯字符串运算、零依赖：
1. 数字替身还原：只把「单词内部的 1/0/5」换回 l/o/s，纯数字（行号、端口）不动。
2. 已知关键词近似替换：和词库里的真实关键词做相似度比对，够像就整词替换。
3. 英文碎片合并：中文引擎常把英文切碎（"ca11 last"），合并短碎片后再比对。
"""

from __future__ import annotations

import re
import unicodedata
from difflib import SequenceMatcher

# 只在「含字母的混排词」内部做替换，避免把 8080 这种端口/行号改坏。
_CONFUSABLE = {
    "1": "l",
    "0": "o",
    "5": "s",
    "8": "b",
    "6": "b",
}

_TOKEN_RE = re.compile(
    r"[A-Za-z][A-Za-z0-9_]*[A-Za-z0-9]|[A-Za-z]|\d[A-Za-z]{2,}[A-Za-z0-9]*"
)
# 最后一段专治「词首的 l 被认成 1」：1ine / 1mport 这类整个词以数字开头，
# 前面两条都被开头的数字挡住匹配不到，只能单独放一条规则把它们捞进来。

# 这些短词在报错里到处都是，替换它们没有收益，反而可能改错。
_SKIP = frozenset(
    "in at of to by is it on as or if an be do no up we he my".split()
)


def _fix_digits_in_word(word: str) -> str:
    """把混在字母中间的数字替身换回字母：Modu1e -> Module。"""
    if not any(ch.isdigit() for ch in word):
        return word
    if not any(ch.isalpha() for ch in word):
        return word  # 纯数字：行号、端口、时间，别碰
    out = []
    for i, ch in enumerate(word):
        left_alpha = i > 0 and word[i - 1].isalpha()
        right_alpha = i + 1 < len(word) and word[i + 1].isalpha()
        # 词首的 1 只在后面整段是字母时还原（1ine -> line），
        # 因为 "1 request" 这种是列表序号，还原成 lrequest 反而更糟。
        head_digit = (
            i == 0
            and len(word) >= 3
            and ch == "1"
            and word[1:].isalpha()
        )
        if ch in _CONFUSABLE and (left_alpha and right_alpha or head_digit):
            out.append(_CONFUSABLE[ch])
        else:
            out.append(ch)
    return "".join(out)


def _best_keyword(word: str, keywords: set[str], min_ratio: float) -> str | None:
    """在已知关键词里找最像的一个；不够像就返回 None。

    只在**长度相同**时替换：OCR 的典型错误是同长度认错字符
    （Modu1e ↔ Module），不会凭空多认或少认字母。不加这条限制的话，
    requests 会被硬改成词库里的 request，本来对的反而被改坏。
    """
    if len(word) < 4:
        return None
    lowered = word.lower()
    best: tuple[float, str] | None = None
    for kw in keywords:
        if len(kw) != len(lowered):
            continue
        # 首字母必须一致或前两位一致，否则容易把 File 认成 Tile
        if kw[:1] != lowered[:1] and kw[:2] != lowered[:2]:
            continue
        ratio = SequenceMatcher(None, lowered, kw).ratio()
        if ratio >= min_ratio and (best is None or ratio > best[0]):
            best = (ratio, kw)
    return best[1] if best else None


def repair(text: str, keywords: set[str] | None = None) -> str:
    """返回修复后的文本。keywords 为空时只做数字还原。"""
    keywords = keywords or set()

    def _sub(m: re.Match[str]) -> str:
        word = m.group(0)
        fixed = _fix_digits_in_word(word)
        if fixed.lower() in keywords:
            return _keep_case(fixed, word)
        if len(fixed) >= 4 and fixed.lower() not in _SKIP:
            guess = _best_keyword(fixed, keywords, 0.86)
            if guess:
                return _keep_case(guess, fixed)
        return fixed

    repaired = _TOKEN_RE.sub(_sub, text)

    # 中文引擎会把英文切成一个个短碎片，用空格连起来读不出原词；
    # 但整段强行去空格会毁掉正常的英文句子，所以只处理「单字母词」三连以上。
    repaired = re.sub(r"\b(?:[A-Za-z] ){2,}[A-Za-z]\b", lambda m: m.group(0).replace(" ", ""), repaired)

    # 行号后面那个逗号经常被认成 ] ) 或 J：
    # line 12] in / line 12J in / line 12) in  ->  line 12, in
    repaired = re.sub(
        r"\b(line|column|col|offset)\s+(\d+)\s*[\]\)Jj]", r"\1 \2,", repaired, flags=re.I
    )
    return repaired


def _keep_case(replacement: str, original: str) -> str:
    """关键词库里是小写，原文首字母大写的话跟着大写。"""
    if original[:1].isupper():
        return replacement[:1].upper() + replacement[1:]
    return replacement


# 中文识别引擎会把英文标点换成全角，报错原文里那些冒号、括号一旦变了形，
# 精确匹配就直接落空（`ModuleNotFoundError: No module named` 认不出 `：`）。
_PUNCT = str.maketrans(
    {
        "：": ":",
        "；": ";",
        "，": ",",
        "。": ".",
        "（": "(",
        "）": ")",
        "［": "[",
        "］": "]",
        "｛": "{",
        "｝": "}",
        "＜": "<",
        "＞": ">",
        "＝": "=",
        "！": "!",
        "？": "?",
        "“": '"',
        "”": '"',
        "‘": "'",
        "’": "'",
        "／": "/",
        "＼": "\\",
        "｜": "|",
        "　": " ",
        "•": ".",
        "·": ".",
        "—": "-",
        "–": "-",
        "…": "...",
    }
)


# OCR 还可能把英文/数字识别成全角字母，或夹带软连字符、方向控制等不可见字符；
# 这些字符肉眼看不出区别，却会让精确匹配整条落空。
_INVISIBLE_RE = re.compile(
    "[\u00ad\u061c\u180e\u200b-\u200f\u202a-\u202e"
    "\u2060-\u2064\u2066-\u206f\ufeff\ufe00-\ufe0f]"
)


def normalize_punct(text: str) -> str:
    """全角标点/字母数字还原成半角，并去掉 OCR 爱塞的不可见字符。"""
    # NFKC 会把全角字母数字（Ｍｏｄｕｌｅ）、全角标点等统一成半角；
    # 随后保留少量 NFKC 不处理的 OCR 常见符号映射。
    text = unicodedata.normalize("NFKC", text).translate(_PUNCT)
    return _INVISIBLE_RE.sub("", text)


_CJK_CHAR = re.compile(r"[\u3400-\u4dbf\u4e00-\u9fff]")
_CJK_PUNCT = frozenset("，。、；：！？（）【】《》“”‘’…")


def _join_pair(left: str, right: str) -> str:
    """按语境拼接相邻 OCR 行：中文之间不补空格，其余（英文/数字）补一个。"""
    if not left:
        return right
    if not right:
        return left
    if left[-1] in _CJK_PUNCT or right[0] in _CJK_PUNCT:
        return left + right
    if _CJK_CHAR.match(left[-1]) and _CJK_CHAR.match(right[0]):
        return left + right
    return left + " " + right


def join_lines(text: str) -> str:
    """把多行拼成一行。OCR 的换行是按图上的位置切出来的，不代表语义分行。"""
    out = ""
    for part in (ln.strip() for ln in text.splitlines()):
        if part:
            out = _join_pair(out, part)
    return out


def prepare(text: str, keywords: set[str] | None = None) -> str:
    """OCR 原始文本 → 可直接交给匹配引擎的一行文本。"""
    return join_lines(repair(normalize_punct(text), keywords))


def extract_keywords(entries) -> set[str]:
    """从词库里抽出所有可当作「已知词」的英文标识符。"""
    words: set[str] = set()
    for entry in entries:
        for pattern in entry.patterns:
            for token in _TOKEN_RE.findall(pattern):
                if len(token) >= 4:
                    words.add(token.lower())
        for tag in entry.tags:
            if tag.isascii() and len(tag) >= 4:
                words.add(tag.lower())
    return words