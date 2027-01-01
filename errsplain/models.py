"""词条数据模型与校验。"""

from __future__ import annotations

import re
from collections.abc import Sequence
from typing import Any, NamedTuple

# 反引号里的片段：`pip install xxx`
_CODE_SPAN = re.compile(r"`([^`\n]+)`")

# 首词在这张表里、且后面还带参数，才算一条能直接敲的命令。
# 只收「真的是可执行程序」的名字：if / for / let / SHOW / INSERT 这类代码与
# SQL 关键字一律不收，否则会把代码片段当命令给出去，复制出去跑不通。
_COMMAND_HEADS = frozenset(
    """
    python python3 py pip pip3 pipx npm npx node yarn pnpm bun deno git docker
    docker-compose kubectl helm mvn mvnw gradle gradlew go cargo rustup javac java
    gcc g++ cc clang clang++ cmake make ninja meson dotnet nuget composer bundle gem
    brew apt apt-get yum dnf pacman sudo chmod chown chgrp ls cd cp mv rm mkdir cat
    echo export set setx unset source which curl wget ssh scp systemctl journalctl ps
    kill netstat ss taskkill ipconfig netsh ping psql mysql mysqladmin sqlite3
    redis-cli mongo mongosh cypher-shell hive spark-submit terraform ansible conda
    mamba poetry uv pipenv virtualenv jupyter pytest tox black ruff mypy eslint
    prettier tsc vite next nuxt webpack jest vitest php ruby perl lua swift xcodebuild
    xcode-select pod sbt mix iex stack cabal ghc ghc-pkg ocaml opam dune zig crystal
    shards racket erl groovy aws gcloud az vercel netlify wrangler firebase pm2 nginx
    apachectl certbot openssl keytool adb fastboot pio platformio arduino-cli openocd
    esptool pyinstaller nuitka choco scoop winget wsl powershell pwsh cmd reg sc
    msiexec df du lsof telnet dmesg find mount umount flutter dart grep sed awk
    dos2unix bash sh fuser file ldd su lsattr chattr chcon tar unzip zip head tail
    sort uniq wc diff env whoami hostname date nohup tmux screen ssh-keygen gpg
    """.split()
)

_CJK_RANGE = "\u4e00-\u9fff"
# 命令后面紧跟着中文、占位符或句读，说明这句话还没说完——命令多半被截断了
_SENTENCE_AHEAD = re.compile(f"[{_CJK_RANGE}<（）、，。；：！？,.;:!?]")

# 正文里的裸命令：首词在白名单，后面跟 1~8 个不含中文与中文标点的参数。
# 前面紧挨着字母/数字/路径分隔符的不算（`my-python`、`/usr/bin/python` 里的那个）。
_PROSE_COMMAND = re.compile(
    r"(?<![\w./\\-])("
    + "|".join(re.escape(h) for h in sorted(_COMMAND_HEADS, key=len, reverse=True))
    + r")((?:[ \t]+[^\s"
    + _CJK_RANGE
    + r"，。；：、（）【】“”‘’]+){1,8})"
)

# 这些词后面必须跟参数：命令被中文占位符截断时，末词落在表里就说明缺了一半
_NEEDS_ARG = frozenset(
    """
    install add pull rm remove delete start stop restart run exec logs log check ls
    list update upgrade import export restore checkout clone commit create set get
    search uninstall history rollback force-unlock why-not package findstr localhost
    traceroute source
    """.split()
)
# 这些开关后面必须跟值
_NEEDS_VALUE = frozenset(
    """
    -a -p -u -w -o -f -n -m -e -i -t -c -b -g -r -s -d -k -l -x -y -z -j -q
    -cp -classpath -C -R -M -File -U -P -G -S -T -run --run --name --user --password
    --email --host --port --file --path --dir --tag --message --title --version --as
    --tenant --profile --output --config --set --env
    """.split()
)
# `-h` 在 df / du / ls 里是「人类可读」，不吃参数；只有这些命令的 -h 是主机名
_HOST_FLAG_HEADS = frozenset(
    """
    psql mysql mysqldump mongo mongosh redis-cli ssh scp curl telnet ftp smbclient
    """.split()
)
# 这些命令至少要两个操作数（用户/权限 + 路径），被截断时只剩一个就说明缺了一半
_NEEDS_TWO_OPERANDS = frozenset({"chown", "chgrp", "chmod"})
# 这些命令必须带网址，被截断后没有 :// 就说明网址被吃掉了
_NEEDS_URL = frozenset({"curl", "wget"})
# 这些词本身就是占位符，原样复制出去没用
_PLACEHOLDER_WORDS = frozenset({"URL", "url", "XXX", "xxx", "..."})
# 命令以这些字符结尾，说明还没写完
_TRAILING_JUNK = frozenset("<>=|-&:,;([{/")
# 正文里混进来的箭头、书名号，以及「A / B」这种并列写法
_JUNK_CHARS = frozenset("→』「」【】")
# 末词带点时，只有这些扩展名才像「一个完整的文件名」，否则多半是被截断的配置键
_FILE_EXT = frozenset(
    """
    sh py js json txt pem log csv md yml yaml toml ini cfg exe bat ps1 jar class c cpp
    h java go rs ts tsx jsx vue html css xml sql db sqlite lock mod sum env
    """.split()
)


# 尖括号占位：<包名>、<版本号>、URL 里的 <token>
_ANGLE_PLACEHOLDER = re.compile(r"<[^<>\s]*>")

# 终端 / REPL 提示符前缀：`$`、`#`、`>>>`、`PS>`、`PS C:\...>`、`C:\...>`
_PROMPT_PREFIX = re.compile(
    r"^(?:\$|#|>>>|PS(?:\s+[^>\n]*)?>|[A-Za-z]:\\[^>\n]*>)\s+",
    re.IGNORECASE,
)

# 命令前的临时环境变量赋值，如 `NODE_OPTIONS=--openssl-legacy-provider npm run build`
_ENV_ASSIGN = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*=")


def _command_head(parts: list[str]) -> str:
    """取命令真正的可执行文件名，跳过 `FOO=bar` 这类前置环境变量赋值。"""
    index = 0
    while index < len(parts) and _ENV_ASSIGN.match(parts[index]):
        index += 1
    if index >= len(parts):
        return ""
    return parts[index].lower().lstrip("./\\")


def _has_placeholder(cmd: str) -> bool:
    """命令里是否带中文占位、尖括号占位或 xxx 这类跑不通的占位符。

    刻意只拦真正的占位符：`package>=1.2`、`"xlrd<2"` 里的比较符号是合法参数，
    不能因为出现 < 或 > 就误杀。
    """
    if any("\u4e00" <= ch <= "\u9fff" for ch in cmd):
        return True
    if _ANGLE_PLACEHOLDER.search(cmd):
        return True
    return any(
        t in _PLACEHOLDER_WORDS or "xxx" in t.lower() for t in cmd.split()
    )


def extract_commands(fixes: Sequence[str]) -> tuple[str, ...]:
    """从「修法」句子里抽出可以直接执行的命令（保序、去重）。

    两条来源：
    1. 反引号里的片段——作者已经标好了，通常原样收；但带中文占位
       （`pip install 包名`）、尖括号占位（`<包名>`）或 xxx 的照样拒收。
    2. 正文里的裸命令——「查看占用：df -h 看磁盘」这种没加反引号的。

    宁可少给也不给一条跑不通的：正文里的命令如果被中文占位符顶掉了尾巴
    （`netstat -ano | findstr 端口号` 只抽到 `findstr`），一律拒收。
    """
    out: list[str] = []
    for line in fixes:
        for match in _CODE_SPAN.finditer(line):
            # 文档/终端教程常把命令写成 `$ pip install ...`、`# apt ...`、
            # `>>> pip install ...` 或 PowerShell 的 `PS C:\> ...`；
            # 行首提示符不是命令的一部分，复制到终端会报 command not found。
            cmd = _PROMPT_PREFIX.sub("", match.group(1).strip()).strip()
            if not cmd or len(cmd) > 200:
                continue
            if _has_placeholder(cmd):
                continue
            parts = cmd.split()
            if len(parts) < 2:
                continue
            if _command_head(parts) not in _COMMAND_HEADS:
                continue
            if cmd not in out:
                out.append(cmd)

        plain = _CODE_SPAN.sub(" ", line.replace("\u00a0", " "))
        for match in _PROSE_COMMAND.finditer(plain):
            cmd = (match.group(1) + match.group(2)).strip()
            # 省略号是「这里还有东西」的占位符，不是命令的一部分
            if cmd.endswith(("...", "…")) or "..." in cmd.split():
                continue
            # 句读粘在最后一个词上（`df -h.`）就剥掉；`black .` 的那个点是参数，别动
            if cmd.split()[-1] != ".":
                cmd = cmd.rstrip(".,;:").strip()
            if len(cmd.split()) < 2 or len(cmd) > 200:
                continue
            if _has_placeholder(cmd) or not _looks_runnable(cmd):
                continue
            tail = plain[match.end() :].lstrip()
            if tail and _SENTENCE_AHEAD.match(tail[0]) and not _tail_is_enough(cmd):
                continue
            if cmd not in out:
                out.append(cmd)
    return tuple(out)


def _looks_runnable(cmd: str) -> bool:
    """命令本身是否完整：全是可见 ASCII、引号括号配平、结尾没被截断。"""
    if not cmd or not all(" " <= ch <= "~" for ch in cmd):
        return False
    tokens = cmd.split()
    if not tokens:
        return False
    if "=" in tokens or any(t in _PLACEHOLDER_WORDS for t in tokens):
        return False
    head = tokens[0].lower().lstrip("./\\")
    # chown / chmod 这类命令天生要两个操作数，curl / wget 天生要网址——
    # 这两条跟有没有被截断无关，缺了就是一条跑不通的命令
    if head in _NEEDS_TWO_OPERANDS and sum(1 for t in tokens if not t.startswith("-")) < 3:
        return False
    if head in _NEEDS_URL and "://" not in cmd:
        return False
    if any(ch in _JUNK_CHARS for ch in cmd) or " / " in cmd:
        return False
    if cmd.count('"') % 2 or cmd.count("'") % 2:
        return False
    if cmd.count("(") != cmd.count(")") or cmd.count("[") != cmd.count("]"):
        return False
    if cmd[-1] in _TRAILING_JUNK:
        return False
    return not any(token.startswith("<") or token in {"<", ">"} for token in cmd.split())


def _tail_is_enough(cmd: str) -> bool:
    """被中文占位符截断时，剩下的尾巴自己够不够成一条完整命令。

    `df -h` 够（`-h` 不吃参数），`pip install` 不够（包名被吃掉了）。
    """
    parts = cmd.split()
    last = parts[-1]
    head = parts[0].lower().lstrip("./\\")
    if last in _NEEDS_ARG or last in _NEEDS_VALUE:
        return False
    if last.lower() in _COMMAND_HEADS:
        # 末词又是个命令名，说明它的子命令被占位符吃掉了（`sudo pip`、`go test -run`）
        return False
    if last == "-h" and head in _HOST_FLAG_HEADS:
        return False
    if last.startswith(("$", "+")) or last.isdigit():
        return False
    if last.startswith("/"):
        # Windows 开关（/PID、/F）后面要跟值；路径和通配符（/*、/var/log/x）不算
        if "*" not in last and "/" not in last[1:] and len(last) <= 6:
            return False
    if last[0] in "'\"" or "://" in last:
        return False
    if "." in last and "/" not in last:
        return last.rsplit(".", 1)[-1].lower() in _FILE_EXT
    return True


class Entry(NamedTuple):
    """一条报错词条。

    id:       唯一标识，小写字母/数字/连字符
    category: 分类，如 git / python / npm / docker / linux / node / rust / java / general
    title:    一句话说明「这是什么问题」
    patterns: 用于匹配的原文片段（保留原始大小写与符号）
    meaning:  人话解释：到底发生了什么
    causes:   「最常见原因」列表
    fixes:    「怎么修」步骤列表（可含命令行）
    tags:     搜索关键词，提高命中率
    note:     可选的补充说明 / 注意事项
    commands: 可选，直接可执行的命令；不写就从 fixes 里保守地抽
    aliases:  可选，2~3 个字的中文口语说法（"段错误""死循环"）。这类短语短于
              pattern 的长度下限、不能当 pattern 用，但学生就是这么打的；
              只在查询几乎就是这条别名时才算命中（见 matcher 的别名规则）

    用 NamedTuple 而不是 dataclass：后者会拉起 inspect / ast / dis 一整条
    导入链（实测 ~16ms），只为两个数据类不值得。
    """

    id: str
    category: str
    title: str
    patterns: tuple[str, ...]
    meaning: str
    causes: tuple[str, ...] = ()
    fixes: tuple[str, ...] = ()
    tags: tuple[str, ...] = ()
    note: str = ""
    commands: tuple[str, ...] = ()
    aliases: tuple[str, ...] = ()

    @classmethod
    def from_dict(cls, raw: dict[str, Any]) -> "Entry":
        return cls(
            id=str(raw["id"]),
            category=str(raw.get("category", "general")),
            title=str(raw["title"]),
            patterns=tuple(str(p) for p in raw.get("patterns", [])),
            meaning=str(raw["meaning"]),
            causes=tuple(str(c) for c in raw.get("causes", [])),
            fixes=tuple(str(f) for f in raw.get("fixes", [])),
            tags=tuple(str(t) for t in raw.get("tags", [])),
            note=str(raw.get("note", "")),
            commands=tuple(str(c).strip() for c in raw.get("commands", [])),
            aliases=tuple(str(a) for a in raw.get("aliases", [])),
        )

    def runnable_commands(self) -> tuple[str, ...]:
        """可以直接复制去执行的命令。

        词条里显式写了 `commands` 就用它（可以是 fixes 里没有的命令）；没写
        就从「修法」句子的反引号里保守地抽，抽不到就返回空——宁可不给，
        也不给一条跑不通的假命令。
        """
        if self.commands:
            # 防御式处理：显式 commands 是给终端一键复制的，空串、多行文本、
            # NUL 或重复项都不能混进来（正常加载的词库已经过 validate_entry）。
            safe: list[str] = []
            for item in self.commands:
                if not isinstance(item, str):
                    continue
                cleaned = item.strip()
                if not cleaned or any(ch in cleaned for ch in "\x00\r\n"):
                    continue
                if cleaned not in safe:
                    safe.append(cleaned)
            return tuple(safe)
        return extract_commands(self.fixes)

    def headline_pattern(self) -> str:
        """展示用的主要 pattern：去掉锚定标记 `^`。

        `^` 是给匹配器看的语法，不是报错原文的一部分，渲染时不能带给用户。
        """
        head = self.patterns[0] if self.patterns else ""
        return head[1:] if head.startswith("^") else head

    def searchable_text(self) -> str:
        """把所有可匹配文本拼成一个归一化字符串。"""
        parts = [
            self.title,
            *self.patterns,
            self.meaning,
            *self.tags,
            *self.aliases,
            self.id,
        ]
        return normalize(" ".join(parts))


_ID_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")

# 别名里不许出现的泛词：这种词谁都会打，放进别名等于让所有词条一起命中。
_BANNED_ALIASES = frozenset(
    {
        "错误", "失败", "报错", "问题", "异常", "无法", "不能",
        "怎么办", "为什么", "怎么回事", "帮我看看",
    }
)


def validate_entry(raw: dict[str, Any]) -> list[str]:
    """返回该词条的问题列表；空列表表示合法。"""
    errors: list[str] = []
    for key in ("id", "title", "patterns", "meaning"):
        if key not in raw:
            errors.append(f"缺少必填字段: {key}")

    if "id" in raw and (
        not isinstance(raw["id"], str) or not _ID_RE.match(raw["id"])
    ):
        errors.append(f"id 不合法（应小写字母/数字/连字符）: {raw['id']!r}")
    for key in ("title", "meaning"):
        if key in raw and (
            not isinstance(raw[key], str) or not raw[key].strip()
        ):
            errors.append(f"{key} 必须是非空字符串")
    if "category" in raw and (
        not isinstance(raw["category"], str) or not raw["category"].strip()
    ):
        errors.append("category 必须是非空字符串")
    if "note" in raw and not isinstance(raw["note"], str):
        errors.append("note 必须是字符串")
    if "commands" in raw:
        items = raw["commands"]
        if not isinstance(items, list):
            errors.append("commands 必须是数组")
        elif not all(isinstance(item, str) and item.strip() for item in items):
            errors.append("commands 的元素必须是非空字符串")
        elif any("\x00" in item or "\r" in item or "\n" in item for item in items):
            # 显式命令是要一键复制去终端执行的，换行/NUL 会让复制结果直接跑坏。
            errors.append("commands 的元素必须是单行文本，不能包含换行或 NUL")

    if "patterns" in raw:
        items = raw["patterns"]
        if not isinstance(items, list):
            errors.append("patterns 必须是数组")
        elif not all(isinstance(item, str) for item in items):
            errors.append("patterns 的元素必须是字符串")
        elif not items:
            errors.append("patterns 必须是非空数组")
        else:
            # 只归一化一次：原先三个 any/all 会反复调用 normalize（正则替换，挺贵）。
            空串 = False
            非锚定太短 = False
            锚定太短 = False
            for item in items:
                if not item.strip():
                    空串 = True
                    break
                if "\x00" in item:
                    空串 = True
                    break
                归一 = normalize(item)
                if item.startswith("^"):
                    # 锚定 pattern（`^` 开头）只做整句比较，不会当子串到处误命中，
                    # 所以不适用「≥4 字符」这条下限——像「死锁」这种两字短语，
                    # 整句锚定恰恰是最精确的写法。只要求去掉 `^` 后非空。
                    if len(归一.lstrip("^")) < 2:
                        锚定太短 = True
                        break
                elif len(归一) < 4:
                    非锚定太短 = True
                    break
            if 空串:
                errors.append("patterns 中不能有空字符串")
            elif 非锚定太短:
                errors.append("patterns 归一化后长度不能短于 4 个字符")
            elif 锚定太短:
                errors.append("锚定 pattern（^ 开头）去掉 ^ 后不能短于 2 个字符")

    for key in ("causes", "fixes", "tags"):
        if key not in raw:
            continue
        items = raw[key]
        if not isinstance(items, list):
            errors.append(f"{key} 必须是数组")
            continue
        if not all(isinstance(item, str) for item in items):
            errors.append(f"{key} 的元素必须是字符串")

    if "aliases" in raw:
        items = raw["aliases"]
        if not isinstance(items, list):
            errors.append("aliases 必须是数组")
        elif not all(isinstance(item, str) and item.strip() for item in items):
            errors.append("aliases 的元素必须是非空字符串")
        else:
            for item in items:
                归一 = normalize(item)
                if len(归一) < 2:
                    errors.append(f"aliases 归一化后长度不能短于 2 个字符: {item!r}")
                elif 归一 in _BANNED_ALIASES:
                    errors.append(f"aliases 太泛化，任何报错都会命中: {item!r}")
    return errors


# 匹配前的 ANSI 控制序列清理：不只 SGR 颜色（ESC[...m），还包括清行/隐藏光标等
# CSI、OSC 标题与超链接、以及 DCS/单字符 Fe 转义。真实终端里复制出的报错常带
# `ESC[2K`、`ESC[?25l`、链接 OSC，留着会打断原文命中并污染显示宽度。
_ANSI_RE = re.compile(
    r"\x1b\][^\x07\x1b]*(?:\x07|\x1b\\)"
    r"|\x1b[P^_][^\x1b]*(?:\x1b\\)"
    r"|\x1b\[[0-?]*[ -/]*[@-~]"
    r"|\x1b[@-_]"
)

# 从网页、聊天软件复制报错时常混入的不可见格式字符：软连字符、零宽空格、
# 方向控制、词连接符、不可见运算符与变体选择符。肉眼看不见，却会把
# `ModuleNotFoundError` 劈成两段导致匹配失败。\s 不包含它们，需单独移除。
_ZERO_WIDTH_RE = re.compile(
    "[\u00ad\u061c\u180e\u200b-\u200f\u202a-\u202e"
    "\u2060-\u2064\u2066-\u206f\ufeff\ufe00-\ufe0f]"
)


def normalize(text: str) -> str:
    """归一化文本，用于匹配：去 ANSI 与零宽字符、转小写、压空白。"""
    text = _ANSI_RE.sub("", text)
    text = _ZERO_WIDTH_RE.sub("", text)
    text = text.lower()
    text = re.sub(r"\s+", " ", text)
    return text.strip()
