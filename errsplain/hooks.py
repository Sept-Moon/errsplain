"""自动翻译 hook：生成 / 安装 / 卸载各 shell 的配置片段。

Bash/Zsh：命令失败时自动把 stderr 喂给 ``errsplain --hook``，并保留一份
给下一句 ``cuowu`` 打开交互导航。

PowerShell：不改 ``prompt``、不预先保存；用户报错后输入 ``cuowu``，
由 ``errsplain cuowu`` 当场读取控制台画面再打开交互导航。

设计要点：
- 所有脚本块都用 BEGIN/END 标记包裹，install 幂等、uninstall 干净。
- install 前备份原启动文件（若非首次安装）。
- bash/zsh 只在交互式 shell 生效，绝不污染脚本与 CI。
"""

from __future__ import annotations

import os
import subprocess
from datetime import datetime
from functools import lru_cache
from pathlib import Path

BEGIN = "# >>> errsplain hook (managed) >>>"
END = "# <<< errsplain hook (managed) <<<"

# ---------------------------------------------------------------- bash / zsh

_BASH_SCRIPT = r'''# >>> errsplain hook (managed) >>>
# errsplain 自动翻译：命令失败时把报错翻译成人话。
# 由 `errsplain hook install` 写入；`errsplain hook uninstall` 移除。

# 只在交互式 shell 生效——脚本、CI、编辑器调用一律不启用
case $- in
  *i*) ;;
  *) return 2>/dev/null || exit 0 ;;
esac

_ERRSPLAIN_BUF="$(mktemp -t errsplain.XXXXXX)"
_ERRSPLAIN_LAST="$(mktemp -t errsplain-last.XXXXXX)"

# 把 stderr 镜像一份到缓冲区，原样仍输出到终端
exec 3>&2 2> >(tee "$_ERRSPLAIN_BUF" >&3)

# 上一条失败命令的报错进入交互导航
if ! command -v cuowu >/dev/null 2>&1; then
  cuowu() {
    if [ -s "$_ERRSPLAIN_LAST" ]; then
      errsplain --interactive --file "$_ERRSPLAIN_LAST"
    else
      printf '上一条命令没有可用的报错。\n'
    fi
  }
fi

_errsplain_auto() {
  local rc=$?
  : > "$_ERRSPLAIN_BUF.tmp"
  if [ "$rc" -eq 0 ] || [ "$rc" -eq 130 ]; then
    : > "$_ERRSPLAIN_BUF"
    : > "$_ERRSPLAIN_LAST"
    return
  fi
  sleep 0.1
  if [ -s "$_ERRSPLAIN_BUF" ]; then
    # 保留给下一句 cuowu；自动翻译可用 ERRSPLAIN_HOOK=0 单独关闭
    cp "$_ERRSPLAIN_BUF" "$_ERRSPLAIN_LAST"
    if [ "${ERRSPLAIN_HOOK:-1}" = "1" ]; then
      errsplain --hook < "$_ERRSPLAIN_BUF"
    fi
    : > "$_ERRSPLAIN_BUF"
  else
    : > "$_ERRSPLAIN_LAST"
  fi
}

# 放在最前，确保拿到的是上一条命令的退出码
PROMPT_COMMAND="_errsplain_auto${PROMPT_COMMAND:+;$PROMPT_COMMAND}"

# 临时开关：ERRSPLAIN_HOOK=0 关闭自动翻译，但 cuowu 仍可用
# <<< errsplain hook (managed) <<<'''

_ZSH_SCRIPT = r'''# >>> errsplain hook (managed) >>>
# errsplain 自动翻译：命令失败时把报错翻译成人话。
[[ -o interactive ]] || return 2>/dev/null || exit 0

_ERRSPLAIN_BUF="$(mktemp -t errsplain.XXXXXX)"
_ERRSPLAIN_LAST="$(mktemp -t errsplain-last.XXXXXX)"
exec 3>&2 2> >(tee "$_ERRSPLAIN_BUF" >&3)

if ! command -v cuowu >/dev/null 2>&1; then
  cuowu() {
    if [ -s "$_ERRSPLAIN_LAST" ]; then
      errsplain --interactive --file "$_ERRSPLAIN_LAST"
    else
      printf '上一条命令没有可用的报错。\n'
    fi
  }
fi

_errsplain_auto() {
  local rc=$?
  if [ "$rc" -eq 0 ] || [ "$rc" -eq 130 ]; then
    : > "$_ERRSPLAIN_BUF"
    : > "$_ERRSPLAIN_LAST"
    return
  fi
  sleep 0.1
  if [ -s "$_ERRSPLAIN_BUF" ]; then
    cp "$_ERRSPLAIN_BUF" "$_ERRSPLAIN_LAST"
    if [ "${ERRSPLAIN_HOOK:-1}" = "1" ]; then
      errsplain --hook < "$_ERRSPLAIN_BUF"
    fi
    : > "$_ERRSPLAIN_BUF"
  else
    : > "$_ERRSPLAIN_LAST"
  fi
}

autoload -Uz add-zsh-hook 2>/dev/null \
  && add-zsh-hook precmd _errsplain_auto \
  || precmd_functions+=(_errsplain_auto)
# <<< errsplain hook (managed) <<<'''

# ------------------------------------------------------------- powershell

_POWERSHELL_SCRIPT = r'''# >>> errsplain hook (managed) >>>
# PowerShell：不改 prompt、不后台保存；报错后输入 cuowu 直接读取当前终端画面。
if (-not (Get-Command cuowu -ErrorAction SilentlyContinue)) {
    function global:cuowu {
        & errsplain cuowu
    }
}
# <<< errsplain hook (managed) <<<'''

SCRIPTS: dict[str, str] = {
    "bash": _BASH_SCRIPT,
    "zsh": _ZSH_SCRIPT,
    "powershell": _POWERSHELL_SCRIPT,
}


def detect_shell() -> str:
    """尽最大努力检测当前 shell。"""
    if os.environ.get("ZSH_VERSION"):
        return "zsh"
    shell = os.environ.get("SHELL", "").lower()
    if "zsh" in shell:
        return "zsh"
    if "bash" in shell:
        return "bash"
    if os.name == "nt":
        return "powershell"
    return "bash"


def _ask_powershell_profile(exe: str) -> Path | None:
    """问 PowerShell 自己要 ``$PROFILE``。

    Documents 被 OneDrive / 域策略重定向时，只有 PowerShell 知道真实路径，
    靠 ``~/Documents`` 猜会写到一个永远不会被加载的文件里。
    """
    try:
        r = subprocess.run(
            [exe, "-NoProfile", "-NonInteractive", "-Command", "$PROFILE"],
            capture_output=True, text=True, timeout=5,
        )
    except (OSError, subprocess.TimeoutExpired):
        return None
    out = (r.stdout or "").strip()
    if r.returncode != 0 or not out:
        return None
    path = Path(out)
    return path if path.suffix.lower() == ".ps1" else None


@lru_cache(maxsize=None)
def _powershell_profile_candidates() -> tuple[Path, ...]:
    """PowerShell profile 候选路径：先问 shell，再退回 Documents 启发式。"""
    exes = ["pwsh"]
    if os.name == "nt":
        exes.append("powershell")
    asked = [p for p in (_ask_powershell_profile(e) for e in exes) if p is not None]
    home = Path.home()
    guessed = [
        home / "Documents" / name / "Microsoft.PowerShell_profile.ps1"
        for name in ("PowerShell", "WindowsPowerShell")
    ]
    seen: list[Path] = []
    for p in [*asked, *guessed]:
        if p not in seen:
            seen.append(p)
    return tuple(seen)


def profile_path(shell: str) -> Path:
    """返回该 shell 的启动文件路径。"""
    home = Path.home()
    if shell == "bash":
        return home / ".bashrc"
    if shell == "zsh":
        return home / ".zshrc"
    if shell == "powershell":
        candidates = _powershell_profile_candidates()
        for p in candidates:
            if p.exists():
                return p
        return candidates[0] if candidates else (
            home / "Documents" / "PowerShell" / "Microsoft.PowerShell_profile.ps1"
        )
    raise ValueError(f"不支持的 shell: {shell}")


# BOM 识别：按原文件编码写回，绝不在字节层把 UTF-16 / GBK 配置改坏。
_BOM_SIGNATURES = (
    (b"\xff\xfe\x00\x00", "utf-32-le", 4),
    (b"\x00\x00\xfe\xff", "utf-32-be", 4),
    (b"\xff\xfe", "utf-16-le", 2),
    (b"\xfe\xff", "utf-16-be", 2),
    (b"\xef\xbb\xbf", "utf-8-sig", 3),
)

_CODEC = {
    "utf-8": "utf-8",
    "utf-8-sig": "utf-8",
    "utf-16-le": "utf-16-le",
    "utf-16-be": "utf-16-be",
    "utf-32-le": "utf-32-le",
    "utf-32-be": "utf-32-be",
}


def _bom(raw: bytes) -> tuple[str, int]:
    for sig, enc, skip in _BOM_SIGNATURES:
        if raw.startswith(sig):
            return enc, skip
    return "utf-8", 0


def _decode(raw: bytes) -> str:
    enc, skip = _bom(raw)
    return raw[skip:].decode(_CODEC[enc], errors="replace")


def _line_ending(raw: bytes) -> bytes:
    return b"\r\n" if b"\r\n" in raw else b"\n"


def _with_newline(text: str, nl: str) -> str:
    """把脚本片段的换行统一成目标文件风格，避免 CRLF 配置里混入裸 LF。"""
    return text.replace("\r\n", "\n").replace("\n", nl)


def _replace_block_bytes(raw: bytes, script: str) -> bytes:
    """无 BOM 的 ANSI 文件：块外原文逐字节保留。"""
    if not raw.strip():
        return script.encode("utf-8", errors="replace") + b"\n"
    begin = BEGIN.encode("ascii")
    end = END.encode("ascii")
    bi = raw.find(begin)
    ei = raw.find(end)
    nl: bytes = _line_ending(raw)
    block: bytes = _with_newline(script, nl.decode("ascii")).encode(
        "utf-8", errors="replace"
    )
    if bi != -1 and ei > bi:
        head: bytes = raw[:bi].rstrip()
        tail: bytes = raw[ei + len(end):].lstrip(b"\r\n")
        parts: list[bytes] = [p for p in (head, block, tail) if p.strip()]
        return nl.join(parts) + nl
    body: bytes = raw.rstrip()
    return body + nl + block + nl


def _block_span(text: str) -> tuple[int, int] | None:
    """返回已安装托管块的 (起, 止) 字符下标；不完整或顺序颠倒视为未安装。"""
    begin = text.find(BEGIN)
    if begin == -1:
        return None
    end = text.find(END)
    if end == -1 or end <= begin:
        return None
    return begin, end + len(END)


def _replace_block(raw: bytes, script: str) -> bytes:
    """字节级替换 / 追加托管块；块外原文逐字节保留。

    带 BOM 的文件（UTF-16/UTF-32/UTF-8-Sig）在字符串层处理，避免把
    ``\\r\\n`` 拆成半个编码字符；无 BOM 的 ANSI 文件直接在字节层保留原文。
    """
    enc, skip = _bom(raw)
    codec = _CODEC[enc]
    if skip:
        decoded = raw[skip:].decode(codec, errors="replace")
        nl = "\r\n" if "\r\n" in decoded else "\n"
        script_nl = _with_newline(script, nl)
        span = _block_span(decoded)
        if not decoded.strip():
            body = script_nl + nl
        elif span is not None:
            bi, ei = span
            head = decoded[:bi].rstrip()
            tail = decoded[ei:].lstrip("\r\n")
            parts = [p for p in (head, script_nl, tail) if p.strip()]
            body = nl.join(parts) + nl
        else:
            body = decoded.rstrip() + nl + nl + script_nl + nl
        return raw[:skip] + body.encode(codec, errors="replace")
    return _replace_block_bytes(raw, script)


def _remove_block_bytes(raw: bytes) -> bytes:
    """无 BOM 的 ANSI 文件：块外原文逐字节保留。"""
    begin = BEGIN.encode("ascii")
    end = END.encode("ascii")
    bi = raw.find(begin)
    ei = raw.find(end)
    if bi == -1 or ei <= bi:
        return raw
    head: bytes = raw[:bi].rstrip()
    tail: bytes = raw[ei + len(end):].lstrip(b"\r\n")
    parts: list[bytes] = [p for p in (head, tail) if p.strip()]
    if not parts:
        return b""
    nl: bytes = _line_ending(raw)
    return nl.join(parts) + nl


def _remove_block(raw: bytes) -> bytes:
    """字节级移除托管块；块外原文逐字节保留。"""
    enc, skip = _bom(raw)
    codec = _CODEC[enc]
    if skip:
        decoded = raw[skip:].decode(codec, errors="replace")
        span = _block_span(decoded)
        if span is None:
            return raw
        bi, ei = span
        head = decoded[:bi].rstrip()
        tail = decoded[ei:].lstrip("\r\n")
        parts = [p for p in (head, tail) if p.strip()]
        if not parts:
            # 文件里只有托管块：卸载后清空文件，不留下一个孤零零的 BOM
            return b""
        nl = "\r\n" if "\r\n" in decoded else "\n"
        body = nl.join(parts) + nl
        return raw[:skip] + body.encode(codec, errors="replace")
    return _remove_block_bytes(raw)


def _backup(path: Path) -> Path | None:
    """首次安装 / 卸载前备份原文件；返回备份路径（若生成）。

    同一秒内连续 install/uninstall 时时间戳会撞名：若直接覆盖，卸载时的备份
    会把「安装前原文件」的备份顶掉。这里追加序号直到得到新文件名。
    """
    if not path.exists():
        return None
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    backup = path.with_name(f"{path.name}.{stamp}.bak")
    serial = 1
    while backup.exists():
        backup = path.with_name(f"{path.name}.{stamp}-{serial}.bak")
        serial += 1
    backup.write_bytes(path.read_bytes())
    return backup


def _write_bytes(path: Path, raw: bytes, backup: Path | None) -> None:
    """写回配置；失败时用备份还原，不留半损坏的文件。"""
    try:
        path.write_bytes(raw)
    except OSError:
        if backup is not None and backup.exists():
            path.write_bytes(backup.read_bytes())
        raise


def _has_block(raw: bytes) -> bool:
    """文件里是否存在完整的托管块（BEGIN 与 END 都在且顺序正确）。"""
    enc, skip = _bom(raw)
    text = raw[skip:].decode(_CODEC[enc], errors="replace")
    return _block_span(text) is not None


def install(shell: str, *, target: Path | None = None) -> str:
    shell = shell.lower()
    if shell not in SCRIPTS:
        raise ValueError(f"不支持的 shell: {shell}（可选: {', '.join(SCRIPTS)}）")
    path = Path(target) if target else profile_path(shell)
    path.parent.mkdir(parents=True, exist_ok=True)
    raw = path.read_bytes() if path.exists() else b""
    first_time = not _has_block(raw)
    backup = _backup(path) if first_time else None
    _write_bytes(path, _replace_block(raw, SCRIPTS[shell]), backup)

    lines = [f"已安装自动翻译 hook → {path}"]
    if backup:
        lines.append(f"原文件已备份 → {backup}")
    lines.append("重新打开终端（或执行 source 对应配置文件）后生效。")
    if shell == "powershell":
        lines.append("提示：命令失败后输入 cuowu 即可打开交互导航。")
    return "\n".join(lines)


def uninstall(shell: str, *, target: Path | None = None) -> str:
    shell = shell.lower()
    path = Path(target) if target else profile_path(shell)
    if not path.exists():
        return f"未找到配置文件：{path}，无需卸载。"
    raw = path.read_bytes()
    if not _has_block(raw):
        return f"{path} 中没有找到 errsplain hook 块。"
    backup = _backup(path)
    _write_bytes(path, _remove_block(raw), backup)
    return f"已从 {path} 移除 errsplain hook。"


def status(shell: str, *, target: Path | None = None) -> str:
    shell = shell.lower()
    path = Path(target) if target else profile_path(shell)
    if not path.exists():
        return f"[{shell}] 配置文件不存在：{path}"
    if _has_block(path.read_bytes()):
        return f"[{shell}] 已安装：{path}"
    return f"[{shell}] 未安装：{path}"


def handle_hook_command(args: list[str]) -> int:
    """处理 `errsplain hook ...` 子命令，返回退出码。"""
    usage = (
        "用法：errsplain hook <命令> [shell]\n"
        "  install [bash|zsh|powershell]   自动检测并安装（可指定 shell）\n"
        "  uninstall [shell]               卸载\n"
        "  status [shell]                  查看安装状态\n"
        "  show [shell]                    打印配置片段，供手动粘贴\n"
        "\n不指定 shell 时自动检测当前环境。"
    )
    if not args or args[0] in ("-h", "--help", "help"):
        print(usage)
        return 0

    action = args[0].lower()
    shell = args[1].lower() if len(args) > 1 else detect_shell()

    try:
        if action == "install":
            print(install(shell))
            return 0
        if action == "uninstall":
            print(uninstall(shell))
            return 0
        if action == "status":
            if shell not in SCRIPTS:
                shell = detect_shell()
            for s in SCRIPTS:
                print(status(s, target=profile_path(s) if s != shell else None))
            return 0
        if action == "show":
            if shell not in SCRIPTS:
                print(f"不支持的 shell: {shell}", file=__import__("sys").stderr)
                return 2
            print(SCRIPTS[shell])
            return 0
    except ValueError as exc:
        print(f"错误：{exc}", file=__import__("sys").stderr)
        return 2

    print(f"未知 hook 命令：{action}\n\n{usage}")
    return 2
