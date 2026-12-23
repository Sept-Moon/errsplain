<div align="center">

<img src="docs/banner.gif" alt="errsplain" width="100%" />

<p>
  <a href="https://github.com/Sept-Moon/errsplain/actions/workflows/test.yml">
    <img src="https://github.com/Sept-Moon/errsplain/actions/workflows/test.yml/badge.svg" alt="CI" />
  </a>
  &nbsp;|&nbsp;
  <a href="https://github.com/Sept-Moon/errsplain">
    <img src="https://img.shields.io/badge/GitHub-181717?style=flat-square&logo=github&logoColor=white" alt="GitHub" />
  </a>
</p>

<p align="center">
  <a href="https://github.com/Sept-Moon/errsplain/stargazers">
    <img src="https://img.shields.io/github/stars/Sept-Moon/errsplain?style=for-the-badge&logo=github" alt="Stars" />
  </a>
  <a href="./LICENSE">
    <img src="https://img.shields.io/badge/License-MIT-blue.svg?style=for-the-badge" alt="MIT License" />
  </a>
  <a href="https://github.com/Sept-Moon/errsplain/releases">
    <img src="https://img.shields.io/github/v/release/Sept-Moon/errsplain?style=for-the-badge&label=版本&color=0077B6" alt="版本" />
  </a>
</p>

<p align="center">
  <a href="https://github.com/Sept-Moon/errsplain/network/members">
    <img src="https://img.shields.io/github/forks/Sept-Moon/errsplain?style=for-the-badge&logo=github&color=orange" alt="Forks" />
  </a>
  <a href="https://github.com/Sept-Moon/errsplain/issues">
    <img src="https://img.shields.io/github/issues/Sept-Moon/errsplain?style=for-the-badge&color=F48D73" alt="Issues" />
  </a>
  <a href="https://github.com/Sept-Moon/errsplain/graphs/contributors">
    <img src="https://img.shields.io/github/contributors/Sept-Moon/errsplain?style=for-the-badge&color=2088FF" alt="Contributors" />
  </a>
  <a href="https://github.com/Sept-Moon/errsplain/commits/main">
    <img src="https://img.shields.io/github/last-commit/Sept-Moon/errsplain?style=for-the-badge&color=blueviolet" alt="Last Commit" />
  </a>
</p>

<p align="center">
  <img src="https://img.shields.io/badge/Python-3.9+-3776AB?style=for-the-badge&logo=python&logoColor=white" alt="Python" />&nbsp;
  <img src="https://img.shields.io/badge/PySide6-202355?style=for-the-badge&logo=qt&logoColor=white" alt="PySide6" />&nbsp;
  <img src="https://img.shields.io/badge/依赖-纯标准库-2A9D8F?style=for-the-badge" alt="纯标准库" />&nbsp;
  <img src="https://img.shields.io/badge/运行-纯离线-6C757D?style=for-the-badge" alt="纯离线" />&nbsp;
  <img src="https://img.shields.io/badge/界面-CLI%20%2F%20桌面端-8257E5?style=for-the-badge" alt="CLI / 桌面端" />
</p>

**不止告诉你「大概是什么问题」，还去你机器上查「现在到底是什么状态」。**

纯离线 · 零第三方运行时依赖 · 中英双语 · 命令行管道 / 剪贴板 / 常驻监听 · 另有 Windows 图形桌面端 · 可扩展词库

<sub>Translate cryptic error messages into plain language — offline, zero-dependency, CLI & desktop.</sub>

<p align="center">
  <a href="https://github.com/Sept-Moon/errsplain/issues">反馈 Issue</a> ·
  <a href="CONTRIBUTING.md">参与贡献</a> ·
  <a href="CHANGELOG.md">更新日志</a> ·
  <a href="https://github.com/Sept-Moon/errsplain/releases">Releases</a> ·
  <a href="https://github.com/Sept-Moon/errsplain">GitHub 主页</a>
</p>

> 纯离线、不上传报错：除诊断里可选的 DNS / 证书有效期检查外不发起网络请求，不需要账号或 API Key。

</div>

![报错翻译主界面（深色）](docs/screenshot-translate.png)

## ✨ 亮点

| 能力 | 说明 |
| --- | --- |
| 🔌 **纯离线** | 不联网、不上传报错、不需要账号或 API Key，内网、飞机上、涉密环境都能用 |
| 🩺 **现场诊断** | 只读检查模块、端口、路径、命令、环境变量、域名等，给出可复制的修复命令 |
| 🌐 **中英双语** | 记不住英文原文也能查，中文双字组比对，不依赖分词库 |
| 📚 **2136 词条** | 覆盖 171 个分类，1331 条真实报错回归用例守护 |
| 🖥️ **双端形态** | 命令行管道 / 剪贴板 / 常驻监听，另有 Windows 图形桌面端 |
| 🧩 **可扩展** | 支持私有词条覆盖内置，词库欢迎 PR 补充 |

## 📸 界面一览

报错翻译主界面：贴入或粘贴报错，给出中文解释、原因和可复制的修复命令（浅色主题，另有深色一套）。

![报错翻译主界面（浅色）](docs/screenshot-translate-light.png)

截图翻译：框选屏幕上的报错，OCR 识别纠错后直接给出结论。

![截图翻译页面](docs/screenshot-capture.png)

历史：最近翻译过的记录可按关键词搜索，点一条重新打开。

![历史记录页面](docs/screenshot-history.png)

犯错不可怕，看不懂报错才可怕。`errsplain` 让一段 `fatal: refusing to merge unrelated histories` 变成：

> Git 发现你要合并的两个分支从没有任何一次共同的提交，出于安全考虑拒绝合并。
> **最常见的原因**：本地 `git init` 了一个新仓库，却想直接 pull 一个已有的远端仓库。
> **怎么修**：确认无误后 `git pull origin main --allow-unrelated-histories`……

而 `errsplain diagnose` 更进一步——它会真的去检查你的环境：

```bash
$ errsplain diagnose "ModuleNotFoundError: No module named 'flask'"

  ── 现场诊断（基于你本机的实际状态）──
  模块 flask：❌ 当前解释器里没有这个模块
    → 安装它：python.exe -m pip install flask
  当前 Python：C:\...\python.exe
              版本 3.13.14（可能是系统/全局 Python）
```

不是"可能装到别的环境了"，而是**你的 Python 是哪个、这个模块确实没有、该敲什么命令**。

一切都在本地完成。不联网（除 DNS/证书检查）、不上传你的报错、不需要账号、不需要 API Key。

## 为什么做这个

新手遇到报错的三条路：问 AI（要联网、要把代码贴出去）、搜搜索引擎（前五条全是广告）、问同事（要看人脸色）。

`errsplain` 是第四条：**对着终端一管道，立刻得到中文人话解释和可复制的修复命令**。快、私密、离线可用。部署在内网、飞机上、涉密环境里都没问题。

## 安装

需要 Python 3.9+（几乎每台开发机都有）。

```bash
# 方式一：从 GitHub 直接安装（推荐，需要 Git）
python -m pip install "git+https://github.com/Sept-Moon/errsplain.git"
errsplain "你的报错"

# 方式二：克隆源码后安装
git clone https://github.com/Sept-Moon/errsplain.git
cd errsplain
python -m pip install .
errsplain "你的报错"

# 方式三：直接跑，零安装
git clone https://github.com/Sept-Moon/errsplain.git
cd errsplain
python -m errsplain "你的报错"
```

没有任何第三方运行时依赖。真的没有。

### 最省事的用法

装完会同时得到 `errsplain` 和短别名 `es`。日常根本不用带参数：

1. `Ctrl+C` 复制报错（编辑器、终端里都行）
2. 敲 `es`，回车

它会自己去读剪贴板，然后**直接打开交互界面**。剪贴板是空的就打印一行提示，不会停在那儿等你粘贴。
带上报错原文（`es "Module not found"`）则照旧走静态输出，不进界面。

> 自行构建 wheel 并从本地安装（`build` 只用于开发构建，不是运行时依赖）：
> ```bash
> python -m pip install build
> python -m build
> python -m pip install dist/errsplain-*-py3-none-any.whl
> ```

## 用法

### 直接贴报错

```bash
$ errsplain "fatal: refusing to merge unrelated histories"

找到 1 条相关解释：

  [1] Git 拒绝合并两个没有共同祖先的历史
      分类 git  相关度 高 (96%)

  这是什么意思  Git 发现这两个分支从没有共同提交，出于安全考虑拒绝合并……

  最常见的原因
    1. 本地 git init 了一个新仓库，却想 pull 一个已有远端仓库
  ...
```

### 交互式浏览（真实终端）

想在结果之间切换、按需展开详情，而不是一次滚动一大屏？加 `-i`：

```bash
errsplain -i "ModuleNotFoundError: No module named 'flask'"
errsplain -i --diagnose "你的报错"  # 启动后直接停在现场诊断页
```

交互界面是**分页**的，一页只干一件事：

```
列表  ──Enter──▶  详情  ──Esc──▶  列表
  │                  │
  └──────D───────────┴──▶  诊断  ──Esc──▶  列表
```

- **列表页**：所有候选一行一条，右边是分类和相关度，`↑↓` 选择；
- **详情页**：`Enter` 进入，默认只给「一句话 + 前 3 条修法 + 一句提醒」，一屏读完；要看全部原因和剩余步骤按 `E`；
- **诊断页**：任意页按 `D` 进入，只读检查你的模块、端口、路径和命令，每条检查压成两行；
- **帮助页**：`?` 随时打开。

`Esc` 在详情页、诊断页是「返回上一层」，在列表页是「退出」——不会误退。仍只使用 Python 标准库，不引入 curses 或第三方 TUI 依赖。

| 按键 | 列表页 | 详情页 / 诊断页 |
|---|---|---|
| `↑` / `↓` | 选择候选 | 滚动正文 |
| `←` / `→` | 切换候选 | 上一条 / 下一条详情 |
| `Enter` | 进入详情 | 看下一条 / 从诊断页返回 |
| `E` | — | 展开全部原因和剩余步骤 |
| `Esc` | 退出 | 返回列表 |
| `D` | 进诊断页 | 进诊断页 |
| `PgUp` / `PgDn`、`Home` / `End` | — | 整屏滚动、跳到开头或末尾 |
| `?` | 帮助 | 帮助 |
| `Q` | 退出 | 退出 |

交互模式需要 stdin/stdout 都连接真实终端；脚本、管道和 `--json` 仍使用原有非交互输出。

装了 PowerShell hook 后，命令报错后直接输入 `cuowu` 也能进入这个界面，见下文。

### 从管道读（最常用）

把命令的报错直接管道进来——这才是日常的姿势：

```bash
npm install 2>&1 | errsplain
python manage.py runserver 2>&1 | errsplain
git push 2>&1 | errsplain --category git
```

或者直接读日志文件：

```bash
errsplain --file build.log
```

### 用中文问

不记得英文原文也能查。中文按**双字组**与词条的标题、关键词比对，不依赖分词库，仍是零依赖：

```bash
$ errsplain "内存溢出"      # → Java 堆内存溢出
$ errsplain "端口被占用"    # → 端口占用那一组词条
$ errsplain "磁盘空间不足"  # → 磁盘写满
```

夹着数字的说法同样能命中，`"端口 8080 被占用"` 里的 `8080` 不会把中文切碎。

### 其他

```bash
errsplain --list                  # 看看目前收录了哪些报错
errsplain --stats                 # 词库统计
errsplain -c python "找不到模块"   # 限定分类搜索
errsplain --json "Module not found"   # JSON 输出，接脚本用
errsplain --diagnose "你的报错"    # 翻译 + 现场诊断
errsplain --json --diagnose "你的报错"  # JSON 同时包含翻译与诊断
errsplain diagnose "你的报错"      # 只做现场诊断
errsplain -i --clip               # 从剪贴板读报错，直接进交互导航（适合 IDE）
errsplain "你的报错" --full       # 完整卡片（默认精简：意思 + 前 3 条修法）
errsplain "你的报错" --style a    # 版式：a=纯缩进 b=编辑器（默认） c=徽章
errsplain --validate              # 校验词库
```

三种版式只影响观感，内容一致：

- `a` 纯缩进：只用字重和缩进分层次，最像素的终端工具；
- `b` 编辑器（默认）：与 `-i` 交互界面同一套语言——细分隔线、左栏标签（含义/修复/注意）、`01` 编号步骤，不画外框也不铺整块底色；
- `c` 徽章：标题带标记、分类做徽章，但 `▌` `▸` 是实体字符，复制时会跟着走；
- `d` 细轨：一条暖橙竖轨 + 橙色区块标签，正文不填底色。

想固定成某一版，不用每次敲参数：`setx ERRSPLAIN_STYLE a`（Windows）或
`export ERRSPLAIN_STYLE=a`（Bash/Zsh）。配色和强调条都是背景色，复制输出不会带进乱字符；
`--no-color` 时版式自动退化成纯文本，竖线和分隔条消失，信息一条不少。

**上下文感知**：匹配时会看一眼当前目录像什么项目（`package.json` / `pom.xml` /
`pyproject.toml` / `go.mod` / `CMakeLists.txt` 等标记文件，加上当前目录这一层的文件后缀），
命中词条的分类和项目对得上就加 0.06 分，同分时优先。它只调整**已经命中**的候选之间的
先后，不参与门槛判定，所以不会凭空给出答案，也不会把弱相关抬成命中。不想让它看目录：
`errsplain --no-context`，或 `setx ERRSPLAIN_NO_CONTEXT 1`（Bash/Zsh 用 `export`）。

普通 `--json` 返回匹配结果数组；与 `--diagnose` 同用时返回
`{"matches": [...], "diagnosis": [...]}`，诊断字段为 `title / value / hint / ok`。
每条结果包含 `confidence`（高/中/低）、`confidence_score`（置信度展示分，0~1）
和 `score`（原始排序分，0~1）；`confidence` 由 `confidence_score` 推导，桌面端与
交互界面的百分比同样显示 `confidence_score`，与 JSON 保持一致。

**修复命令单独成块**：能直接敲的命令会在卡片里另起一块「命令」，一条一行、不折行，复制出去就是命令本身；
桌面版每条命令右边带一个复制按钮。来源有两个：词条里显式写的 `commands` 字段，以及从「修法」里自动抽出来的
——只认首词是常见命令、至少带一个参数、且没被中文占位符截断的片段，宁可少给也不给一条跑不通的。

### 退出码

- `0`：找到匹配
- `1`：没找到
- `2`：词库损坏

方便写进脚本：`npm test 2>&1 | errsplain || echo "未知错误，手动排查"`。

## 现场诊断：去你机器上查真相

报错翻译告诉你"大概是什么问题"，但解决实际问题需要知道"**你现在到底什么状态**"。`diagnose` 会从报错里提取具体对象（模块名、端口、路径、命令、域名），然后**在本机实际执行只读检查**：

```bash
errsplain diagnose "No module named 'flask'"        # 这个 Python 里到底装了没
errsplain diagnose "listen EADDRINUSE :::3000"      # 谁占着 3000 端口
errsplain diagnose "Permission denied: /var/log/app.log"  # 文件真实权限和属主
errsplain diagnose "command not found: yarn"        # PATH 里到底有没有
errsplain diagnose "Could not resolve host: foo.com" # DNS 真的解析不了吗
errsplain diagnose "JAVA_HOME is not set"           # 环境变量设了没（值会脱敏）
```

也可以和翻译一起用（最实用）：

```bash
errsplain "No module named 'flask'" --diagnose   # 解释 + 诊断
errsplain clip --diagnose                        # IDE 复制报错 → 解释 + 诊断
errsplain watch --diagnose                       # 常驻监听，自动带诊断
```

实跑效果（真实输出）：

```
$ errsplain diagnose "listen EADDRINUSE ::: 51555"

  ── 现场诊断（基于你本机的实际状态）──
  端口 51555：✅ 127.0.0.1:51555 有服务在监听并可连接
  占用端口 51555 的进程：PID 24768（python.exe），状态 LISTENING
    → 结束它：taskkill /PID 24768 /F
```

```
$ errsplain diagnose "No such file or directory: 'pakcage.json'"

  ── 现场诊断（基于你本机的实际状态）──
  路径 pakcage.json：❌ 不存在
    → 父目录 C:\...\errsplain 存在；你是不是要：package.json
```

目前支持的实际检查：

| 报错里出现 | 它会去查 |
|---|---|
| 模块名 | 当前解释器能否导入、当前 Python 完整路径与版本、是否虚拟环境；Node 项目还查 `node_modules` 与 `package.json` 声明版本 |
| 端口 | 端口是否有服务在听、能否连通、**哪个进程占着**、怎么结束它；有 Docker 时还查是哪个容器映射了它 |
| 路径 | 是否存在、真实权限、大小、类型；不存在时给父目录状态和**最相近的文件名** |
| 命令名 | PATH 里是否真的存在、完整路径、**版本号**（java/go/docker/kubectl/node/npm/pip/gcc/rustc） |
| 环境变量 | 到底设了没（**值一律脱敏**，只显示长度）、代理变量的实际值（URL 里的账号密码打码） |
| 域名 | 是否真的解析不了、解析到哪些 IP；涉及证书时查**有效期还剩几天** |
| Docker | 守护进程是否在跑、版本、正在运行的容器列表 |
| Kubernetes | kubectl 是否存在、当前指向哪个集群和命名空间 |
| 磁盘/内存/句柄 | 余量、使用率、inode 用量、`ulimit` 上限 |
| git 相关 | 当前目录是不是仓库、在哪个分支、是否 detached HEAD |

几个真实输出：

```
$ errsplain diagnose "listen EADDRINUSE ::: 51555"
  端口 51555：✅ 127.0.0.1:51555 有服务在监听并可连接
  占用端口 51555 的进程：PID 24768（python.exe），状态 LISTENING
    → 结束它：taskkill /PID 24768 /F

$ errsplain diagnose "No such file or directory: 'pakcage.json'"
  路径 pakcage.json：❌ 不存在
    → 父目录 C:\...\errsplain 存在；你是不是要：package.json

$ errsplain diagnose "JAVA_HOME is not set and no 'java' command could be found"
  环境变量 JAVA_HOME：❌ 未设置（当前进程读取不到）
    → 设置它：export JAVA_HOME=值（Windows: setx JAVA_HOME "值"，需重开终端）
  命令 java：❌ PATH 里找不到
```

**安全边界**：全部只读——不修改文件、不启动服务、不装包、不改配置。环境变量与代理值**一律脱敏**（只显示是否设置与长度，URL 里的账号密码打码）。每项检查带超时，单项失败只标记「无法检测」，绝不打断主流程。诊断代码里没有任何写操作，并有专门的测试守护"密钥不外泄"。

## 自动翻译（Bash / Zsh）

不想每次都敲管道？装一次 hook，**以后任何命令一失败，翻译就自动出现在报错下面**，成功时完全不打扰。

```bash
errsplain hook install          # 自动检测当前 shell 并安装
# 或指定：errsplain hook install bash / zsh / powershell
errsplain hook status           # 查看装没装
errsplain hook uninstall        # 后悔了，一键卸载
```

装完重开终端生效。之后的效果：

```bash
$ git pull
fatal: refusing to merge unrelated histories
  errsplain → [git] Git 拒绝合并两个没有共同祖先的历史  (高)
    两个分支从没有任何共同提交，出于安全考虑拒绝合并。
    试试：确认无误后 git pull origin main --allow-unrelated-histories

$ npm install          # 成功 —— 什么都不会多显示，和以前一样
added 142 packages in 3s
```

几个贴心细节：

- **只在交互式终端生效**，绝不污染脚本、CI、编辑器调用。
- **Ctrl+C 不算报错**，不会弹翻译。
- **没匹配到时完全静默**——人尽皆知的报错（比如 `ls` 文件不存在）不会刷屏。
- 临时关闭自动翻译：`ERRSPLAIN_HOOK=0`（`cuowu` 仍可用）。
- 安装会自动备份原配置文件；`errsplain hook uninstall` 只移除自己那段，不动你的其他配置。

## PowerShell：报错后敲 cuowu

PowerShell 5.1 不会把 `python`、`git`、`npm` 这类原生命令的 stderr 存进 `$Error`，自动弹翻译很容易漏。所以 PowerShell 版只做一件最简单的事：装一个短命令 `cuowu`，报错后下一句敲它就进入交互导航。

```powershell
errsplain hook install powershell   # 写入你的 PowerShell profile
# 重开终端后：
PS> python app.py
Traceback (most recent call last):
  ...
ModuleNotFoundError: No module named 'flask'
PS> cuowu
```

它会当场读取当前终端画面里的报错，不需要复制粘贴、不需要长路径、不改 `prompt`、不常驻后台。`cuowu` 已存在同名命令时不会覆盖。

不想自动装，也可以把 `errsplain hook show powershell` 打印的内容手动粘进 profile。

## IDE 里的报错（VS Code / Visual Studio / PyCharm / IDEA / Rider …）

IDE 点「运行」后的报错画在它自己的控制台里，**不经过 shell**，所以上面的 hook 覆盖不到。但所有 IDE 都有一个共同出口：**报错能选中、能复制**。errsplain 抓住剪贴板，一样能翻译，仍然零依赖（直接调 Windows API，不需要图形库）。

### 方式零：桌面快捷方式（最省事）

给 `errsplain -i --clip` 建一个桌面快捷方式：在 IDE 里复制报错，双击快捷方式，直接进入交互导航，不用记命令。

Windows 上建议用 `cmd.exe /k` 启动，而不是直接把快捷方式指向 `python.exe`。否则剪贴板为空时 Python 会输出“剪贴板错误：剪贴板里没有文本内容”并以退出码 2 结束，控制台窗口会立即关闭，看起来像闪退。

快捷方式可以这样设：

- 目标：`C:\Windows\System32\cmd.exe`
- 参数：`/k ""C:\Path\To\python.exe" -m errsplain -i --clip"`（把 Python 路径换成你自己的）
- 起始位置：项目目录
- 图标：可选 Python 的图标

`/k` 会在程序结束后保留窗口，空剪贴板的提示也不会被一闪而过吞掉。先复制报错再双击即可；退出交互界面后输入 `exit` 或关闭窗口。

### 方式一：常驻自动监听（推荐，复制即翻译）

```bash
errsplain watch                    # 启动后台监听，Ctrl+C 退出
```

启动后，你在**任意 IDE**（或任何程序）里一复制到像报错的文字，翻译就自动弹窗 + 写回剪贴板，直接 Ctrl+V 就能粘贴译文。复制普通代码、成功日志则完全不打扰。

```bash
errsplain watch --no-notify        # 不弹窗，只在终端打印
errsplain watch --no-write         # 不覆盖剪贴板原文
errsplain watch --interval 0.5     # 调整轮询间隔（默认 0.8 秒）
```

想开机自启？把 `errsplain watch` 放进「启动」文件夹，或用任务计划程序。

### 方式二：按需触发（适合绑快捷键）

```bash
errsplain clip                     # 翻译当前剪贴板的报错，结果写回剪贴板
errsplain clip --no-write          # 只打印，不写回
errsplain clip --force             # 强制翻译（即使看起来不像报错）
```

把它绑到一个全局快捷键（如 `Ctrl+Alt+E`），在 IDE 里选中报错、按快捷键，译文就复制到剪贴板了。Windows 可用 PowerToys / AutoHotkey，macOS 可用系统快捷键绑定「运行 shell 命令」。

> **平台说明**：`clip` / `watch` 目前仅支持 Windows（macOS / Linux 可用管道：`命令 2>&1 | errsplain`，或用剪贴板工具把内容喂给 stdin：`pbpaste | errsplain`）。判断「像不像报错」用关键词 + 错误码（如 `TS2322`、`EACCES`、`ModuleNotFoundError`）识别，复制普通文本不会误触发。

## 桌面版（图形界面，Windows）

`desktop/` 是同一套词库的图形客户端：选中报错或框选屏幕，译文以悬浮卡贴在鼠标旁，不打开主窗口也能用。

- 热键：`Ctrl+Alt+E` 划词翻译，`Ctrl+Alt+S` 截图框选识别
- 直接复用本仓库的词库与匹配引擎，两边判断一致，升级词库同时生效
- 纯离线，图片不出本机；页面、OCR 纠错与自检说明见 [desktop/README.md](desktop/README.md)

桌面版依赖 PySide6、Pillow 和 Windows 自带 OCR 的 winrt 绑定，仅 Windows。在仓库根目录装桌面端依赖：

```
python -m pip install ".[desktop]"
```

然后进入 `desktop/` 目录启动（或双击里面的启动脚本）：

```
python -m esd
```

不想装环境的话：到 [Releases](https://github.com/Sept-Moon/errsplain/releases) 下载 `errsplain-desktop.exe`，单文件双击直接运行。

## 收录的报错

目前 **2136 条**，覆盖 **171 个分类**，仍在持续增加。
完整分类清单与典型报错见 **[docs/entries.md](docs/entries.md)**。

词库是项目的生命线，欢迎 PR 补充——见 [CONTRIBUTING.md](CONTRIBUTING.md)。同一个错误（如 `ECONNREFUSED`）可能匹配到多个工具的词条，结果按相关度排序并标注分类，照着你的实际环境选即可。`general` 分类是**通用兜底**：当报错不带具体工具上下文时，会给出系统级的排查方向。

## 匹配是怎么工作的

三层打分，纯标准库实现（`errsplain/matcher.py`）：

1. **原文命中**（权重最高）— 词条里存的 `patterns` 是否出现在报错里。所以词库存原文片段，命中率最高。支持 `.*` 通配（如 `Swap file .* already exists`），通配段限长 80 字符以防性能问题。命中越长越可信：`OutOfMemoryError` 这类前缀对每种变体都成立，`OutOfMemoryError: Java heap space` 才说明认出了具体这一种，所以长 pattern 会额外拿到一点长度加成（上限 0.10 分）。
2. **关键词重合** — 去掉 `error`/`failed` 这类到处都是的停用词后，计算关键词 Jaccard 相似度。
3. **模糊比对** — 对路径、时间戳、数字做噪声剥离后，用 `difflib` 做序列相似度兜底。

性能上做了几处优化：词条的归一化/分词/通配正则用 `lru_cache` 一次性预处理；关键词零重合时跳过最贵的序列比对；序列比对共用一个 matcher 实例（查询串只建一次索引），并按「长度比 / 字符重合上界」提前排除不可能达标的 pattern。**2136 条词库下单次匹配约 10–40ms（取决于报错文本长度）**。

结果先按原始 `score` 排序（同分再看上下文、pattern 长度、标签命中与 id），再附「相关度：高/中/低」和命中理由，方便你判断靠不靠谱，也方便维护者发现词条质量问题。

置信度与排序分是分开的：排序用的 `score` 不因校准改变，避免动到 1331 回归基准的命中次序；展示用的 `confidence_score` 按「原文精确命中 + pattern 长度」校准——
原文精确命中且 pattern 超过 12 字（长而具体）进入高置信度（约 78%~96%）；12 字以内的短 pattern 精确命中与口语别名命中保持中置信度（约 56%~74%）；仅靠关键词/标签/模糊相似的非精确候选也封顶在中置信度（0.74），弱候选仍按低置信度展示（<0.45）。因此短错误码不会再因为模糊分叠加被抬成「高」，长原文精确命中也不会再卡在 0.75 下方。

一条都没认出来时，不会只丢一句「没找到」：工具会把门槛降一档，列出最接近的 2～3 条并明确标注「仅供参考，不保证正确」。这样你能立刻分辨是「报错贴得太碎、差一点」还是「词库确实没收录」，前者补上完整原文再试，后者按提示提词条。

## 加自己的词条

不想给项目提 PR、只想记公司内部系统的私有报错？在 `~/.errsplain/entries.json` 放一份同格式文件即可，启动时自动加载，同 id 覆盖内置词条。详见 [CONTRIBUTING.md](CONTRIBUTING.md)。

词条里可以选写 `commands` 数组，直接给出可执行的命令（会单独成块、桌面版带复制按钮）；不写就自动从 `fixes` 里抽。

## 开发

```bash
python -m unittest discover -s tests -v    # 共 520 项：默认 519 项运行，真实剪贴板集成测试按需开启
python -m errsplain --validate             # 词库校验
python -m ruff check errsplain desktop tests   # 静态检查（未用导入/变量等真错误）
python -m mypy errsplain                        # 类型检查（桌面端暂不纳入）
python -m coverage run -m unittest discover -s tests && python -m coverage report  # 覆盖率
python -m build                            # 构建源码包和 wheel（开发依赖已包含 build）
```

默认测试不会读写真实剪贴板；Windows 真实剪贴板集成测试需显式设置 `ERRSPLAIN_TEST_REAL_CLIPBOARD=1`，并会保存、恢复原内容。

词库质量有自动化测试守护：每条词条必须能命中自己、原始 JSON 的 id 不重复、字段类型正确、不含有害泛化 pattern、没有完全重复的 pattern 集，词条数只增不减。加词时如果引入了坏 pattern 或重复数据，测试会直接失败。

另有一套 1331 条真实报错回归基准集（`tests/data/regression_cases.json`）：每条都是从真实终端、编译器、构建日志里摘下来的原文，带路径、行号、多行堆栈这些噪声，校验 top1 是否落到人工核对过的词条，并检查命中得分不低于 0.6。它防的不是「加错了」，而是「改 A 弄坏 B」——词库调优最容易悄悄弄丢已经认得的东西，这套会立刻报警。

CI 会在 Linux / Windows / macOS × Python 3.9 / 3.11 / 3.13 上跑测试和词库校验，另有独立的静态检查 job 跑 ruff，并独立构建 wheel、在全新虚拟环境安装后检查词库 JSON 与 `py.typed` 是否随包安装。

## 路线图

- [ ] 更多词条（欢迎 PR，这是最重要的一条）
- [x] 上下文感知：结合当前目录的技术栈调整结果排序
- [ ] `--explain`：展开讲讲这个错误背后的原理
- [x] 交互式模式：一条没命中时，引导用户选择最接近的报错
- [x] 修复命令一键复制：命令行单独成块，桌面版每条命令一个复制按钮
- [ ] 本地向量检索（仍然离线），提升模糊匹配能力

## 常见问题

**errsplain 会联网吗？** 工具本身纯离线：除诊断里可选的 DNS / 证书有效期检查外，不发起网络请求；报错内容不上传、不经过第三方，不需要账号或 API Key。

**我的报错会被上传吗？** 不会。匹配和处理全部在本机完成，剪贴板、历史记录也只存在本地。

**支持哪些操作系统？** 命令行与匹配引擎跨平台（Python 3.9+）；`clip` / `watch` 剪贴板监听和图形桌面端目前仅 Windows，macOS / Linux 可用管道 `命令 2>&1 | errsplain`。

**怎么补充私有报错？** 在 `~/.errsplain/entries.json` 放一份同格式词条，启动时自动加载，同 id 覆盖内置；详见 [CONTRIBUTING.md](CONTRIBUTING.md)。

**识别不出来怎么办？** 一条没命中时会列出最接近的候选并标注「仅供参考」；补上完整报错原文再试，或按 [CONTRIBUTING.md](CONTRIBUTING.md) 提词条。

## 许可

MIT —— 随便用，随便改。

## 商标与关联说明

本项目与各编译器、IDE、运行时及操作系统厂商无隶属、代理或合作关系。文档与界面中出现的工具名、报错代码、工程格式名称（如 `.uvproj`、`.csproj`、`package.json`）仅用于说明兼容性与定位报错，相关商标与产品名称归各自权利人所有；本项目未使用任何厂商的 Logo、商标字体或官方素材。
