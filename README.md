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
| 📚 **1078 词条** | 覆盖 154 个分类，1328 条真实报错回归用例守护 |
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
      分类 git  相关度 高 (90%)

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

## 收录的报错

目前 **1078 条**，覆盖 **154 个分类**，仍在持续增加。

其中有一批是按大学课程、实验和作业场景补的：pip 换源与虚拟环境、Jupyter 内核起不来、pandas 读 Excel 与取行越界、C 语言 OJ 的越界与 `-lm` 链接、断言失败与 ASan 释放后使用、C++ 类型转换与漏 include、`javac`/`jar` 打包、MySQL 建库与授权、Windows 上 `python` 跳到应用商店和 WinError 10013、前端接口 404；再往后补了数据结构课设的指针与堆破坏、操作系统的 `pthread`/共享内存/消息队列、Spring Boot 课设的 Bean 与上下文、SQL Server 登录、Vue 3 响应式，以及 pandas 的 `.ix` 与列类型警告；再补编译原理的 flex/bison、图形学的 OpenGL 环境、JavaWeb 的 Servlet/Tomcat 部署、爬虫的 requests 证书与代理。

### 编程语言与框架
| 分类 | 数量 | 典型报错 |
|------|------|----------|
| **go** | 21 | 未使用变量、类型不匹配、import cycle、死锁、nil 指针、并发写 map、模块代理 |
| **python** | 81 | ModuleNotFoundError、SyntaxError、NameError/UnboundLocal、IndexError、循环导入、文件重名、编码、端口占用、sqlite 表不存在、引号括号未配对、Tab 与空格混用、不可哈希类型、JSON 不可序列化 |
| **java** | 65 | cannot find symbol、类型不兼容、缺 return、public 类与文件名不符、包不存在、静态上下文、数组越界、并发修改、依赖版本冲突、缺分号、初始化块抛异常、缺 JavaFX 模块、本地线程栈溢出、比较器违约 |
| **cpp** | 37 | undefined reference、段错误、头文件缺失、CMake、make、链接器找不到库、重载歧义、模板推导、vtable、STL 运行时、LNK2019 |
| **c** | 60 | 隐式声明、少分号、大括号不配对、类型不兼容、格式符不匹配、找不到 main、stray 字符、double free、ASan 越界、全角标点、注释未闭合、除零崩溃、结构体成员访问、缺 pthread 链接、有符号无符号比较 |
| **csharp** | 18 | CS0103/CS1061/CS0029/CS0161/CS0120/CS1503/CS7036、空引用、索引越界、集合修改、程序集加载、SDK 缺失 |
| **typescript** | 13 | TS2304/2322/2339/2531/7006、找不到模块、属性无初始化 |
| **spring** | 14 | Bean 创建失败、找不到 Bean、上下文加载失败、数据源配置、端口占用、Whitelabel 404、javax 换 jakarta |
| **rust** | 18 | 借用检查、move、trait bound、类型不匹配、生命周期、E0433/E0425/E0596/E0599、链接器失败、非 Send 的 future、nightly 特性 |
| **kotlin** | 3 | Unresolved reference、空安全、Gradle 插件版本不兼容 |
| **php / ruby** | 14/9 | Parse error、未定义函数/类、数组键不存在、内存与执行超限、header 已发送、PDO 连不上、TypeError、动态属性废弃、Composer 解析、Rails 常量未定义、记录找不到、缺必填参数、翻译缺失 |
| **dart / flutter** | 10 | Null 断言失败、RenderFlex 溢出、Provider 找不到、方法未定义、pub 版本冲突、资源加载失败、销毁后 setState、缺 Material 祖先 |
| **maven / gradle** | 8/8 | 只有 JRE 没 JDK、插件没绑生命周期、class 文件版本、source 版本不支持、Gradle 与 JDK 不兼容、任务失败、依赖解析、daemon 崩溃、构件传输失败、依赖版本收敛、Gradle 版本过低、daemon 创建失败、JVM 路径无效 |
| **wordpress** | 5 | 连不上数据库、卡维护模式、站点严重错误、上传目录没权限、REST 返回非 JSON |
| **symfony** | 4 | 缓存目录不可写、服务不存在、路由找不到、Doctrine 关联映射错 |
| **scala / swift / perl / lua / r / elixir / haskell / zig** | 各 1-3 | 各自的编译/依赖/类型错误、模块找不到 |
| **fortran** | 1 | 运行时数组越界、格式串与变量类型不符、forrtl 严重错误 |
| **pascal** | 1 | Can't find unit、标识符未声明 |
| **objc** | 1 | ARC 禁止手动 release、unrecognized selector |
| **clojure** | 1 | 命名空间不在 classpath、符号解析不了 |
| **erlang** | 1 | undefined function、arity 对不上 |
| **asm** | 1 | 操作数组合非法、位宽不匹配、内存到内存 mov |
| **awk / sed** | 各 1 | 脚本语法错、替换表达式写错、引号转义 |
| **groovy / ocaml / crystal / racket** | 各 1 | 类/属性方法找不到、类型不匹配、泛型重载分派失败、合约违例、未绑定标识符 |

### Web 后端与前端工程
| 分类 | 数量 | 典型报错 |
|------|------|----------|
| **flask** | 4 | TemplateNotFound、没设 secret_key、请求上下文外用了 request |
| **fastapi** | 5 | 422 参数校验、Pydantic v1→v2 迁移、uvicorn 加载不了 ASGI、response_model 不符 |
| **django** | 10 | DisallowedHost、CSRF 403、TemplateDoesNotExist |
| **nestjs / koa** | 5/2 | 依赖注入解析不了、适配器找不到、模块未导入、Provider 未注册、未知依赖、next() 调用多次、ctx 上下文未就绪 |
| **sass** | 2 | 变量未定义、导入的文件找不到 |
| **svelte / nuxt / astro** | 1/3/1 | 组件导入解析不到、SSR 报错、.nuxt 缓存损坏、.astro 组件找不到、服务端禁用模块、构建期解析失败、内容集合找不到 |
| **postman** | 1 | 代理/证书导致请求发不出去 |
| **openapi** | 1 | 接口规范校验不通过、schema/operationId 报错 |

### 嵌入式与单片机
| 分类 | 数量 | 典型报错 |
|------|------|----------|
| **mcu** | 18 | 单片机 C51 编译（C100/C102/C129/C141/C202/C206/C231/C237/C267/C318）、汇编 A45、链接 L1/L2/L10/L16/L104/L107/L210、Target not created |
| **arm** | 22 | Cortex-M 链接 L6218E/L6200E/L6406E/L6407E/L6915E、半主机与 printf 重定向、HardFault、下载失败（No target connected / Flash Download failed / Core is locked-up / RDDI-DAP / Flash 算法 / 读保护）、裸机 syscalls、链接脚本溢出、栈太小、启动文件缺失、ROM/RAM 地址配错、FPU 与软浮点、编译 error #18/#20 与 warning #111 |
| **verilog** | 5 | 语法错误、隐式线网、多驱动、标识符未声明、位宽不匹配 |
| **vhdl** | 5 | 语法错误、标识符未声明、类型不匹配、信号多处驱动、设计单元找不到 |
| **fpga** | 5 | 时序 slack 不满足、引脚未约束、组合逻辑成环、比特流生成失败、资源超容量 |
| **esp32** | 3 | 烧录连不上芯片、Brownout 供电不足、Guru Meditation 崩溃 |
| **arduino** | 2 | 没选开发板/端口、串口被别的程序占着 |
| **freertos** | 2 | 任务栈溢出、堆分配失败 |
| **platformio** | 1 | board ID 不认识、env 配错 |

### 游戏、科学计算与办公
| 分类 | 数量 | 典型报错 |
|------|------|----------|
| **unity** | 7 | MissingReference、引用未在 Inspector 赋值、脚本编译错误、场景未加入构建、缺组件、输入轴未定义、Android 打包失败 |
| **unreal** | 6 | 模块与引擎版本不符、模块加载失败、找不到 .generated.h、资源丢失、着色器编译失败、打包失败 |
| **godot** | 5 | 空实例取属性、方法不存在、节点找不到、资源加载失败、GDScript 语法错误 |
| **matlab** | 6 | 下标越界、函数或变量未定义、矩阵维度不匹配、输入参数不足、下标类型不合法 |
| **julia** | 5 | UndefVarError、MethodError、BoundsError、包不在当前环境、矩阵维度不匹配 |
| **vba** | 6 | Run-time error 9/13/91/1004/438、Compile error |
| **excel** | 7 | #REF!、#VALUE!、#DIV/0!、循环引用、openpyxl 读不了文件 |
| **latex** | 7 | Undefined control sequence、Missing $ inserted、文件找不到、表格列数不符、Unicode 字符错、引用未定义、Overfull hbox |
| **matplotlib** | 1 | 中文显示成方块（缺字体） |
| **graphics** | 2 | OpenGL 驱动不支持(65542)、glut.h/glew.h 缺失、glGenBuffers 未声明、无显示器 |
| **wps** | 2 | 文档打不开、文件已损坏、格式兼容问题 |

### 数据库与消息队列
| 分类 | 数量 | 典型报错 |
|------|------|----------|
| **oracle** | 5 | ORA-12541、ORA-12514、ORA-00942、ORA-01017、ORA-28000 |
| **sql** | 22 | 语法错误、表/列不存在、列数不匹配、主键冲突、外键约束、GROUP BY 校验、子查询多行、锁等待与死锁、字段超长、字符集、导入导出限制 |
| **postgresql / mysql / sqlite** | 5/8/8 | 表不存在、唯一键冲突、认证失败、连接拒绝、数据库被锁、打不开文件、列不存在、只读、文件损坏、表重名、镜像损坏、库不存在 |
| **sqlserver** | 4 | 登录失败(18456)、连接超时、死锁、对象名无效 |
| **elasticsearch** | 3 | 集群 RED、磁盘水位只读、mapping 冲突 |
| **clickhouse** | 2 | 内存超限(Code 241)、分区片段过多(Code 252) |
| **redis / mongodb / cassandra / neo4j / mariadb** | 12/11/1/5/1 | 连接拒绝、认证失败、副本不足、WRONGTYPE、内存超限、集群不可用、RDB 持久化失败、副本集无主、唯一索引冲突、命令参数错、未知命令、事务中止、脚本忙、ACL 权限、BSON 过大、集合不存在、连接串解析、索引冲突、写关注、类型不匹配、Cypher 语法、约束冲突/已存在 |
| **rabbitmq / rocketmq / kafka** | 5/1/9 | 连接拒绝、队列积压、队列不存在、NameServer 不通、请求超时、连不上 broker、序列化/反序列化、消息过大、位移提交、非法主题、无 leader、主题已存在、参数不一致、交换器不存在 |
| **dm / kingbase / oceanbase / tidb / gaussdb** | 各 1 | 表空间不足、连接被拒、租户内存超限、Region 不可用、认证被拒 |
| **dynamodb / influxdb / hive / spark / bigquery** | 各 1 | 预置吞吐超限、字段类型冲突、Metastore 连不上、容器内存超限、查询配额超了 |
| **flink / hbase / hadoop** | 2/1/1 | JobManager 提交失败、Checkpoint 做不出来、连不上 Master/ZK、YARN 容器内存超限被驱逐 |
| **grpc** | 1 | 服务/方法找不到、proto 描述符与生成代码版本不一致 |

### 前端与移动端
| 分类 | 数量 | 典型报错 |
|------|------|----------|
| **frontend** | 37 | 原生 JS（读空值、不是函数、未声明、JSON 解析、栈溢出、promise、模块化、SSR 环境判断）、CORS、Vite、Webpack、ESLint、React Hooks、React 列表 key、Vue、Angular、Next.js 水合与 use client |
| **npm / node / yarn** | 9/10/1 | 找不到模块、EACCES、ERESOLVE、EADDRINUSE、ENOENT、Jest、JS TypeError、Express 重复发送响应、Yarn 版本解析失败与锁文件不一致、依赖版本号非法、npm ci 缺锁文件 |
| **pnpm** | 3 | store 损坏、peer 依赖冲突、锁文件与清单不一致 |
| **android** | 6 | Gradle 同步失败、SDK 未配置、INSTALL_FAILED_*、adb 离线、构建 OOM |
| **ios** | 3 | 代码签名失败、CocoaPods 报错 |
| **mobile** | 2 | React Native Metro 打包、Android 构建失败 |
| **wxmp** | 2 | 请求域名不在白名单、分包体积超限 |
| **harmony** | 2 | hvigor/ohpm 同步失败、hdc 找不到设备 |
| **electron** | 1 | 主进程入口找不到、启动即退出 |

### 云原生与基础设施
| 分类 | 数量 | 典型报错 |
|------|------|----------|
| **kubernetes** | 9 | ImagePullBackOff、CrashLoopBackOff、Pending、PVC 未绑定、OOMKilled、x509、Helm 发布失败、探针失败、RBAC forbidden |
| **docker** | 14 | 守护进程未启动、端口占用、entrypoint、Compose 端口冲突、依赖未就绪、删除冲突、容器名占用、构建步骤失败、COPY 找不到文件、挂载权限、磁盘满、架构不匹配、Compose 文件语法错/服务找不到 |
| **terraform** | 3 | 状态锁、Provider 下载失败、状态不一致 |
| **aws / ansible** | 3/2 | 凭证缺失、AccessDenied、区域未配置、主机不可达、sudo 密码 |
| **ci** | 8 | GitHub Actions 失败/密钥缺失/workflow 语法/job 超时/权限不足、Jenkins 构建失败与沙箱拦截、GitLab CI 配置错误 |
| **azure / gcp / aliyun / cloudflare / vercel** | 各 1 | AADSTS 登录失败、ADC 凭证缺失、OSS AccessKey 无效、Cloudflare 52x 回源失败、Vercel 构建退出码非零 |
| **nginx / apache / tomcat / iis** | 3/3/4/2 | 端口占用、配置语法、502、403、500.19、应用池崩溃、组件启动失败、Tomcat 404、JSP 编译失败 |
| **poetry / conda** | 3/2 | 锁文件与 pyproject 不一致、解释器版本不符、依赖解不出、渠道连不上、Python 版本范围无兼容版本 |
| **vcpkg / conan / bazel / ninja / meson / autotools** | 各 1 | 编译依赖失败、profile 缺失、目标不存在、构建中断、依赖探测不到、configure 跑不起来 |

### 系统、工具与运维
| 分类 | 数量 | 典型报错 |
|------|------|----------|
| **windows** | 21 | 命令找不到、执行策略禁止脚本、拒绝访问、端口占用、文件被占用、DLL 缺失、蓝屏崩溃、驱动缺失(Code 28/43)、注册表导入被拒 |
| **wsl** | 2 | 分发版未安装/注册失败、网络不通或 DNS 解析不了 |
| **macos** | 4 | xcrun 路径不对、dyld 找不到库、bad CPU type、Gatekeeper 拦截 |
| **linux** | 32 | Permission denied、command not found、shell 语法、SELinux、iptables、NFS、bad interpreter、CRLF、段错误、OOM、磁盘/inode 满、动态库缺失、glibc 版本、只读文件系统、sudo、make、SSH、串口没权限 |
| **network** | 33 | curl 全套错误码(6/7/28/35/51/56/60)、wget、ssh、DNS、HTTP 4xx/5xx、代理、ECONNRESET、WebSocket 握手、HTTP/2 协议错误 |
| **system** | 6 | Too many open files、OOM Killed、inode 耗尽、Resource unavailable、systemd 失败 |
| **git** | 17 | 无关历史、detached HEAD、合并冲突、SSH 密钥、Git LFS、文件名过长、本地修改会被覆盖、index.lock、rebase 中断、对象损坏、没配身份、子模块未初始化、被服务端钩子拒绝 |
| **security** | 12 | 证书过期、certbot 续期失败、SSH 私钥权限过松、证书域名不匹配、TLS 版本谈不拢、GPG 缺公钥、DH 密钥过短、混合内容、JWT 失效、密钥泄露被拦、OAuth 回调不匹配、CSP 拦截 |
| **test** | 6 | JUnit、PHPUnit、RSpec、Cypress、Playwright、Selenium |
| **lint** | 5 | Prettier、Black、Ruff、Flake8、mypy |
| **ml** | 54 | CUDA 显存不足、设备不一致、矩阵维度、反向传播两次、DataLoader 进程被杀、dtype 不匹配、WinError 126、NumPy 形状、pandas 列名、特征与标签样本数不一致、TF 用了 CPU 版、Keras 输入形状、HuggingFace tokenizer、大模型 API 限流与超长上下文、FAISS/Chroma 检索、OpenCV 无显示、sklearn 未 fit |
| **version / package** | 3/2 | nvm、pyenv、rbenv、apt/dpkg、Homebrew |
| **editor / email / encoding** | 4/2/2 | Vim swap、tmux 会话、SMTP 认证、BOM 编码 |
| **archive** | 2 | 压缩包损坏（不可预料的压缩文件末端、CRC 校验失败）、加密压缩包要密码 |
| **mcp** | 1 | 服务端启动失败、JSON-RPC 握手阶段退出断开 |
| **oj** | 8 | 判题结果：Wrong Answer、Time Limit Exceeded、Memory Limit Exceeded、Runtime Error、Presentation Error、Compilation Error、Output Limit Exceeded、多组输入读不对 |
| **general** | 15 | 权限不足、连接拒绝、连接超时、SSL 证书、磁盘已满、死循环，以及编译失败/链接错误/文件找不到/程序崩溃/缺少依赖/版本不兼容/内存不足/npm 安装失败/串口打不开等只说结果的通用口语条 |

词库是项目的生命线，欢迎 PR 补充——见 [CONTRIBUTING.md](CONTRIBUTING.md)。同一个错误（如 `ECONNREFUSED`）可能匹配到多个工具的词条，结果按相关度排序并标注分类，照着你的实际环境选即可。`general` 分类是**通用兜底**：当报错不带具体工具上下文时，会给出系统级的排查方向。

## 匹配是怎么工作的

三层打分，纯标准库实现（`errsplain/matcher.py`）：

1. **原文命中**（权重最高）— 词条里存的 `patterns` 是否出现在报错里。所以词库存原文片段，命中率最高。支持 `.*` 通配（如 `Swap file .* already exists`），通配段限长 80 字符以防性能问题。命中越长越可信：`OutOfMemoryError` 这类前缀对每种变体都成立，`OutOfMemoryError: Java heap space` 才说明认出了具体这一种，所以长 pattern 会额外拿到一点长度加成（上限 0.10 分）。
2. **关键词重合** — 去掉 `error`/`failed` 这类到处都是的停用词后，计算关键词 Jaccard 相似度。
3. **模糊比对** — 对路径、时间戳、数字做噪声剥离后，用 `difflib` 做序列相似度兜底。

性能上做了三处优化：词条的归一化/分词结果用 `lru_cache` 预计算；关键词零重合时跳过最贵的序列比对；序列比对共用一个 matcher 实例（查询串只建一次索引），并按「长度比上界」提前排除不可能达标的 pattern。**1078 条词库下单次匹配中位约 15ms，P90 约 35ms**。

结果按得分排序，附「相关度：高/中/低」和命中理由，方便你判断靠不靠谱，也方便维护者发现词条质量问题。

一条都没认出来时，不会只丢一句「没找到」：工具会把门槛降一档，列出最接近的 2～3 条并明确标注「仅供参考，不保证正确」。这样你能立刻分辨是「报错贴得太碎、差一点」还是「词库确实没收录」，前者补上完整原文再试，后者按提示提词条。

## 加自己的词条

不想给项目提 PR、只想记公司内部系统的私有报错？在 `~/.errsplain/entries.json` 放一份同格式文件即可，启动时自动加载，同 id 覆盖内置词条。详见 [CONTRIBUTING.md](CONTRIBUTING.md)。

词条里可以选写 `commands` 数组，直接给出可执行的命令（会单独成块、桌面版带复制按钮）；不写就自动从 `fixes` 里抽。

## 开发

```bash
python -m unittest discover -s tests -v    # 共 450 项：默认 449 项运行，真实剪贴板集成测试按需开启
python -m errsplain --validate             # 词库校验
python -m ruff check errsplain desktop tests   # 静态检查（未用导入/变量等真错误）
python -m mypy errsplain                        # 类型检查（桌面端暂不纳入）
python -m coverage run -m unittest discover -s tests && python -m coverage report  # 覆盖率
python -m build                            # 构建源码包和 wheel（开发依赖已包含 build）
```

默认测试不会读写真实剪贴板；Windows 真实剪贴板集成测试需显式设置 `ERRSPLAIN_TEST_REAL_CLIPBOARD=1`，并会保存、恢复原内容。

词库质量有自动化测试守护：每条词条必须能命中自己、原始 JSON 的 id 不重复、字段类型正确、不含有害泛化 pattern、没有完全重复的 pattern 集，词条数只增不减。加词时如果引入了坏 pattern 或重复数据，测试会直接失败。

另有一套 1328 条真实报错回归基准集（`tests/data/regression_cases.json`）：每条都是从真实终端、编译器、构建日志里摘下来的原文，带路径、行号、多行堆栈这些噪声，校验 top1 是否落到人工核对过的词条，并检查命中得分不低于 0.6。它防的不是「加错了」，而是「改 A 弄坏 B」——词库调优最容易悄悄弄丢已经认得的东西，这套会立刻报警。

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
