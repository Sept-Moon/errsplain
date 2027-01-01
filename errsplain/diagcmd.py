"""`errsplain diagnose`：只做现场诊断，不做词库翻译。"""

from __future__ import annotations

import argparse
import os
import sys

from .diagnose import diagnose, has_checkable, render


def handle_diagnose_command(args: list[str]) -> int:
    parser = argparse.ArgumentParser(
        prog="errsplain diagnose",
        description="现场诊断：去你机器上实际检查模块/端口/路径/命令的真实状态。纯只读。",
        epilog="示例:\n"
        "  errsplain diagnose \"ModuleNotFoundError: No module named 'flask'\"\n"
        "  errsplain diagnose \"listen EADDRINUSE :::3000\"\n"
        "  cat build.log | errsplain diagnose",
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument("error", nargs="*", help="要诊断的报错文本")
    parser.add_argument("--file", "-f", help="从文件读取报错（传 - 表示从标准输入读取）")
    parser.add_argument("--stdin", action="store_true", help="强制从标准输入读取")
    parser.add_argument("--no-color", action="store_true", help="禁用颜色输出")
    parser.add_argument("--json", action="store_true", help="以 JSON 输出诊断结果，方便脚本处理")
    opts = parser.parse_args(args)
    if opts.stdin and opts.file == "-":
        print("--stdin 与 --file - 都在读取标准输入，请只保留其中一个。", file=sys.stderr)
        return 2
    use_color = (
        not getattr(opts, "no_color", False)
        and sys.stdout.isatty()
        and "NO_COLOR" not in os.environ
    )
    from .cli import Palette

    p = Palette(use_color)

    parts: list[str] = []
    if opts.error:
        parts.append(" ".join(opts.error))
    if opts.file:
        if opts.file == "-":
            # 与主命令 --file - 保持一致
            parts.append(sys.stdin.read())
        else:
            from .textio import read_report_file

            try:
                parts.append(read_report_file(opts.file))
            except (OSError, ValueError) as exc:
                # ValueError：路径含 NUL 字节等非法路径
                print(f"读取文件失败：{exc}", file=sys.stderr)
                return 2
    if opts.stdin:
        parts.append(sys.stdin.read())
    if not parts and not sys.stdin.isatty():
        parts.append(sys.stdin.read())

    text = "\n".join(parts).strip()
    if not text:
        print("请提供要诊断的报错文本。示例：errsplain diagnose \"No module named 'flask'\"",
              file=sys.stderr)
        return 1

    findings = diagnose(text)
    if opts.json:
        import json

        reconfigure = getattr(sys.stdout, "reconfigure", None)
        if callable(reconfigure):
            try:
                reconfigure(encoding="utf-8", errors="replace")
            except (OSError, ValueError):
                pass
        payload = [
            {"title": f.title, "value": f.value, "hint": f.hint, "ok": f.ok}
            for f in findings
        ]
        print(json.dumps({"findings": payload}, ensure_ascii=False, indent=2))
        return 0 if findings else 1
    if not findings:
        print("这段报错里没有可实地检查的具体对象（模块名 / 端口 / 路径 / 命令 / 域名）。")
        if not has_checkable(text):
            print("可以试试直接翻译：errsplain \"你的报错\"")
        return 1

    print(render(findings, palette=p))
    print()
    return 0
