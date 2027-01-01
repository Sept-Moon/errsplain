"""上下文感知：看当前目录像什么项目，给对应分类的词条一点排序优势。

只做「加分」，不做「过滤」：一条词条能不能命中，仍然完全由 matcher 的原文命中
和阈值决定；上下文只在已经命中的候选之间调整先后。探测错了最坏也只是把本来
排第二的词条提到第一，不会凭空造出答案，也不会把已经认出来的结果弄丢。

纯标准库、零依赖；探测结果按目录缓存，同一条命令里不会重复扫盘。
"""

from __future__ import annotations

import os
from functools import lru_cache

# 标记文件 -> 这个项目可能涉及的分类。文件名精确匹配（大小写不敏感）。
# 分类名必须和词库里的 category 对得上，对不上的名字永远匹配不到词条，无害。
_MARKERS: dict[str, tuple[str, ...]] = {
    # Node / 前端
    "package.json": ("node", "npm", "frontend", "typescript"),
    "package-lock.json": ("node", "npm"),
    "pnpm-lock.yaml": ("pnpm", "node"),
    "yarn.lock": ("yarn", "node"),
    "tsconfig.json": ("typescript", "node"),
    "vite.config.ts": ("frontend", "typescript"),
    "vite.config.js": ("frontend", "node"),
    "next.config.js": ("frontend", "node"),
    "nuxt.config.ts": ("nuxt", "frontend"),
    "svelte.config.js": ("svelte", "frontend"),
    "astro.config.mjs": ("astro", "frontend"),
    # JVM
    "pom.xml": ("java", "maven", "spring"),
    "build.gradle": ("java", "gradle", "spring", "kotlin"),
    "build.gradle.kts": ("java", "gradle", "spring", "kotlin"),
    # Python
    "requirements.txt": ("python",),
    "requirements-dev.txt": ("python",),
    "pyproject.toml": ("python", "poetry"),
    "poetry.lock": ("python", "poetry"),
    "uv.lock": ("python",),
    "pipfile": ("python",),
    "pipfile.lock": ("python", "pipenv"),
    "setup.py": ("python",),
    "setup.cfg": ("python",),
    "environment.yml": ("python", "conda"),
    "manage.py": ("python", "django"),
    # 其它语言
    "go.mod": ("go",),
    "go.sum": ("go",),
    "cargo.toml": ("rust",),
    "cargo.lock": ("rust",),
    "gemfile": ("ruby",),
    "composer.json": ("php",),
    "pubspec.yaml": ("dart", "mobile"),
    "pubspec.lock": ("dart", "mobile"),
    "package.swift": ("swift", "ios"),
    "podfile": ("swift", "ios"),
    "mix.exs": ("elixir",),
    "build.sbt": ("scala",),
    "project.clj": ("clojure",),
    "cabal.project": ("haskell",),
    "stack.yaml": ("haskell",),
    # C / C++ / 嵌入式
    "cmakelists.txt": ("c", "cpp"),
    "cmakepresets.json": ("c", "cpp"),
    "compile_commands.json": ("c", "cpp"),
    "makefile": ("c", "cpp"),
    "meson.build": ("c", "cpp", "meson"),
    "conanfile.txt": ("c", "cpp", "conan"),
    "vcpkg.json": ("c", "cpp", "vcpkg"),
    "platformio.ini": ("platformio", "mcu", "c", "cpp"),
    # 容器与运维
    "dockerfile": ("docker",),
    "docker-compose.yml": ("docker",),
    "docker-compose.yaml": ("docker",),
}

# 文件后缀 -> 分类。只看当前目录这一层的文件，不递归。
_EXTENSIONS: dict[str, tuple[str, ...]] = {
    ".py": ("python",),
    ".ipynb": ("python", "ml"),
    ".java": ("java",),
    ".kt": ("kotlin", "android"),
    ".go": ("go",),
    ".rs": ("rust",),
    ".c": ("c",),
    ".h": ("c",),
    ".cpp": ("cpp",),
    ".cc": ("cpp",),
    ".hpp": ("cpp",),
    ".cs": ("csharp",),
    ".js": ("node", "frontend"),
    ".jsx": ("node", "frontend"),
    ".mjs": ("node", "frontend"),
    ".ts": ("typescript",),
    ".tsx": ("typescript", "frontend"),
    ".vue": ("frontend", "nuxt"),
    ".svelte": ("svelte", "frontend"),
    ".php": ("php",),
    ".rb": ("ruby",),
    ".dart": ("dart", "mobile"),
    ".swift": ("swift", "ios"),
    ".lua": ("lua",),
    ".r": ("r",),
    ".jl": ("julia",),
    ".scala": ("scala",),
    ".groovy": ("groovy",),
    ".ex": ("elixir",),
    ".exs": ("elixir",),
    ".hs": ("haskell",),
    ".erl": ("erlang",),
    ".ml": ("ocaml",),
    ".cr": ("crystal",),
    ".rkt": ("racket",),
    ".zig": ("zig",),
    ".pl": ("perl",),
    ".f90": ("fortran",),
    ".pas": ("pascal",),
    ".sh": ("linux",),
    ".bat": ("windows",),
    ".cmd": ("windows",),
    ".ps1": ("windows",),
    ".sql": ("sql",),
    ".tf": ("terraform",),
    ".tex": ("latex",),
    ".ino": ("arduino", "mcu", "c"),
    ".uvprojx": ("arm", "mcu", "c"),
    ".uvproj": ("arm", "mcu", "c"),
    ".v": ("verilog",),
    ".sv": ("verilog",),
    ".vhd": ("vhdl",),
    ".vhdl": ("vhdl",),
    ".s": ("asm",),
    ".gd": ("godot",),
    ".uproject": ("unreal",),
    ".sln": ("csharp",),
    ".csproj": ("csharp",),
}

# 往上找几层父目录的标记文件：在子目录里跑命令时也能认出项目类型。
_PARENTS = 2

# 再往上找的层数上限：调用方传超大的 parents 时不能一路扫到盘符根目录，
# 缓存键也会被规范化，避免 10/100/1000 各自占一份缓存。
_MAX_PARENTS = 8

# 目录里最多扫多少个条目：家目录、下载目录动辄几千个文件，扫完纯属浪费。
_MAX_SCAN = 400

# 单个后缀最多计多少个文件：避免一个大目录里某种文件把权重刷爆。
_MAX_PER_EXT = 5

# 权重低于这个值的分类直接丢掉：Python 项目里孤零零一个 .js 文件，
# 不该让 node 压过 python。
_MIN_WEIGHT = 2

# 标记文件是强证据：出现一个就够。
_MARKER_WEIGHT = 3


def _enabled() -> bool:
    """环境变量 ERRSPLAIN_NO_CONTEXT=1 时整个上下文感知关掉。"""
    return os.environ.get("ERRSPLAIN_NO_CONTEXT", "").strip().lower() not in (
        "1",
        "true",
        "yes",
        "on",
    )


@lru_cache(maxsize=64)
def _detect(path: str, parents: int) -> frozenset[str]:
    weights: dict[str, int] = {}

    # 标记文件：当前目录 + 有限几层父目录
    base = path
    for _ in range(parents + 1):
        try:
            names = {name.lower() for name in os.listdir(base)}
        except OSError:
            names = set()
        for marker, cats in _MARKERS.items():
            if marker in names:
                for cat in cats:
                    weights[cat] = weights.get(cat, 0) + _MARKER_WEIGHT
        parent = os.path.dirname(base)
        if parent == base:  # 已经到盘符根目录
            break
        base = parent

    # 后缀：只看当前目录这一层
    counts: dict[str, int] = {}
    try:
        with os.scandir(path) as it:
            for index, item in enumerate(it):
                if index >= _MAX_SCAN:
                    break
                try:
                    is_file = item.is_file()
                except OSError:
                    continue
                if not is_file:
                    continue
                ext = os.path.splitext(item.name)[1].lower()
                if ext in _EXTENSIONS:
                    counts[ext] = min(counts.get(ext, 0) + 1, _MAX_PER_EXT)
    except OSError:
        pass
    for ext, count in counts.items():
        for cat in _EXTENSIONS[ext]:
            weights[cat] = weights.get(cat, 0) + count

    return frozenset(cat for cat, weight in weights.items() if weight >= _MIN_WEIGHT)


def detect_stack(
    cwd: str | os.PathLike[str] | None = None, *, parents: int = _PARENTS
) -> frozenset[str]:
    """返回当前目录暗示的分类集合；探测不到、被关掉或出错都返回空集。

    ``parents`` 是往上找几层父目录的标记文件：默认 2 层，在子目录里跑命令也能
    认出项目类型；传 0 则只看当前目录这一层。负数按 0 处理，超过 8 层按 8
    层封顶，避免一次误传就扫描整条祖先链。
    """
    if not _enabled():
        return frozenset()
    try:
        target = os.fspath(cwd) if cwd is not None else os.getcwd()
        try:
            层数 = int(parents)
        except (TypeError, ValueError, OverflowError):
            层数 = _PARENTS
        层数 = max(0, min(层数, _MAX_PARENTS))
        return _detect(os.path.abspath(target), 层数)
    except (OSError, ValueError):
        return frozenset()


def clear_cache() -> None:
    """清空探测缓存（测试或长时间运行的进程里用）。"""
    _detect.cache_clear()
