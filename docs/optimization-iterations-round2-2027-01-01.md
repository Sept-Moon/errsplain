# errsplain 优化迭代日志（2027-01-01 第二轮：迭代 36–85）

> 说明：接续 `docs/optimization-iterations-2027-01-01.md` 的 35 轮（迭代 1–35），
> 本轮由主代理独立完成，**未派发任何子 Agent**；所有改动仅保留在本地工作区，
> 不 commit / push / tag / Release，不修改版本号（仍为 0.1.13）。
>
> 基线：全量 592 tests OK（skipped=1）；词库 2136 条 / 171 分类；ruff / mypy 全过。
> 每一轮都保持向后兼容，并补充对应单元测试。

---

## 迭代 36：无 BOM 的 UTF-16 日志文件可无损读取

- **目标 / 痛点**：Windows 某些重定向/日志采集器写 UTF-16 但省略 BOM，原流程按
  UTF-8/GB18030 解码后全是乱码或控制字符，英文报错完全匹配不到。
- **改动**：`errsplain/textio.py` 新增 `_decode_bomless_utf16`：用 NUL 的奇偶
  分布判断 UTF-16LE/BE，并拒绝控制字符过多的误判；`read_report_file` 在 BOM
  与 UTF-8 之间调用它。
- **测试**：`tests/test_textio.py` 新增 LE/BE 无 BOM 读取、含 NUL 普通字节不误判
  三个用例。
- **验证**：`tests.test_textio` 13 tests OK。

---

## 迭代 37：超长构建日志的末尾报错仍可触发剪贴板翻译

- **目标 / 痛点**：`clipboard.looks_like_error` 对 >20000 字符文本直接返回 False，
  几十 KB 的构建输出末尾明明是 `fatal:` 报错，却提示「不像报错」。
- **改动**：`errsplain/clipboard.py` 改为只取尾部 `_MAX_CLIPBOARD_CHARS` 再判断
  报错标记与源码特征，与 `translate` / `match` 的尾部截断口径一致。
- **测试**：`tests/test_clipboard.py` 新增长日志尾部报错应被识别；原有超长纯
  噪声拒绝用例仍通过。
- **验证**：`tests.test_clipboard` OK。

---

## 迭代 38：用户词库路径支持 `ERRSPLAIN_USER_DATA` 环境变量

- **目标 / 痛点**：用户词库路径硬编码在 `~/.errsplain/entries.json`，便携版、
  多项目隔离、自动化测试只能改 home 目录或打补丁。
- **改动**：`errsplain/database.py` 新增 `_user_data_path()`，读取
  `ERRSPLAIN_USER_DATA`（支持 `~` 展开），空值/非法值回退默认路径；
  `load_entries_with_overrides` 改用该函数。
- **测试**：新增 `tests/test_database.py`，覆盖环境变量指向自定义词库与空白回退。
- **验证**：`tests.test_database` OK。

---

## 迭代 39：上下文探测补全 Swift / Elixir / Scala / Clojure / Haskell 等项目标记

- **目标 / 痛点**：现代项目常用 `Package.swift`、`mix.exs`、`build.sbt`、
  `cabal.project`、`stack.yaml`、`compile_commands.json` 等标记文件，原先探测不到，
  上下文加成分无法生效。
- **改动**：`errsplain/context.py` 的 `_MARKERS` 增补 iOS/Swift、Elixir、Scala、
  Clojure、Haskell、锁文件与 CMake 预设等条目。
- **测试**：`tests/test_context.py` 增加多标记同时识别的断言。
- **验证**：`tests.test_context` OK。

---

## 迭代 40：上下文目录扫描对单个坏条目免疫

- **目标 / 痛点**：`os.DirEntry.is_file()` 在权限不足、符号链接失效等情况下可能
  抛 `OSError`，原先会让整个后续文件后缀统计中断，返回空上下文。
- **改动**：`errsplain/context.py` 对每个 `is_file()` 单独 try/except，坏条目跳过，
  其余文件继续统计。
- **测试**：`tests/test_context.py` 用假 scandir 注入一个抛 OSError 的条目，验证
  后续 `.py` 文件仍被统计。
- **验证**：`tests.test_context` OK。

---

## 迭代 41：匹配归一化清理零宽格式字符

- **目标 / 痛点**：从网页/聊天软件复制的报错常夹带 U+200B、U+FEFF、U+2060 等
  不可见字符，会把 `ModuleNotFoundError` 劈开导致无法命中；`\s` 不覆盖它们。
- **改动**：`errsplain/models.py` 新增 `_ZERO_WIDTH_RE`，`normalize` 在 ANSI
  清理之后移除零宽方向/格式字符。
- **测试**：`tests/test_matcher.py::TestNormalize` 增加零宽字符归一化用例。
- **验证**：`tests.test_textio`、`test_clipboard`、`test_context`、`test_database`、
  `test_matcher` 共 87 tests OK（skipped=1）。

---

## 迭代 42：匹配入口拒绝非有限阈值与非法 `top_k`

- **目标 / 痛点**：`match` 只拦截 NaN，`threshold=±inf` 会让门槛失效；`top_k=True/1.5/"2"`
  分别出现切片/比较异常，`top_k=True` 还被当成 1 条。
- **改动**：`errsplain/matcher.py` 的 `match` 将 `top_k` 限定为正整数（排除 bool），
  返回空列表；`threshold` 非有限（NaN/±inf）统一抛 `ValueError`。
- **测试**：`tests/test_matcher.py` 新增 ±inf 拒绝、非整数 `top_k` 返回空两个用例。
- **验证**：`tests.test_matcher` OK。

---

## 迭代 43：`pick_best_line` 参数防御补齐

- **目标 / 痛点**：`limit=1.5` 切片时抛 `TypeError`；`min_score=±inf` 仅拦了 NaN，
  无穷大的门槛会让所有行都被跳过，语义含糊。
- **改动**：`errsplain/matcher.py` 的 `pick_best_line` 对非整数/bool/非正 `limit`
  返回 None；`min_score` 用 `math.isfinite` 校验，非有限抛 `ValueError`。
- **测试**：`tests/test_matcher.py` 新增非整数 limit 与 inf min_score 两个用例。
- **验证**：`tests.test_matcher` OK。

---

## 迭代 44：抽取修复命令时剥离 `$` / `#` 终端提示符

- **目标 / 痛点**：教程和词条常写 `` `$ pip install requests` `` 或 `` `# apt update` ``，
  直接复制到终端会报 `command not found`，原抽取逻辑把 `$` 当命令首词拒绝。
- **改动**：`errsplain/models.py::extract_commands` 对反引号片段先剥离行首 `$`/`#`
  与空白，再走原有占位符、可执行性校验。
- **测试**：`tests/test_commands.py` 增加 `$` 与 `#` 两种提示符用例。
- **验证**：`tests.test_commands` OK。

---

## 迭代 45：词条 pattern 禁止 NUL 控制字符

- **目标 / 痛点**：含 `\x00` 的 pattern 不报错但永远无法在正常文本中命中，
  属于数据错误，只会在运行时表现为「词库漏词」。
- **改动**：`errsplain/models.py::validate_entry` 在 pattern 校验中把含 NUL 的项
  按空/非法 pattern 拒绝。
- **测试**：`tests/test_commands.py` 新增 NUL pattern 校验用例。
- **验证**：`tests.test_commands` OK。

---

## 迭代 46：`errsplain diagnose --json` 机器可读输出

- **目标 / 痛点**：诊断结果只有彩色/纯文本渲染，脚本或 CI 无法直接消费；
  用户已有 `--validate --json` / `--stats --json`，诊断却缺 JSON。
- **改动**：`errsplain/diagcmd.py` 增加 `--json`，输出
  `{"findings": [{"title","value","hint","ok"}]}`，UTF-8 写 stdout；
  无结论时返回退出码 1 并输出空 findings。
- **测试**：`tests/test_diagcmd.py` 新增 JSON 可解析、空结论退出码两个用例。
- **验证**：`tests.test_diagcmd` OK。

---

## 迭代 47：拒绝同时用 `--file -` 与 `--stdin` 重复读标准输入

- **目标 / 痛点**：两个参数都指向 stdin，前者读完后后者只能读到空串，命令
  静默继续，用户难以理解为什么内容少了一半。
- **改动**：`errsplain/cli.py::main` 在读取输入前检测冲突，输出中文错误并返回 2。
- **测试**：`tests/test_cli.py` 新增冲突组合用例。
- **验证**：`tests.test_cli`、`test_matcher`、`test_commands`、`test_diagcmd`
  共 128 tests OK。

---

## 迭代 48：域名抽取支持 Node `getaddrinfo` / Go `lookup` 报错

- **目标 / 痛点**：`_HOST_RE` 只认 curl/Java 的几种写法，Node 常见的
  `getaddrinfo ENOTFOUND api.example.com` 与 Go 的
  `dial tcp: lookup db.example.com: no such host` 抽不到域名，DNS 诊断直接缺失。
- **改动**：`errsplain/diagnose.py` 扩展 `_HOST_RE`，支持 `getaddrinfo EAI_AGAIN/ENOTFOUND`
  与 `lookup host`，忽略大小写。
- **测试**：`tests/test_diagnose.py` 新增 Node / Go 两种报错域名抽取。
- **验证**：`tests.test_diagnose` OK。

---

## 迭代 49：带引号的含空格路径与 UNC 路径可完整抽取

- **目标 / 痛点**：`"C:\Program Files\App\app.exe"` 会被原正则截成
  `C:\Program`，`\\server\share\...` 也抽不到，路径诊断指向错误位置。
- **改动**：`errsplain/diagnose.py::extract_path` 优先匹配引号内的绝对/UNC 路径，
  过滤 URL 与 `/dev/` 后返回完整路径；无引号路径保持原逻辑。
- **测试**：`tests/test_diagnose.py` 新增 Windows 含空格路径与 UNC 路径两个用例。
- **验证**：`tests.test_diagnose` OK。

---

## 迭代 50：磁盘诊断对相对路径检查当前盘而不是固定根

- **目标 / 痛点**：`check_disk("build.log")` 中 `Path("build.log").anchor` 为空，
  原逻辑回退到 `/` 或 `C:\`，在多盘机器上会查错盘、给出错误余量。
- **改动**：`errsplain/diagnose.py::check_disk` 先展开并 `resolve()` 目标路径，
  再用其 anchor 查真实所在盘。
- **测试**：`tests/test_diagnose.py` 在临时目录切 cwd，断言传给 `disk_usage` 的
  是当前目录所在盘根。
- **验证**：`tests.test_diagnose` OK。

---

## 迭代 51：`tasklist` 无匹配提示不再被当成进程名

- **目标 / 痛点**：`tasklist /FI` 找不到进程时输出本地化提示「信息: 没有运行的任务…」，
  原实现直接取第一列，可能把这句话显示成占用端口的进程名；CSV 带逗号时也易截断。
- **改动**：`errsplain/diagnose.py::_win_proc_name` 只接受以引号开头的 CSV 行，
  并用 `csv.reader` 解析首列；`csv` 模块导入移至模块顶层避免异常分支未绑定。
- **测试**：`tests/test_diagnose.py` 新增无匹配提示返回空串、正常 CSV 解析
  （含带逗号的内存数）两个用例。
- **验证**：`tests.test_diagnose` OK。

---

## 迭代 52：Node 包检查拒绝路径穿越包名

- **目标 / 痛点**：`check_node_modules("../secret")` 会顺着 `node_modules/../secret`
  stat 到项目外目录，诊断输入来自不可信报错文本，不应越界探测。
- **改动**：`errsplain/diagnose.py::check_node_modules` 拒绝空包名、NUL、绝对路径、
  盘符开头与 `..` 路径片段，直接返回「包名不合法」。
- **测试**：`tests/test_diagnose.py` 新增 `../`、`..\`、`/etc/passwd` 三类用例。
- **验证**：`tests.test_diagnose` OK。

---

## 迭代 53：端口诊断对越界端口号返回可读结论

- **目标 / 痛点**：`check_port(70000)` 或负数直接触发 `OverflowError`/`OSError`，
  与诊断模块「任何检查都不抛错」的约定不符。
- **改动**：`errsplain/diagnose.py::check_port` 入口校验 1～65535 的整数（排除 bool），
  非法值返回「无法检测」Finding。
- **测试**：`tests/test_diagnose.py` 新增 0、70000、-1 三个越界用例。
- **验证**：`tests.test_diagnose` 56 tests OK。

---

## 迭代 54：hooks 块标记必须成对且顺序正确才算已安装

- **目标 / 痛点**：原判断只看标记文本是否出现；如果用户文件里只有半截 BEGIN/END，或 END 写在 BEGIN 前面，会被误判为已安装，后续替换切片可能切到错误范围。
- **改动**：`errsplain/hooks.py` 新增 `_block_span(text)`，要求 BEGIN 与 END 都存在且 END 位于 BEGIN 之后；`_has_block(raw)` 统一在字节层判断。
- **测试**：`tests/test_hooks.py` 新增倒序标记、半截块场景用例。
- **验证**：`tests.test_hooks` OK。

---

## 迭代 55：BOM 文件的 hook 块替换与卸载使用正确区间

- **目标 / 痛点**：带 BOM 的 profile 在解码后偏移量与字节位置不同，原切片可能保留/删除错误内容。
- **改动**：`_replace_block`、`_remove_block` 的 BOM 分支改用 `_block_span` 给出的区间；`install` / `uninstall` / `status` 改用 `_has_block` 判断。
- **测试**：`tests/test_hooks.py` 新增仅含 BOM + 块卸载后为空、半截块不计入已安装等用例。
- **验证**：`tests.test_hooks` OK。

---

## 56：交互浏览支持 Ctrl+D 退出

- **目标 / 痛点**：类 Unix 终端习惯用 Ctrl+D 结束输入，交互模式原先只认 Q/Esc/Ctrl+C。
- **改动**：`errsplain/interactive.py::apply_key` 将 `\x04` / `ctrl+d` 视作退出；`Keyboard._read_posix` 遇到空串或 `\x04` 返回 `ctrl+d`。
- **测试**：`tests/test_interactive.py` 新增 Ctrl+D 退出用例。
- **验证**：`tests.test_interactive` OK。

---

## 57：交互列表与详情页支持 j/k 上下移动

- **目标 / 痛点**：终端用户常用 vim 风格 j/k 键，原交互模式只支持方向键。
- **改动**：`errsplain/interactive.py` 在列表、详情、诊断页支持 j 向下 / k 向上（滚动）。
- **测试**：`tests/test_interactive.py::TestExtraNavigation` 新增 4 个用例。
- **验证**：`tests.test_interactive` OK。

---

## 58：折行前统一 CRLF / CR 换行

- **目标 / 痛点**：Windows 日志的 `\r\n` 与旧 Mac 的 `\r` 会让续行残留控制字符，显示宽度计算也受影响。
- **改动**：`errsplain/layout.py::wrap` 先将 `\r\n`、`\r` 归一化为 `\n`。
- **测试**：`tests/test_layout.py` 新增 CRLF / CR 归一化用例。
- **验证**：`tests.test_layout` OK。

---

## 59：格式控制字符按零宽计算

- **目标 / 痛点**：从网页复制的文本常带零宽连接符/方向控制符，原宽度表按 1 列算会提前折行或截断。
- **改动**：`errsplain/layout.py::char_width` 对 Unicode 类别 `Cf` 返回 0。
- **测试**：`tests/test_layout.py` 新增零宽格式字符宽度用例。
- **验证**：`tests.test_layout` OK。

---

## 60：剪贴板监听单轮异常隔离与 `--once`

- **目标 / 痛点**：常驻监听时一次通知失败或单轮异常就会终止整个 watch 循环；也缺少一次性处理当前剪贴板的脚本入口。
- **改动**：`errsplain/clipcmd.py` 抽出 `_watch_tick`，通知失败时保留旧 hash 以便重试、单轮异常不终止监听；`watch` 新增 `--once` 复用 `_translate_clipboard` 并返回正确退出码。
- **测试**：`tests/test_clipcmd.py` 新增 `--once`、同内容去重、通知失败继续、异常隔离共 4 个用例。
- **验证**：`tests.test_clipcmd` OK。

---

## 61：Windows 控制台读取边界裁剪

- **目标 / 痛点**：负起点或超大缓冲区会读到窗口外内容，甚至造成异常耗时。
- **改动**：`errsplain/console_capture.py` 新增 `_visible_window_bounds`，裁剪负起点、宽度上限 400 列、高度上限 200 行，`_read_console_lines_windows` 使用该边界。
- **测试**：`tests/test_console_capture.py` 新增 3 个边界测试。
- **验证**：`tests.test_console_capture` OK。

---

## 62：不可见格式字符集合补齐

- **目标 / 痛点**：软连字符、字素连接符、变体选择符等不可见字符会干扰匹配。
- **改动**：`errsplain/models.py::_ZERO_WIDTH_RE` 扩充 U+00AD、U+061C、U+180E、U+2060–2064、U+2066–206F、U+FE00–FE0F 等字符。
- **测试**：`tests/test_matcher.py` 新增加固测试。
- **验证**：`tests.test_matcher` OK。

---

## 63：终端 / REPL 提示符前缀剥离

- **目标 / 痛点**：反引号里的教程命令常带 `$`、`#`、`>>>`、`PS>` 等提示符，复制出来会 command not found。
- **改动**：`errsplain/models.py` 新增 `_PROMPT_PREFIX`，`extract_commands` 剥离提示符后再校验白名单。
- **测试**：`tests/test_commands.py::TestPromptPrefixes` 新增 2 个用例。
- **验证**：`tests.test_commands` OK。

---

## 64：阈值参数拒绝非有限数字和布尔值

- **目标 / 痛点**：`True`/字符串/NaN/inf 作为 threshold 或 min_score 会带来意外比较结果。
- **改动**：`errsplain/matcher.py` 新增 `_is_finite_number`，`match` 的 threshold 与 `pick_best_line` 的 min_score 均使用该校验。
- **测试**：`tests/test_matcher.py::TestParameterTypesAndSignals` 新增 bool/字符串/None 拒绝用例。
- **验证**：`tests.test_matcher` OK。

---

## 65：多行日志错误行识别补充原生崩溃信号

- **目标 / 痛点**：abort、segfault、stack overflow、access violation 等关键错误行可能被 pick_best_line 忽略。
- **改动**：`errsplain/matcher.py::_ERROR_LINE_RE` 增加 abort、segmentation fault/segfault、core dumped、stack overflow、access violation、unhandled、assertion 及中文段错误/空指针/越界等信号。
- **测试**：`tests/test_matcher.py` 新增多行原生崩溃信号用例。
- **验证**：`tests.test_matcher` OK。

---

## 66：剪贴板中文报错标志扩充

- **目标 / 痛点**：含「超时 / 溢出 / 占用 / 无法 / 不能 / 非法」的中文报错可能被当成普通文本忽略。
- **改动**：`errsplain/clipboard.py::_ERROR_MARKERS` 扩充上述中文标志。
- **测试**：`tests/test_clipboard.py::TestLooksLikeErrorChineseSignals` 新增 2 个用例。
- **验证**：`tests.test_clipboard` OK。

---

## 67：桌面引擎耗时改用单调时钟

- **目标 / 痛点**：系统时间调整会让 `time.time()` 差值出现负值或跳变。
- **改动**：`desktop/esd/engine.py::analyze` 的计时改用 `time.perf_counter()`。
- **测试**：`tests/test_desktop_engine.py` 新增 monotonic 42ms 测试。
- **验证**：`tests.test_desktop_engine` OK。

---

## 68：热键线程异常退出也清理注册状态

- **目标 / 痛点**：热键循环若因异常退出，残留的注册状态可能影响后续注册。
- **改动**：`desktop/esd/hotkey.py::HotkeyThread.run` 用 `try/finally` 保证 `_cleanup()`；`_cleanup` 同时清空 `_names`；`stop()` 对未运行线程跳过 `PostThreadMessageW` 并直接清理。
- **测试**：`tests/test_desktop_engine.py` 新增 2 个 cleanup/stop 测试。
- **验证**：`tests.test_desktop_engine` OK。

---

## 69：翻译页空输入 / 空剪贴板提示与 Ctrl+Enter

- **目标 / 痛点**：点击分析无反应、粘贴空内容没有解释；部分环境只响应 Ctrl+Enter。
- **改动**：`desktop/esd/pages/translate.py` 新增 `_hint`；空输入/空剪贴板给 meta 提示；`_clear` 后输入框取焦；额外绑定 `Ctrl+Enter`。
- **测试**：`tests/test_desktop_app.py` 新增 3 个 TranslatePage 测试。
- **验证**：`tests.test_desktop_app` OK。

---

## 70：OCR 标点归一化补充 NFKC 与不可见字符

- **目标 / 痛点**：全角字母数字和隐藏格式字符会影响 OCR 文本匹配。
- **改动**：`desktop/esd/ocrfix.py::normalize_punct` 先做 `NFKC` 再替换标点，并用 `_INVISIBLE_RE` 清理完整不可见格式字符集。
- **测试**：`tests/test_desktop_ocrfix.py` 新增 2 个用例。
- **验证**：`tests.test_desktop_ocrfix` OK。

---

## 71：通知延迟参数校验

- **目标 / 痛点**：非有限值、bool、过小秒数会让通知线程行为异常。
- **改动**：`errsplain/clipboard.py` 新增 `_notify_delay`，要求有限、非 bool、≥0.5 秒，否则回退 6.0 秒。
- **测试**：`tests/test_clipboard.py::TestNotifyDelay` 新增 2 个用例。
- **验证**：`tests.test_clipboard` OK。

---

## 72：端口占用诊断只认 LISTENING 的 TCP 行

- **目标 / 痛点**：netstat 中连到该端口的 ESTABLISHED 连接 PID 会被误报为占用者。
- **改动**：`errsplain/diagnose.py::check_port_owner` 的 Windows netstat 解析只接受状态为 LISTENING 的 TCP 行。
- **测试**：`tests/test_diagnose.py` 新增仅 LISTENING 的用例。
- **验证**：`tests.test_diagnose` OK。

---

## 73：npm 包检查共享路径穿越校验

- **目标 / 痛点**：`check_npm_package` 与 `check_node_modules` 的包名安全校验不一致，前者可能探测项目外路径。
- **改动**：`errsplain/diagnose.py` 新增 `_safe_npm_package`，两个检查函数共用。
- **测试**：`tests/test_diagnose.py` 新增 `check_npm_package` 拒绝 `../secret` 等测试。
- **验证**：`tests.test_diagnose` OK。

---

## 74：diagnose 子命令拒绝重复的 stdin 输入

- **目标 / 痛点**：同时传 `--stdin` 与 `--file -` 会读取两次标准输入，第二次为空或挂起。
- **改动**：`errsplain/diagcmd.py` 检测冲突，stderr 提示并返回 2。
- **测试**：`tests/test_diagcmd.py` 新增冲突测试。
- **验证**：`tests.test_diagcmd` OK。

---

## 75：`--stats` 支持按分类统计

- **目标 / 痛点**：用户想快速查看某个分类的词条数量与分布，`--stats` 原先只给全库总量。
- **改动**：`errsplain/cli.py` 的 `--stats` 支持 `--category` 过滤（文本与 JSON 按分类输出），并把分类合法性校验提前到 `--validate` / `--stats` / `--list` 之前。
- **测试**：`tests/test_cli.py` 新增 2 个 stats 分类测试。
- **验证**：`tests.test_cli` OK。

---

## 76：用户词库可通过环境变量禁用

- **目标 / 痛点**：用户词库出问题时无法让程序只加载内置词库以排查或复现。
- **改动**：`errsplain/database.py` 新增 `_user_data_disabled`，设置 `ERRSPLAIN_NO_USER_DATA=1` 时跳过用户词库。
- **测试**：`tests/test_database.py` 新增禁用用户词库用例。
- **验证**：`tests.test_database` OK。

---

## 77：显式 commands 字段校验单行并去除首尾空白

- **目标 / 痛点**：`commands` 中若含换行或 NUL，一键复制到终端会执行成多条命令或截断；首尾空白也会让复制结果难看。
- **改动**：`errsplain/models.py::validate_entry` 拒绝含换行/NUL 的 commands 元素；`Entry.from_dict` 对 commands 做 `strip()`。
- **测试**：`tests/test_commands.py` 新增多行/NUL 校验与 strip 两个用例。
- **验证**：`tests.test_commands` OK。

---

## 78：复制反馈定时器归属按钮避免操作已销毁控件

- **目标 / 痛点**：`QTimer.singleShot` 的 lambda 捕获按钮；1.2 秒内重新分析导致旧卡片被 `deleteLater()` 后，定时回调可能访问已删除 Qt 对象抛 `RuntimeError`。
- **改动**：`desktop/esd/result_card.py` 新增 `_flash_reset`，定时器以按钮为父对象创建并延迟恢复文字/状态/样式；卡片销毁时定时器一并销毁。
- **测试**：`tests/test_desktop_theme.py::TestCopyFeedbackTimer` 用假 QTimer 断言父子关系、单次触发和状态恢复。
- **验证**：`tests.test_desktop_theme` OK。

---

## 79：CLI JSON 输出补充可执行 commands 字段

- **目标 / 痛点**：脚本消费 `--json` 时只能拿到 fixes 文本，无法直接获得可一键运行的命令列表。
- **改动**：`errsplain/cli.py::_to_dict` 增加 `commands: list(e.runnable_commands())`。
- **测试**：`tests/test_commands.py::TestCliRender` 新增 JSON commands 断言。
- **验证**：`tests.test_commands` OK。

---

## 80：设置页富文本转义与 OCR 语言缓存

- **目标 / 痛点**：路径 / 错误信息里的 `<`、`&` 被 QLabel 按 RichText 解析吞掉；每次进设置页都重新枚举 WinRT OCR 语言，首次初始化会卡顿。
- **改动**：`desktop/esd/pages/settings.py` 新增 `_rich_text` 对值文本 `html.escape`；`_ocr_name` 改为 `@staticmethod @lru_cache(maxsize=1)`。
- **测试**：`tests/test_desktop_app.py` 新增转义用例。
- **验证**：`tests.test_desktop_app` OK。

---

## 81：历史页过滤对非字典条目与非法输入容错

- **目标 / 痛点**：坏历史数据若混入非 dict 条目或调用方传入非 list / 非字符串关键词，`_filter_items` 会抛 `AttributeError`。
- **改动**：`desktop/esd/pages/history.py` 的 `_text_of` 处理非 dict 返回空串；`_filter_items` 校验 list 与关键词类型并跳过非 dict 条目。
- **测试**：`tests/test_desktop_app.py` 新增 `test_history_filter_skips_non_dict_entries`。
- **验证**：`tests.test_desktop_app` OK。

---

## 82：通知自动关闭在弹窗慢启动时轮询查找窗口

- **目标 / 痛点**：自动关闭线程只找一次 `FindWindowW`；若 MessageBoxW 在延时后才真正显示，窗口永远不会被关闭，通知滞留在屏幕上。
- **改动**：`errsplain/clipboard.py` 新增 `_wait_and_close`，在 `_NOTIFY_CLOSE_WAIT`（2 秒）内每 50ms 轮询查找窗口并在找到后发送 `WM_CLOSE`。
- **测试**：`tests/test_clipboard.py` 新增轮询成功与超时放弃 2 个用例。
- **验证**：`tests.test_clipboard` OK。

---

## 83：上下文感知关闭开关兼容 `on`

- **目标 / 痛点**：`ERRSPLAIN_NO_CONTEXT` 原只识别 1/true/yes，用户设置 `on` 以为关闭实际仍生效。
- **改动**：`errsplain/context.py::_enabled` 增加 `"on"`。
- **测试**：`tests/test_context.py::test_env_switch_off` 改为遍历 1/true/YES/on。
- **验证**：`tests.test_context` OK。

---

## 84：带前置环境变量赋值的命令也能抽取

- **目标 / 痛点**：`NODE_OPTIONS=--openssl-legacy-provider npm run build` 这类常见跨平台命令首词不是白名单命令名，原逻辑直接丢弃。
- **改动**：`errsplain/models.py` 新增 `_ENV_ASSIGN` 与 `_command_head`，跳过前导 `FOO=bar` 赋值后再判断可执行文件是否在白名单；纯赋值不算命令。
- **测试**：`tests/test_commands.py` 新增环境变量前缀命令抽取与 `_command_head` 边界用例。
- **验证**：`tests.test_commands` OK。

---

## 85：词库文件非法 UTF-8 时返回可读错误

- **目标 / 痛点**：损坏或非 UTF-8 的 entries.json 直接抛 `UnicodeDecodeError`，用户看到 traceback 而不是「编码错误」说明。
- **改动**：`errsplain/database.py::_load_file` 捕获 `UnicodeDecodeError` 并转为 `DatasetError`，提示不是有效 UTF-8 编码。
- **测试**：`tests/test_database.py` 新增非法 UTF-8 用户词库用例。
- **验证**：`tests.test_database` OK。

---

## 全量验证（本轮 36–85）

- `ruff check .`：All checks passed!
- `mypy errsplain`：Success: no issues found in 16 source files
- `errsplain --validate`：OK: 2136 条词条校验通过
- `unittest discover -s tests`：Ran 665 tests，OK（skipped=1）
- 所有改动保持未提交状态，未执行 commit / push / tag / Release，版本号仍为 0.1.13。
