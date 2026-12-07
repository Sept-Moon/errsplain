"""桌面版的计算核心：直接复用 errsplain 的词库与匹配引擎。

界面层不碰匹配逻辑，只调用这里；这样命令行版和桌面版永远是同一套判断，
改词库两边同时生效。
"""

from __future__ import annotations

import time
from dataclasses import dataclass, field
from functools import lru_cache
from pathlib import Path

from errsplain.database import categories, load_entries
from errsplain.matcher import Match, match, pick_best_line

from . import ocrfix


class EngineError(RuntimeError):
    """词库加载失败。"""


@dataclass
class Analysis:
    """一次分析的完整结果。"""

    query: str                     # 用户原始输入
    used_line: str                 # 实际参与匹配的那一行（多行输入时）
    matches: list[Match]
    millis: int
    source: str = "输入"           # 输入 / 剪贴板 / 截图
    raw_lines: int = 0
    notes: list[str] = field(default_factory=list)

    @property
    def best(self) -> Match | None:
        return self.matches[0] if self.matches else None


def _repo_builtin() -> Path | None:
    """开发时优先用仓库里的词库，装成包以后再用已安装的那份。

    桌面版就在仓库的 `desktop/` 里，词库在 `../errsplain/data/entries.json`。
    不这样做的话，改完词库必须重新安装一遍才能在界面上看到，改一条就要装一次。
    路径不存在（例如打包分发、单独拷走 desktop 目录）时返回 None，走默认查找。
    """
    candidate = (
        Path(__file__).resolve().parents[2] / "errsplain" / "data" / "entries.json"
    )
    return candidate if candidate.is_file() else None


@lru_cache(maxsize=1)
def _entries():
    try:
        return tuple(load_entries(builtin=_repo_builtin()))
    except Exception as exc:  # 词库坏了要能看出原因，而不是静默空白
        raise EngineError(str(exc)) from exc


def entries():
    return list(_entries())


def stats() -> tuple[int, int]:
    items = entries()
    return len(items), len(categories(items))


@lru_cache(maxsize=1)
def keywords() -> frozenset[str]:
    return frozenset(ocrfix.extract_keywords(_entries()))


def repair(text: str) -> str:
    """OCR 文本进入匹配引擎前的修复。"""
    return ocrfix.repair(text, set(keywords()))


def analyze(
    text: str, *, top_k: int = 3, source: str = "输入", joined: bool = False
) -> Analysis:
    """分析一段报错文本。多行输入会自动挑出最像报错的那一行。

    joined=True 用于 OCR 结果：那时换行是图上位置切出来的，不代表语义分行，
    挑行反而会把一句报错拆成互不相干的两半，所以直接把整段当一行用。
    """
    started = time.time()
    pool = entries()
    cleaned = text.strip()
    if not cleaned:
        return Analysis(query=text, used_line="", matches=[], millis=0, source=source)

    if joined:
        used_line = cleaned
        hits = match(cleaned, pool, top_k=top_k)
    else:
        used_line = pick_best_line(cleaned, pool) or cleaned
        hits = match(used_line, pool, top_k=top_k)
        if not hits and used_line != cleaned:
            # 挑行没挑出结果时退回整段，宁可慢一点也别漏
            used_line = cleaned
            hits = match(cleaned, pool, top_k=top_k)

    return Analysis(
        query=text,
        used_line=used_line.strip(),
        matches=hits,
        millis=int((time.time() - started) * 1000),
        source=source,
        raw_lines=len([ln for ln in text.splitlines() if ln.strip()]),
    )


def diagnose_text(text: str) -> str:
    """现场诊断：检查模块、端口、路径的真实状态。失败返回空串。"""
    try:
        from errsplain.diagnose import diagnose, has_checkable, render

        if not has_checkable(text):
            return ""
        return render(diagnose(text))
    except Exception:
        return ""