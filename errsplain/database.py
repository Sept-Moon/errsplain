"""词库加载、校验与查找。"""

from __future__ import annotations

import json
import os
from pathlib import Path

from .models import Entry, validate_entry

_DEFAULT_DATA = Path(__file__).parent / "data" / "entries.json"

# 用户自定义词库：~/.errsplain/entries.json，可直接往里加词条，无需改源码。
_USER_DATA = Path.home() / ".errsplain" / "entries.json"


def _user_data_path() -> Path:
    """用户词库路径；设置 ERRSPLAIN_USER_DATA 时优先用指定文件（便于测试/便携版）。"""
    override = os.environ.get("ERRSPLAIN_USER_DATA", "").strip()
    if override:
        try:
            return Path(override).expanduser()
        except (OSError, ValueError):
            pass
    return _USER_DATA


def _user_data_disabled() -> bool:
    """设置 ERRSPLAIN_NO_USER_DATA=1 时跳过用户词库（排查内置词库问题/可复现运行）。"""
    return os.environ.get("ERRSPLAIN_NO_USER_DATA", "").strip().lower() in (
        "1",
        "true",
        "yes",
        "on",
    )


class DatasetError(Exception):
    """词库文件损坏或格式不合法。"""


def _load_file(path: Path, *, required: bool) -> list[dict]:
    try:
        if not path.exists():
            if required:
                raise DatasetError(f"词库文件不存在: {path}")
            return []
        text = path.read_text(encoding="utf-8-sig")
    except UnicodeDecodeError as exc:
        raise DatasetError(
            f"词库文件不是有效的 UTF-8 编码: {path}\n  {exc}"
        ) from exc
    except OSError as exc:
        raise DatasetError(f"词库文件读取失败: {path}\n  {exc}") from exc
    try:
        raw = json.loads(text)
    except json.JSONDecodeError as exc:
        raise DatasetError(f"词库 JSON 解析失败: {path}\n  {exc}") from exc
    if not isinstance(raw, dict) or not isinstance(raw.get("entries"), list):
        raise DatasetError(f"词库格式错误（应为含 entries 数组的对象）: {path}")
    return raw["entries"]


def load_entries_with_overrides(
    *,
    builtin: Path | None = None,
    include_user: bool = True,
    validate_builtin: bool = True,
) -> tuple[list[Entry], list[str]]:
    """加载内置词条 + 用户词条。

    返回 `(词条列表, 被用户词条覆盖的内置词条 id 列表)`；后者非空时说明
    用户词库里有同 id 的条目顶替了内置条目，调用方可据此提示用户。

    同一个文件内部的重复 id 是数据错误，必须在合并前报告；否则先去重再
    校验会让重复 id 静默覆盖，CLI 与测试都看不到问题。

    `validate_builtin=False` 跳过内置词条的逐条字段校验（用户词条始终校验）：
    内置词库由 CI 的 `--validate` 和测试守住，日常调用没必要每次花十几毫秒
    重跑一遍；构造 Entry 失败仍会转成 DatasetError，不会裸抛异常。
    """
    sources = [
        ("内置词库", _load_file(builtin or _DEFAULT_DATA, required=True), validate_builtin)
    ]
    if include_user and not _user_data_disabled():
        sources.append(("用户词库", _load_file(_user_data_path(), required=False), True))

    problems: list[str] = []
    by_id: dict[str, Entry] = {}
    overrides: list[str] = []
    for source, raw_entries, need_validate in sources:
        source_ids: set[str] = set()
        for i, raw in enumerate(raw_entries):
            if not isinstance(raw, dict):
                problems.append(f"{source}第 {i + 1} 条不是对象")
                continue
            if need_validate:
                errs = validate_entry(raw)
                if errs:
                    problems.append(
                        f"{source}第 {i + 1} 条 ({raw.get('id', '?')}): "
                        + "; ".join(errs)
                    )
                    continue
            try:
                entry = Entry.from_dict(raw)
            except (KeyError, TypeError, ValueError) as exc:
                problems.append(
                    f"{source}第 {i + 1} 条 ({raw.get('id', '?')}): 词条格式错误: {exc}"
                )
                continue
            if entry.id in source_ids:
                problems.append(f"{source}第 {i + 1} 条 ({entry.id}): id 重复")
                continue
            source_ids.add(entry.id)
            if entry.id in by_id:
                overrides.append(entry.id)
            by_id[entry.id] = entry

    if problems:
        raise DatasetError("词库校验失败:\n  " + "\n  ".join(problems))

    return list(by_id.values()), overrides


def load_entries(
    *, builtin: Path | None = None, include_user: bool = True
) -> list[Entry]:
    """加载内置词条 + 用户词条；用户词条可覆盖同 id 的内置词条。"""
    entries, _ = load_entries_with_overrides(
        builtin=builtin, include_user=include_user
    )
    return entries


def categories(entries: list[Entry]) -> dict[str, int]:
    counts: dict[str, int] = {}
    for e in entries:
        counts[e.category] = counts.get(e.category, 0) + 1
    return dict(sorted(counts.items()))
