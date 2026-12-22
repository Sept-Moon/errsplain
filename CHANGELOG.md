# 更新日志

本项目的所有重要变更都记录在这里。格式参考 [Keep a Changelog](https://keepachangelog.com/zh-CN/1.1.0/)，版本号遵循 [语义化版本](https://semver.org/lang/zh-CN/)。

## [Unreleased]

### 改进

- 去掉 `dataclasses` 依赖：`Entry` / `Match` 改用 `NamedTuple`，CLI 启动更快
- 匹配引擎：pattern 预处理（紧凑写法 / 通配正则一次算好），模糊比对前加字符重合上界预筛，单次匹配约 18.6ms → 13ms
- 词库加载：日常运行跳过内置词条的重复字段校验（用户词条仍校验，`--validate` 仍全量校验）；`validate_entry` 归一化只做一次
- 桌面端新增 PyInstaller 单文件打包（`desktop/build_exe.py`），资源路径兼容冻结运行（`esd/resources.py`）
- README「收录的报错」长表移至 `docs/entries.md`
- CI 新增 coverage job，覆盖率报告写入 Step Summary

## [0.1.12] - 2026-12-13

### 新增

- 新增 `sql-deadlock`：接管 `Deadlock found` / `deadlock detected`，从 `sql-lock-wait-timeout` 拆分
- 新增 `general-deadlock`：`^死锁` 整句锚定，裸说「死锁」时给出数据库 / 线程两套排查方向
- 新增 `frontend-hmr-not-working`、`general-timezone-wrong`

### 修复

- 锚定 pattern 不再适用 4 字符长度下限（`^死锁` 这类两字短语合法），裸短词仍拒绝
- `go-deadlock` 补「go 死锁」、`general-deadlock` 补「java 死锁」，避免互相抢位

### 词库与测试

- 回归集补 3 条死锁原文用例；词条 1074 → 1078，测试 451 → 465

### 改进

- CLI 惰性导入剪贴板 / JSON / 文本读取模块，减少启动时的无用导入
- README 版本徽章改为自动读取最新 Release，不再手动修改

## [0.1.11] - 2026-12-13

### 新增

- 匹配引擎支持整句锚定：`^` 开头的 pattern 只做整句比较，带上下文仍走具体词条；锚定命中给 0.06 小分压过中文标签撞分
- 新增 `general-port-in-use`（跨平台端口排查）、`frontend-blank-page`、`net-http-413-too-large`

### 改进

- 给 11 条既有词条补中文说法：证书过期、少写分号、cmake 找不到包、虚拟机连不上、包体积超了、缓存连不上、网关 502、两进程抢写、推送要密码、压缩包打不开、双击闪退
- 收窄 NuGet「找不到包」与 `win-port-in-use` 的中文钩子，避免抢走无平台上下文的说法
- 渲染不再暴露 `^` 标记；补锚定单测

### 词库

- 词条 1071 → 1074，版本 0.1.11

## [0.1.10] - 2026-12-13

### 新增

- 补 9 条高频报错词条：SystemExit、subprocess 非零退出、Git 认证失败、ORA-00933、PG 角色不存在、Verilog 左侧 net、LaTeX Emergency stop、pygame 未初始化等
- `py-memory-error` 补裸 `MemoryError`（走别名，避免抢走 Java 的 `OutOfMemoryError`）
- `js-document-not-defined` 补 Safari 的 `Can't find variable` 文案

### 测试

- 基准集 1319 → 1328，词条 1063 → 1071
- 超长输入性能用例取三次最快值，避免慢机误报

## [0.1.9] - 2026-12-13

### 修复

- 修复 Python 3.9 正则编译失败：`models.py` 拼接命令头时逐个 `re.escape`
- 补 `g++` / `clang++` 含加号命令的回归用例

### 文档

- README 头部改用打字机 GIF 横幅，去掉重复的方形 logo 与 H1
- 新增 `docs/banner.gif`、`docs/logo.png`

## [0.1.8] - 2026-12-10

### 文档与界面

- README 接入界面演示截图
- 置信度卡片附百分比

## [0.1.7] - 2026-12-10

### 测试与文档

- 补编码 / CLI / 钩子分支单测
- 校准文档中的规模数字

## [0.1.6] - 2026-12-10

### 词库

- 扩充框架 / 语言 / 工具小类的中文口语钩子
- 回归集 1319 条

## [0.1.5] - 2026-12-10

### 新增

- 桌面端页面拆分
- 历史记录改为原子写，并支持搜索
- 十四批中文口语钩子扩充

## [0.1.4] - 2026-12-10

### 改进

- 界面中性化，去掉 AI 味
- 第四轮口语翻译补强与误命中修复

## [0.1.3] - 2026-12-09

### 新增

- 词条新增可选 `commands` 字段，显式命令优先
- 从「修法」自动抽取可执行命令：只认首词是常见命令且参数完整的片段
- 命令行四种版式与交互详情页单独渲染「命令」块，一条一行
- 桌面结果卡每条命令带复制按钮，点击变勾 1.2 秒后复原
- 新增 `tests/test_commands.py`（29 项护栏）

### 词库

- 993 → 1006 条，新增 13 条按课程 / 实验 / 作业场景挑选的词条
- 覆盖 pandas 读 Excel、pip requirements 路径、Windows `python` 应用商店别名、jar 打包、C 的 `0xC0000005` 与 `-lm`、MySQL 建库、Jupyter 内核
- 给 6 条关键教学词条补显式命令，全库 236 条词条共 373 条命令

## [0.1.2] - 2026-12-09

### 新增

- 新增 `errsplain/context.py`：按当前目录的标记文件（`package.json` / `pom.xml` / `pyproject.toml` / `go.mod` / `CMakeLists.txt` 等）与当前层文件后缀探测技术栈
- 命中词条分类与当前项目吻合时加 0.06 分，同分桶内上下文优先（只调序、不改门槛）
- CLI / hook / 剪贴板全部接线，新增 `--no-context` 与 `ERRSPLAIN_NO_CONTEXT=1`
- 交互模式未命中时改为浏览「最接近的几条」，列表页标题标明仅供参考
- 桌面端翻译页 / 截图页在无命中时展示弱候选卡；悬浮卡仍只显示未匹配

### 测试

- 新增 `tests/test_context.py` 与交互弱候选用例，共 351 个测试通过

## [0.1.1] - 2026-12-09

首个功能完整的可用版本（自 v0.1.0 起的累计变更）。

### 新增

- 交互式终端导航（`-i`）：列表 / 详情 / 诊断 / 帮助四页分页状态机，行内代码样式、折行保护与快捷键提示
- 终端排版重做：中文宽度感知折行、默认精简输出与 `--full`，多种 `--style` 版式（纯缩进 / 编辑器 / 徽章 / 细轨）
- 多入口：`errsplain` / `es` 裸跑自动读剪贴板、`--clip`、`watch` 常驻监听、PowerShell `cuowu`、Bash / Zsh hook
- Windows 桌面端（PySide6）：划词与框选 OCR 悬浮卡、历史记录、深浅主题、每条命令一个复制按钮
- 中文查询按双字组检索；多行日志先挑出最像报错的一行

### 改进

- 匹配提速约 2 倍：序列比对索引只建一次、按长度上界预筛
- 中文同分时按命中标签数排序；专用词条不再被通用词条抢走
- 收紧跨领域误命中，新增漏报护栏与误命中护栏

### 词库

- 从 283 条扩充到 993 条，覆盖 151 个分类
- 新增 C / ARM / SQL / OJ / 数据库 / 消息队列 / 构建工具 / 游戏引擎 / 硬件 / 科学计算等分类

### 工程

- 接入 ruff（仅 F 类）与 mypy，清理未用导入 / 变量
- 版本号单一来源：桌面端与 CLI 跟随 `errsplain.__version__`
- 补充桌面端独立单元测试，CI 覆盖 Linux / Windows / macOS × Python 3.9 / 3.11 / 3.13

## [0.1.0] - 2026-11-17

### 新增

- 首个版本：离线报错翻译与现场诊断 CLI（纯标准库、零第三方运行时依赖）