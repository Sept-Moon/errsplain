# errsplain 优化迭代日志（2027-01-01）

> 说明：本轮任务是用户睡前授权的本地连续优化，**所有改动只留在本地工作区**，
> 不 commit / push / tag / Release，不改版本号（仍为 0.1.13）；等用户确认后再上线。
>
> 基线（任务开始时）：HEAD `1e8b9da`、tag `v0.1.13`；词库 2136 条 / 171 分类 /
> 6216 patterns；全量 520 tests OK（skipped 1）。质量基线：回归 1331 全中、
> 普通文本误命中 0/115、pattern 自检 top1 他条 0、噪声查询 2136/2136、
> Demo JS 1331/1331、桌面 selftest 全过。

本轮固定验证入口：

- 语法/静态检查：`D:\Python314\python.exe -m ruff check .`、`mypy errsplain`
- 单元测试：`D:\Python314\python.exe -m unittest discover -s tests`
- 词库校验：`D:\Python314\python.exe -m errsplain --validate`
- 桌面自检：`D:\Python314\python.exe desktop\tools\selftest.py`
- 质量审计/基准：`..\_errsplain_batches\audit\audit_scan.py`、
  `audit_confidence.py`、`verify_doc_counts.py`、`..\_errsplain_batches\bench.py`
- 在线 Demo 本地构建校验：`2026-12-19\new-chat-4` 下 `build_demo.py` + `node _verify_demo.js`

---

## 迭代 1：清理桌面控件未使用导入，恢复 ruff 零告警

- **目标 / 痛点**：ruff 基线有 1 个真实告警 `desktop/esd/widgets.py:20` 未使用
  `QHBoxLayout`（F401）。静态检查带红会让后续每轮无法把 lint 当作回归门禁。
- **改动文件与内容**：
  - `desktop/esd/widgets.py`：从 `PySide6.QtWidgets` 导入列表移除未使用的
    `QHBoxLayout`，其余控件与逻辑不变。
- **验证命令与结果**：
  - `python -m ruff check .`：`All checks passed!`（0 错误）。
  - `python -m mypy errsplain`：`Success: no issues found in 16 source files`。
  - `python -m unittest discover -s tests`：全量通过（见阶段末汇总）。
- **遗留 / 备注**：仅静的清理，可独立回滚；后续每轮都保持 ruff/mypy 通过。

---

## 迭代 2：文本文件编码兜底在 UTF-8 locale 下无损还原 GBK

- **目标 / 痛点**：`errsplain/textio.py::_decode_fallback` 在区域编码为 UTF-8/ASCII
  （Linux、容器、英文系统）时直接 `decode(utf-8, errors="replace")`，GBK 日志
  每个汉字都变成替换字符，整份中文报错无法匹配。直接 `replace` 也没有严格探测。
- **改动文件与内容**：
  - `errsplain/textio.py`：区域编码规范化为 UTF-8/ASCII 时跳过它，先尝试
    `gb18030` 严格解码；其它区域编码先严格解码，再试 `gb18030` 严格解码，
    全部失败才回退到区域编码 `replace`（并保留 `LookupError` 兜底）。
  - `tests/test_textio.py`：新增 UTF-8 locale 下 GBK 无损解码、非 UTF-8 locale
    优先区域编码两个回归用例。
- **验证命令与结果**：
  - `python -m unittest tests.test_textio -v`：10 tests OK。
- **遗留 / 备注**：仅影响无 BOM 且非 UTF-8 的文本兜底路径；BOM 与 UTF-8 严格路径不变。

---

## 迭代 3：上下文探测 `parents` 参数边界收紧

- **目标 / 痛点**：`context.detect_stack` 未校验 `parents`：传入 `10**9` 会逐层
  扫到盘符根目录并产生大量无效 stat/listdir；负数语义不清；`10/100/1000` 还会
  各自占一份 `_detect` 缓存。非数字字符串还会抛 `TypeError` 漏出。
- **改动文件与内容**：
  - `errsplain/context.py`：新增 `_MAX_PARENTS = 8`；`detect_stack` 将 `parents`
    转 int（失败回退默认 2），负数夹到 0、超过 8 夹到 8，再进入缓存函数。
  - `tests/test_context.py`：新增负值等价于 0、超大值在 8 层封顶、非数字字符串
    回退默认值的测试。
- **验证命令与结果**：
  - `python -m unittest tests.test_context -v`：22 tests OK。
- **遗留 / 备注**：默认 `_PARENTS = 2` 与现有探测结果不变；仅收紧显式传参。

---

## 迭代 4：终端排版 `truncate` / `wrap` 窄宽度边界修复

- **目标 / 痛点**：
  1. `truncate(text, width<=0)` 仍返回省略号；`width=1` 且默认省略号占 1 列时
     因 `max(1, width - ell_w)` 会输出「字符+省略号」超出宽度预算；自定义宽省略号
     （中文占 2 列）也会超宽。
  2. `wrap` 在前缀宽度超过总宽度时 `avail` 为负，`_split_to_width` 收到非正宽度；
     另外超长单词硬切后的续块只追加内容却没把 `started` 置回 True，紧跟的空格
     会被吞掉。
- **改动文件与内容**：
  - `errsplain/layout.py`：`truncate` 对 `width<=0` 返回空串，按省略号实际显示
    宽度计算预算，放不下时返回空串；`_split_to_width` 将宽度下限钳到 1；
    `wrap` 的 `avail = max(1, width - cur_w)`；续块追加后设置 `started = True`。
  - `tests/test_layout.py`：新增非正宽度、省略号恰好/不足、宽省略号预算、
    硬切后空格保留、超宽前缀等 6 个用例。
- **验证命令与结果**：
  - `python -m unittest tests.test_layout`：19 tests OK。
- **遗留 / 备注**：`truncate("abcd", 2)` 的预期按实际字宽为「a…」（省略号单列）；
  默认宽度大于等于 20 的既有折行测试全部保持通过。

---

## 迭代 5：匹配归一化清理全部 ANSI 控制序列

- **目标 / 痛点**：`models.normalize` 只去掉 SGR 颜色码 `ESC[...m`，真实终端
  复制出的错误常带 `ESC[2K`（清行）、`ESC[?25l`（隐藏光标）、OSC 超链接/标题
  等，留着会切断原文命中，也会让排版宽度计算偏大。词库本身 0 个裸 ESC，安全。
- **改动文件与内容**：
  - `errsplain/models.py`：新增 `_ANSI_RE`，覆盖 OSC、DCS/PM/APC、CSI
    （参数/中间字节/终止字节）与双字符 Fe 转义；`normalize` 改用其清理后再小写
    压空白。
  - `tests/test_matcher.py`：新增非 SGR CSI、OSC 超链接、OSC 标题、单字符
    ESC 四类归一化测试。
- **验证命令与结果**：
  - `python -m unittest tests.test_matcher.TestNormalize -v`：4 tests OK。
- **遗留 / 备注**：Demo JS 侧 normalize 需在后续迭代同步并跑 1331 回归。

---

## 迭代 6：终端排版宽度同步识别全部 ANSI 控制序列

- **目标 / 痛点**：`layout.strip_ansi` / `disp_width` 只识别 `ESC[...m`，带清行
  或 OSC 的超链接文本会被算进终端宽度，导致折行/截断提前或被撑破。
- **改动文件与内容**：
  - `errsplain/layout.py`：`_ANSI_RE` 与 `models.normalize` 对齐，统一覆盖
    OSC / DCS / CSI / Fe 序列。
  - `tests/test_layout.py`：新增清行、隐藏光标、OSC 标题三种零宽度断言。
- **验证命令与结果**：
  - `python -m unittest tests.test_layout`：20 tests OK。
- **遗留 / 备注**：仅影响宽度计算与截断输出，既有 SGR 测试保持通过。

---

## 迭代 7：匹配入口参数防御与锚定 pattern 判断一致化

- **目标 / 痛点**：
  1. `matcher._clean_patterns` 用原始 pattern 判断 `^` 锚定，而 `_patterns_index`
     用 `normalize` 后文本判断；带前导空白的 `" ^短语"` 会进入模糊比对。
  2. `match(..., top_k=-1)` 因切片 `[:-1]` 返回「除最后一条外的全部」；
     `threshold=NaN` 时所有 `< threshold` 比较为 False，门槛失效并放出大量弱候选。
- **改动文件与内容**：
  - `errsplain/matcher.py`：`_clean_patterns` 先 `normalize(_strip_noise(p))`
    再判断锚定；`match` 对 `top_k <= 0` 直接返回空、对 NaN `threshold` 抛
    `ValueError`（新增 `import math`）。
  - `tests/test_matcher.py`：新增非正 top_k、NaN threshold、带前导空白锚定
    pattern 三个用例。
- **验证命令与结果**：
  - `python -m unittest tests.test_matcher -v`：30 tests OK。
- **遗留 / 备注**：正常正数 top_k / 默认阈值行为完全不变。

---

## 迭代 8：逐行挑错误入口 `pick_best_line` 上限与 NaN 防御

- **目标 / 痛点**：`pick_best_line(..., limit=-1)` 会因 `lines[-limit:]` 变成
  「去掉首行后的全部」；`limit=0` 返回空切片行为不直观；`min_score=NaN` 在
  候选行不足 2 行时直接返回 None、达到 2 行才经 `match` 抛错，行为不一致。
- **改动文件与内容**：
  - `errsplain/matcher.py`：`limit <= 0` 提前返回 None；`math.isnan(min_score)`
    统一抛 `ValueError`。
  - `tests/test_matcher.py`：新增非正 limit 与 NaN min_score 测试。
- **验证命令与结果**：
  - `python -m unittest tests.test_matcher -q`：32 tests OK。
- **遗留 / 备注**：多行日志挑行逻辑不变。

---

## 迭代 9：hook 安装/卸载编码、换行与备份健壮性

- **目标 / 痛点**：
  1. BOM 配置（PowerShell profile 常见）追加 hook 时硬编码 `"\n\n"`，且脚本块
     内部是 LF；CRLF 文件里混入裸 LF，卸载靠 `\r\n\r\n` 切分会变脆弱。
  2. 文件里只有托管块时卸载返回 `raw[:skip]`，留下孤零零的 BOM。
  3. 同一秒内连续 install/uninstall，`_backup` 秒级时间戳撞名会覆盖「原始配置」
     备份，卸载时把原文件备份顶掉，无法恢复。
- **改动文件与内容**：
  - `errsplain/hooks.py`：新增 `_with_newline` 统一脚本文本换行；字节层与 BOM
    字符串层替换/追加均按目标文件 CRLF/LF 风格写入；BOM 文件只剩托管块时
    卸载返回 `b""`；`_backup` 遇同名自动追加 `-1/-2...` 序号。
  - `tests/test_hooks.py`：新增 UTF-8 BOM+CRLF、UTF-16LE+CRLF、无 BOM CRLF
    三种换行保持，BOM 块卸载清空，备份同秒不覆盖共 5 个用例。
- **验证命令与结果**：
  - `python -m unittest tests.test_hooks -v`：34 tests OK。
- **遗留 / 备注**：块外原文保留与幂等逻辑不变；GBK bashrc、UTF-16 profile 原测试
  全部通过。

---

## 迭代 10：Linux/macOS 端口占用诊断按端口过滤 `ss` 输出

- **目标 / 痛点**：`diagnose.check_port_owner` 的 Unix 分支在 `lsof` 缺失时运行
  `ss -tlnp`，直接取输出最后一行当作占用者 —— `ss` 输出的是**全部监听端口**，
  经常把别的端口（或表头）误报成目标端口占用进程。
- **改动文件与内容**：
  - `errsplain/diagnose.py`：Unix 分支对每条输出行做 `:port`（后面不能紧跟数字）
    匹配，只从命中行取最后一条；`lsof` 若只返回表头没有命中项也会继续回退到
    `ss`，都没有命中才报「未发现」。
  - `tests/test_diagnose.py`：新增 `ss` 多端口过滤（含 `80800` 不误匹配 `8080`）
    与 `lsof` 仅表头回退 `ss` 两个用例。
- **验证命令与结果**：
  - 对应两个用例 `-v`：2 tests OK。
- **遗留 / 备注**：Windows 的 `netstat -ano` 分支未改。

---

## 迭代 11：磁盘诊断防御总容量为 0 的除零异常

- **目标 / 痛点**：`check_disk` 直接 `usage.free / usage.total`，部分虚拟盘/挂载点
  报告 `total == 0` 时抛 `ZeroDivisionError`（外层只捕获 `OSError`），
  诊断链路违背「绝不因单项检查崩溃」的约定。
- **改动文件与内容**：
  - `errsplain/diagnose.py`：`usage.total <= 0` 时返回「无法检测：系统报告磁盘
    总容量为 0」。
  - `tests/test_diagnose.py`：新增 mock `disk_usage(total=0)` 测试。
- **验证命令与结果**：
  - 对应用例 `-v`：1 test OK。
- **遗留 / 备注**：正常磁盘输出格式不变。

---

## 迭代 12：证书有效期解析异常不再让诊断抛错

- **目标 / 痛点**：`check_certificate` 里 `datetime.strptime(not_after, ...)` 若遇
  异常证书（格式不符/本地化格式）直接抛 `ValueError`，外层 `except` 不捕获
  `ValueError`，整个诊断流程中断。
- **改动文件与内容**：
  - `errsplain/diagnose.py`：顶部引入 `datetime/timezone`；新增纯函数
    `_parse_cert_expiry(not_after) -> datetime | None`，解析失败返回 None；
    `check_certificate` 拿到 None 时返回「无法检测：证书有效期格式异常」。
  - `tests/test_diagnose.py`：新增空串、乱码、正常 GMT 日期 3 组断言。
- **验证命令与结果**：
  - `python -m unittest tests.test_diagnose.TestPureHelpers -v`：8 tests OK。
- **遗留 / 备注**：证书正常、过期、校验失败分支提示文案不变。

---

## 迭代 13：代理 URL 脱敏覆盖查询参数密钥并修复邮箱误伤

- **目标 / 痛点**：`_mask_url_creds` 只替换 `//user:pass@`：
  1. `?token=...&api_key=...&password=...` 等查询参数里的密钥会原样打印；
  2. 用户信息正则 `//[^/@\s]+@` 不排除 `?`/`#`，会把
     `https://example.com/login?email=a@b.com` 误判成 userinfo，破坏成 `//***@`；
  3. 密码含裸 `@`（`user:p@ss@host`）时只遮住 `user:p@`，`ss@host` 仍泄露。
- **改动文件与内容**：
  - `errsplain/diagnose.py`：userinfo 匹配限制在 authority 内且贪婪到最后一个
    `@`（遇到 `/ ? # 空白` 停止）；新增大小写不敏感的 `_SECRET_QUERY_RE`，覆盖
    `access_token/client_secret/authorization/api_key/apikey/signature/credential/
    password/passwd/token/secret/auth/pwd/key/sig`，值替换为 `***`，其它参数保留。
  - `tests/test_diagnose.py`：新增 4 组 URL 场景（普通 token、大小写 API_KEY、
    裸 `@` 密码 + 多密钥参数、查询邮箱不误伤）。
- **验证命令与结果**：
  - `python -m unittest tests.test_diagnose.TestPureHelpers -v`：9 tests OK。
- **遗留 / 备注**：`_mask_url_creds` 现在对 `NO_PROXY` 等无密钥 URL 保持原样。

---

## 迭代 14：Node 包诊断支持 UTF-8 BOM 的 `package.json` 并容错坏结构

- **目标 / 痛点**：Windows 记事本/PowerShell 5.1 写出的 `package.json` 常带
  UTF-8 BOM，`check_npm_package` 用 `encoding="utf-8"` 读导致 `json.loads`
  失败：已装版本/声明版本全丢，误报「未声明/未安装」；另外 `dependencies`
  字段不是对象时 `.get` 抛 `AttributeError` 未被捕获，诊断崩溃。
- **改动文件与内容**：
  - `errsplain/diagnose.py`：新增 `_read_json_object(path)`，用
    `utf-8-sig` 读取并校验顶层为 dict；`check_npm_package` 改为通过它读取
    installed/declared，依赖字段逐层判断 dict/str 类型，坏 JSON 或坏结构安全降级。
  - `tests/test_diagnose.py`：新增 BOM `package.json` 正确读取版本与依赖、坏
    `dependencies` 列表不崩溃两个用例。
- **验证命令与结果**：
  - 对应两个用例 `-v`：2 tests OK。
- **遗留 / 备注**：仅影响诊断读取，不修改任何 package.json。

---

## 迭代 15：`ERRSPLAIN_STYLE` / `--style` 非法值显式报错并忽略大小写

- **目标 / 痛点**：`argparse` 的 `choices` 不校验字符串默认值，导致
  `ERRSPLAIN_STYLE=zzz` 被静默接受，`_RENDERERS.get(style, _render_b)` 又悄悄
  回退 b，用户设错环境变量毫无感知；大写/带空格的值也不生效。
- **改动文件与内容**：
  - `errsplain/cli.py`：新增 `_style` 参数类型（strip + lower，非法值抛
    `ArgumentTypeError` 并列出可选 a/b/c/d）；`--style` 设置 `type=_style`，
    默认仍读取 `ERRSPLAIN_STYLE`（现在字符串默认会经过类型校验），帮助文案补充
    环境变量说明。
  - `tests/test_cli.py`：新增非法 env 值退出 2、env 值 `" C "` 归一化、
    `--style A` 归一化三个用例。
- **验证命令与结果**：
  - `python -m unittest tests.test_cli.TestStyleArgument tests.test_cli.TestThresholdArgument -v`：5 tests OK。
- **遗留 / 备注**：`--style` 合法值行为不变；只影响命令行解析。

---

## 迭代 16：`--stats` / `--validate` 配 `--json` 输出机器可读 JSON

- **目标 / 痛点**：这两个开关在 `--json` 分支之前处理，直接忽略 `--json`
  打印中文文本，脚本无法消费；也影响文档中「JSON 方便脚本处理」的一致性。
- **改动文件与内容**：
  - `errsplain/cli.py`：`--validate --json` 输出
    `{"ok": true, "entries": N, "categories": M}`；`--stats --json` 输出
    `{"entries": N, "categories": {...}}`，均经 `_force_json_utf8()` 按 UTF-8 输出。
  - `tests/test_cli.py`：新增 `TestMachineReadableIntrospection` 两个 JSON
    解析与字段一致性测试。
- **验证命令与结果**：
  - `python -m unittest tests.test_cli.TestMachineReadableIntrospection -v`：2 tests OK。
- **遗留 / 备注**：不带 `--json` 的文本输出保持不变。

---

## 迭代 17：`--hook` 与 JSON/交互/列表等冲突组合显式拒绝

- **目标 / 痛点**：`--hook --json` 会走 hook 静默/精简文本分支而不是 JSON，
  `--hook --interactive` 忽略交互，`--hook --list/--stats/--validate/--diagnose`
  行为取决于分支先后，属于未定义组合。
- **改动文件与内容**：
  - `errsplain/cli.py`：解析参数后、加载词库前检查 `args.hook` 与
    `--json/--interactive/--list/--stats/--validate/--diagnose` 是否共存，冲突时
    向 stderr 明确列出冲突参数并返回 2。
  - `tests/test_cli.py`：新增 `TestHookConflictValidation` 遍历 6 种冲突参数，
    断言退出码 2、stderr 提到 `--hook`、stdout 为空。
- **验证命令与结果**：
  - `python -m unittest tests.test_cli.TestHookConflictValidation tests.test_hooks.TestHookCli -v`：7 tests OK。
- **遗留 / 备注**：`--hook` 与 `--file`/位置参数/`--category` 等既有用法保持可用。

---

## 迭代 18：`--file -` 支持标准输入，非法路径 NUL 不再抛栈

- **目标 / 痛点**：`--file -` 被当成字面文件名打开报「文件不存在」；`--file`
  传入含 NUL 字节等非法路径时 `Path.read_bytes` 抛 `ValueError`，`main` 只捕获
  `OSError`，用户看到完整 traceback。
- **改动文件与内容**：
  - `errsplain/cli.py`：`_read_query` 对 `args.file == "-"` 改读 `sys.stdin`；
    `--file` 帮助注明 `-` 语义；`main` 捕获 `(OSError, ValueError)` 给出
    「读取报错文件失败」并返回 2。
  - `tests/test_cli.py`：新增 `TestFileInputEdgeCases` 两个用例（`--file -`
    读 stdin、NUL 路径干净报错无 Traceback）。
- **验证命令与结果**：
  - `python -m unittest tests.test_cli.TestFileInputEdgeCases -v`：2 tests OK。
- **遗留 / 备注**：正常文件读取仍走 `read_report_file` 的 BOM/编码检测。

---

## 迭代 19：剪贴板翻译超长文本按尾部截断

- **目标 / 痛点**：`looks_like_error` 限制 20k 字符，但 `clipboard.translate`
  自身没有长度上限；`clip --force` 或直接 API 调用可以把几十万字符整段交给
  `pick_best_line` 逐行切分打分。超长日志真正报错通常在末尾。
- **改动文件与内容**：
  - `errsplain/clipboard.py`：新增 `_MAX_CLIPBOARD_CHARS = 20_000`；
    `translate` 空白文本提前返回 None，超长文本只保留尾部 20k 字符后再加载词库/
    挑行/匹配（与 `matcher.match` 口径一致）。
  - `tests/test_clipboard.py`：新增超大文本截断到尾部、空白文本不加载词库两个用例。
- **验证命令与结果**：
  - `python -m unittest tests.test_clipboard -v`：14 tests OK（skipped 1，真实剪贴板集成测试按开关跳过）。
- **遗留 / 备注**：`looks_like_error` 的 20k 拒绝策略不变（保护自动弹窗）。

---

## 迭代 20：`clip --force` 复用统一翻译路径，空剪贴板提示/退出码一致

- **目标 / 痛点**：`handle_clip_command` 的 `--force` 分支重复实现了读剪贴板、
  翻译、诊断拼接、写回与错误处理：空剪贴板时输出「没有匹配的词条」而不是
  「剪贴板是空的」，写回成功提示文案也与普通模式不同，后续修一处容易漏另一处。
- **改动文件与内容**：
  - `errsplain/clipcmd.py`：`_translate_clipboard` 新增 `force` 参数，仅跳过
    `looks_like_error` 判断；`handle_clip_command` 删除整段重复 force 实现，
    统一委托 `_translate_clipboard(write_back=..., with_diagnose=..., force=...)`。
  - `tests/test_clipcmd.py`：新增 `--force` 空剪贴板提示「剪贴板是空的」且不调用
    `looks_like_error`；原 force 相关 4 个测试全部保持通过。
- **验证命令与结果**：
  - `python -m unittest tests.test_clipcmd -v`：20 tests OK。
- **遗留 / 备注**：`--force` 有匹配、写回失败、`--no-write` 行为保持。

---

## 迭代 21：交互模式 Ctrl+C 在所有页面都能退出

- **目标 / 痛点**：POSIX 下 `tty.setraw` 关闭 ISIG 后 Ctrl+C 不再产生 SIGINT，
  而是读到字节 `\x03`；Windows `msvcrt.getwch` 同样返回 `\x03`。`apply_key`
  没有处理，导致交互界面里按 Ctrl+C 被无视，只能按 q。
- **改动文件与内容**：
  - `errsplain/interactive.py`：`apply_key` 开头识别 `\x03` / `ctrl+c` /
    `ctrl-c` 返回 `quit`（帮助页、列表、详情、诊断页全部生效）；Windows 与
    POSIX 按键读取器把 `\x03` 映射为 `ctrl+c`。
  - `tests/test_interactive.py`：新增四页面 Ctrl+C 退出、POSIX 读取器映射
    `\x03 -> ctrl+c` 两个用例。
- **验证命令与结果**：
  - `python -m unittest tests.test_interactive -v`：26 tests OK。
- **遗留 / 备注**：`except KeyboardInterrupt` 分支与 `Keyboard` 的 termios
  恢复逻辑保持不变，外部 SIGINT 仍返回 130。

---

## 迭代 22：桌面主题设置写入改为原子替换，失败不破坏旧配置

- **目标 / 痛点**：`desktop/esd/theme.py::save_mode` 直接 `write_text` 覆盖设置文件，写入中途异常或崩溃会把主题配置截断/清空，下次启动读不到模式。
- **改动文件与内容**：
  - `desktop/esd/theme.py`：先在目标目录用 `tempfile.mkstemp` 建临时文件，`os.fdopen` 写入后 `flush` + `os.fsync`，再 `os.replace` 原子替换；异常路径清理临时文件并重新抛出，旧文件保持完整。
  - `tests/test_desktop_theme.py::TestSaveMode`：新增写失败保留旧值、目录无残留临时文件两个断言。
- **验证命令与结果**：
  - `python -m unittest tests.test_desktop_theme -v`：通过（模块累计 7 tests OK，含迭代 25）。
- **遗留 / 备注**：设置内容与格式不变，仅提升持久化安全性。

---

## 迭代 23：截图选区窗口结束信号去重，关闭窗口也发 cancelled

- **目标 / 痛点**：`desktop/esd/capture.py` 在鼠标释放、Esc 键、关闭窗口路径上可能各发一次结束信号；关闭窗口走 `closeEvent` 时未发 `cancelled`，主窗口可能一直等不到收尾。`grab_region` 先 `show()` 再连信号也存在竞态窗口。
- **改动文件与内容**：
  - `desktop/esd/capture.py`：新增 `_finished` 标记，统一 `mouseReleaseEvent` / `keyPressEvent` / `closeEvent` 收尾并且最多发一次结果；`closeEvent` 未结束时发 `cancelled`；`grab_region` 先连接信号再 `show()`/`append`。
  - 新建 `tests/test_desktop_capture.py`：离屏 Qt 下覆盖正常选区、Esc 取消、关闭窗口取消 3 个用例。
- **验证命令与结果**：
  - `python -m unittest tests.test_desktop_capture -v`（离屏 Qt）：3 tests OK。
- **遗留 / 备注**：真实多屏坐标换算逻辑未改动。

---

## 迭代 24：划词复制完整备份/恢复剪贴板（文本、HTML、图片、空备份）

- **目标 / 痛点**：`desktop/esd/selection.py` 复制选区时只备份纯文本，复制后恢复会丢掉 HTML/图片等 MIME，且原来剪贴板为空时恢复逻辑可能把选中文字留在剪贴板，影响用户隐私和后续粘贴。
- **改动文件与内容**：
  - `desktop/esd/selection.py`：新增 `_snapshot_clipboard`，遍历 `QMimeData.formats()` 克隆数据；`application/x-qt-image` 特殊处理，从 `imageData()` 取图并用 `setImageData` 保存，避免该格式 `data()` 为空导致丢图；新增 `_restore_clipboard`，空备份时 `clear()`；`copy_selection` 用 `try/finally` 保证恢复。
  - 新建 `tests/test_desktop_selection.py`：Windows 剪贴板 + 离屏 Qt 下覆盖纯文本、空剪贴板、HTML、图片 4 个用例（按平台条件跳过）。
- **验证命令与结果**：
  - `python -m unittest tests.test_desktop_selection -v`：4 tests OK。
- **遗留 / 备注**：剪贴板内容仅在本进程生命周期内短暂备份，不落盘。

---

## 迭代 25：Windows 命令归属识别支持 PowerShell `$env:` 变量

- **目标 / 痛点**：`desktop/esd/result_card.py` 的 `_WIN_CMD_RE` 未包含 `$env:VAR` 写法，而 `_POSIX_CMD_RE` 的 `$变量` 规则会把 `$env:FOO` 误判为 Unix 命令，导致 Windows 示例命令在 Unix 平台被过滤/在 Windows 漏识别。
- **改动文件与内容**：
  - `desktop/esd/result_card.py`：`_WIN_CMD_RE` 增加 `\$env:[A-Za-z_]\w*`；`_POSIX_CMD_RE` 的 `$变量` 规则加负向前瞻排除 `$env:`。
  - `tests/test_desktop_theme.py::TestCommandPlatform`：新增 PowerShell `$env:` 归属 Windows 用例。
- **验证命令与结果**：
  - `python -m unittest tests.test_desktop_theme -v`：7 tests OK。
- **遗留 / 备注**：原有 `cmd` / PowerShell / Unix 命令归类断言保持通过。

---

## 迭代 26：全局热键解析拒绝空片段与重复修饰键

- **目标 / 痛点**：`desktop/esd/hotkey.py::parse` 对 `Ctrl+Alt+E+`、`Ctrl++E`、`+` 这类尾随/连续加号会得到奇怪按键，`Ctrl+Ctrl+E` 之类重复修饰键也被静默接受；用户输入非法热键时没有明确报错。
- **改动文件与内容**：
  - `desktop/esd/hotkey.py::parse`：先 strip 整串，按 `+` 切片后拒绝空片段；修饰键集合去重，重复出现立即抛 `ValueError`；允许各部分周围有空格。
  - `tests/test_desktop_engine.py::TestHotkeyParse`：新增空串/空片段、重复修饰键、宽松空格 3 个用例。
- **验证命令与结果**：
  - `python -m unittest tests.test_desktop_engine -v`：8 tests OK。
- **遗留 / 备注**：合法热键的 mods/vk 数值与注册逻辑不变。

---

## 迭代 27：桌面主窗口 OCR 并发防抖与异常兜底

- **目标 / 痛点**：`desktop/esd/app.py` 连续点击截图或重复触发全局热键时可能并发启动多个 OCR 线程；worker 异常退出时「正在识别…」按钮不会恢复；`_quit` 在 worker 仍运行时直接退出，或 `_hotkeys/tray` 未初始化时访问空对象报错。
- **改动文件与内容**：
  - `desktop/esd/app.py`：`MainWindow.__init__` 初始化 `_worker=None`、`_ocr_pending=False`；`start_capture`/`_on_region` 检测到 OCR 线程 `running()` 时忽略重复触发；`_on_region` 保存 `worker` 并连接 `finished`；新增 `_reset_capture_button`、`_show_ocr_failure`、`_on_worker_finished`，异常退出到兜底路径恢复 UI 并 `deleteLater`；`_quit` 等待运行中的 worker，对 `_hotkeys`/`tray` 判空。
  - 新建 `tests/test_desktop_app.py`（离屏 Qt + `ESD_HEADLESS=1`），覆盖主窗口关键路径与后续迭代 28/31/32 用例。
- **验证命令与结果**：
  - `python -m unittest tests.test_desktop_app -v`（离屏）：模块最终累计 7 tests OK（含后续迭代扩展）。
- **遗留 / 备注**：OCR 引擎线程实现不变，只加并发闸门与生命周期收尾。

---

## 迭代 28：桌面历史页键盘可访问性、清除按钮与空状态

- **目标 / 痛点**：历史记录行是不可聚焦的 `ClickableFrame`，键盘用户无法用 Tab 聚焦并用 Enter/Space 打开；搜索框没有清除按钮和可访问名称；筛选无结果时页面一片空白，没有空状态提示。
- **改动文件与内容**：
  - `desktop/esd/widgets.py::ClickableFrame`：启用 `StrongFocus`，处理 Enter/Space 触发 `clicked`。
  - `desktop/esd/pages/history.py`：搜索框开启清除按钮并设置 accessibleName；新增 `empty` 空状态标签与滚动区显隐切换；历史行支持 `:focus` 样式并设置 `setAccessibleName`。
  - `tests/test_desktop_app.py`：新增键盘激活、空状态显隐、过滤、可访问名称用例。
- **验证命令与结果**：
  - `python -m unittest tests.test_desktop_app -v`：模块累计 7 tests OK。
- **遗留 / 备注**：不改历史记录存储格式与数量上限。

---

## 迭代 29：控制台近期输出提取处理非正上限

- **目标 / 痛点**：`errsplain/console_capture.py::extract_recent_text` 在 `max_lines<=0` 或 `max_chars<=0` 时仍可能返回整段文本（切片语义 `[-0:]` 等于全量），调用方想禁用提取时会意外拿到全部输出。
- **改动文件与内容**：
  - `errsplain/console_capture.py::extract_recent_text`：入口在 `max_lines<=0 or max_chars<=0` 时直接返回空串。
  - `tests/test_console_capture.py`：新增非正上限返回空串测试。
- **验证命令与结果**：
  - `python -m unittest tests.test_console_capture tests.test_diagcmd -v`：22 tests OK。
- **遗留 / 备注**：正常正数上限行为与换行处理不变。

---

## 迭代 30：诊断命令 `--file -` 支持 stdin 并捕获非法路径

- **目标 / 痛点**：`errsplain/diagcmd.py` 的 `--file` 不支持 `-` 读标准输入（与主 CLI 不一致），传入含 NUL 字节等非法路径会抛未捕获的 `ValueError` 而不是友好错误退出码 2。
- **改动文件与内容**：
  - `errsplain/diagcmd.py`：`--file -` 改为读取 `sys.stdin`，帮助文案注明；捕获 `(OSError, ValueError)` 输出错误并返回 2。
  - `tests/test_diagcmd.py`：新增 `--file -` 和非法 NUL 路径 2 个用例。
- **验证命令与结果**：
  - `python -m unittest tests.test_console_capture tests.test_diagcmd -v`：22 tests OK。
- **遗留 / 备注**：正常文件路径诊断输出格式不变。

---

## 迭代 31：桌面历史加载数据清洗与截断

- **目标 / 痛点**：`desktop/esd/app.py` 加载历史 JSON 时直接信任磁盘内容：非 dict 项、缺 query、非字符串字段、NaN/Infinity score、超长 query 都可能进入 UI 导致显示错乱或卡顿。
- **改动文件与内容**：
  - `desktop/esd/app.py`：新增 `_HISTORY_QUERY_MAX=20_000` 与纯函数 `_clean_history`，过滤非 dict/无有效 query 项，把字段强制转字符串，校验 score 为有限数，超长 query 保留尾部；`_remember` 写入前同样截断 query；`_load_history` 经 `_clean_history(raw)[:30]`。
  - `tests/test_desktop_app.py::TestDesktopHistorySanitize`：覆盖脏数据过滤、非法 score、超长 query、异常类型等。
- **验证命令与结果**：
  - `python -m unittest tests.test_desktop_app -v`：模块累计 7 tests OK。
- **遗留 / 备注**：历史文件路径和 30 条显示上限不变。

---

## 迭代 32：桌面历史页容错非字符串字段，标题兜底

- **目标 / 痛点**：即使历史数据来自旧版本或被手工编辑，`history.py` 的 `_filter_items` 与 `_row` 对 query/title/time/source 调用字符串方法时仍可能因非字符串抛 `AttributeError`，导致历史页整页加载失败。
- **改动文件与内容**：
  - `desktop/esd/pages/history.py`：新增 `_text_of` 安全提取字符串字段；`_filter_items`/`_row` 对 query/title/time/source 容错；标题空时兜底「（无标题）」。
  - `tests/test_desktop_app.py`：新增坏字段类型（数字/None/列表）历史项加载测试。
- **验证命令与结果**：
  - `python -m unittest tests.test_desktop_app -v`：模块累计 7 tests OK。
- **遗留 / 备注**：正常字符串字段渲染与过滤逻辑不变。

---

## 迭代 33：在线 Demo 模板与 Python 匹配前置处理对齐（ANSI / 锚定）

- **目标 / 痛点**：在线 Demo 的 JS 引擎 `ANSI_RE` 只清 `\x1b[...m`，不处理清行、隐藏光标、OSC 超链接、字符集切换等真实 ANSI 序列；`_clean` 在去噪声前判断 `^` 锚定，与 Python `_clean_patterns`（先 `normalize(_strip_noise(p))` 再判锚定）口径不一致，导致网页版与 Python 结果可能分叉。
- **改动文件与内容**：
  - `errsplain/models.py`、`errsplain/layout.py`：ANSI 双字符 Fe 规则收束为 `\x1b[@-_]`，与 Demo 和完整 ANSI 语法一致。
  - `demo_template.html`（`2026-12-19\new-chat-4`）：`ANSI_RE` 扩展为 OSC（BEL/ST 终止）、DCS/PM/APC、完整 CSI、`\x1b[@-_]`；`_clean` 改为遍历 pattern 先 `normalize(stripNoise(raw))` 再过滤空值和 `^` 锚定；`_verify_demo.js` 导出 `normalize` 并新增 5 条 ANSI parity 断言。
  - 重新生成 `errsplain-demo.html` 与 `_entries_compact.json`（2136 条 / 171 分类）。
- **验证命令与结果**：
  - `python .\build_demo.py`：`entries=2136 categories=171 html_bytes=1829237 data_bytes=1796905`。
  - `node .\_verify_demo.js`：回归 JS `1331/1331 (100.00%)`；8/8 示例 OK；普通文本 0 误命中；4/4 置信度断言 OK；`ANSI normalize parity: 5 / 5`。
  - `python -m unittest tests.test_matcher.TestNormalize tests.test_layout -q`：24 tests OK。
- **遗留 / 备注**：只更新本地 Demo 构建产物，未重新部署线上短链。

---

## 迭代 34：打包元数据补齐 Python 3.14 分类并增加元数据一致性测试

- **目标 / 痛点**：项目实际在 Python 3.14 上开发和验证（本机 `D:\Python314`），但 `pyproject.toml` 的 classifiers 只写到 3.13；同时版本号、CLI 入口、README/LICENSE、package-data 这些打包信息缺少自动化一致性检查，后续改版本容易漏改一处。
- **改动文件与内容**：
  - `pyproject.toml`：classifiers 增加 `Programming Language :: Python :: 3.14`（不改版本号，仍为 0.1.13）。
  - 新建 `tests/test_project_metadata.py`：解析 `pyproject.toml`，断言 `project.version == errsplain.__version__`、3.9/3.14 与 OS Independent classifier、`errsplain`/`es` 入口、README/LICENSE 存在、package-data 含 `data/*.json` 且词库文件存在；Python < 3.11 无 tomllib 时跳过。
- **验证命令与结果**：
  - `python -m unittest tests.test_project_metadata -v`：5 tests OK。
- **遗留 / 备注**：未执行 build/release；等用户确认后再按发布流程处理。

---

## 迭代 35：同步 CHANGELOG `[Unreleased]` 与 README 测试数量（保持 CRLF）

- **目标 / 痛点**：本轮迭代完成后 `CHANGELOG.md` 的 `[Unreleased]` 为空，用户看不到本轮修复/改进摘要；`README.md` 仍写「共 520 项：默认 519 项运行」，与实际 592 项（skipped 1）不一致。
- **改动文件与内容**：
  - `CHANGELOG.md`：在 `[Unreleased]` 下补充「修复 / 改进 / 文档」三节，汇总迭代 1–34（不改版本号与既有 `[0.1.13]` 内容）。
  - `README.md`：测试命令注释更新为「共 592 项（1 项真实剪贴板集成测试默认跳过，按需开启）」；用 Python `newline=""` 原地替换，保持 UTF-8 无 BOM 与 CRLF（571 个 CRLF、0 个裸 LF）。
  - `docs/optimization-iterations-2027-01-01.md`：补齐迭代 22–34 记录、阶段末全量验证与主要改动文件清单，并追加本条。
- **验证命令与结果**：
  - `git diff --numstat README.md`：仅 1 行新增/1 行删除，未整文件换行漂移（CRLF 571 / 裸 LF 0）。
  - `git status --short`：未出现 `errsplain/data/entries.json`、`pyproject.toml` 版本行或 `errsplain/__init__.py` 改动；全部改动留在本地工作区。
- **遗留 / 备注**：未执行 git commit/push/tag/Release，未改版本号（0.1.13）；等待用户确认后再上线。

---
---

## 阶段末全量验证（迭代 1–35 后；迭代 35 仅文档同步）

- `python -m ruff check .`：`All checks passed!`
- `python -m mypy errsplain`：`Success: no issues found in 16 source files`
- `python -m errsplain --validate`：`OK: 2136 条词条校验通过`
- `python -m unittest discover -s tests`：`Ran 592 tests in 156.579s`，`OK (skipped=1)`（基线 520 → 592，新增 72 个测试；skipped 1 为真实剪贴板集成测试按开关跳过）
- `desktop\tools\selftest.py`（离屏 + `ESD_HEADLESS=1`）：7 组自检全部通过（词库 2136 / 匹配 / OCR 纠错 / OCR 真实识别 / 热键 / 界面装配含置信度 93% / 深浅模式切换）
- 质量审计 `audit_scan.py`：词库 2136 / 171 分类；`schema_errors 0`；`pattern_top1_other 0`（6216/6216 自命中）；`noisy_top1_fail 0`（2136/2136）；回归 `1331/1331`；普通文本误命中 `0 / 115`；跨分类/同分类抢答均为 0；`dup_patterns_global 0`、`near_duplicate_pattern_sets 0`、`near_duplicate_texts 0`。
- 置信度审计 `audit_confidence.py`：回归、全 pattern、噪声查询三组 acc 均为 1.0；分布保持高/中/低校准（回归 高 640 / 中 691 / 低 0；短 pattern 中置信度；弱候选低置信度）。
- `verify_doc_counts.py`：`actual cats: 171 doc cats: 171`、`total doc: 2136 actual: 2136`，无缺漏/多出/计数错误。
- `bench.py`：5 条典型查询平均匹配 `36.2 ms`（单次冷/热混合，依机器负载浮动）。
- Demo：`build_demo.py` + `node _verify_demo.js` 全部通过（1331/1331、8/8、0 误命中、4/4 置信度、5/5 ANSI parity）。
- 约束核对：未改版本号（pyproject / `errsplain.__version__` 均 0.1.13）；未修改 `entries.json`；未新增移动端/跨端词库条目；未执行 `git commit / push / tag / Release`，全部改动保留在本地工作区。

## 主要改动文件清单

- 核心：`errsplain/models.py`、`errsplain/layout.py`、`errsplain/matcher.py`、`errsplain/context.py`、`errsplain/textio.py`、`errsplain/hooks.py`、`errsplain/diagnose.py`、`errsplain/cli.py`、`errsplain/clipboard.py`、`errsplain/clipcmd.py`、`errsplain/interactive.py`、`errsplain/console_capture.py`、`errsplain/diagcmd.py`
- 桌面端：`desktop/esd/widgets.py`、`desktop/esd/theme.py`、`desktop/esd/capture.py`、`desktop/esd/selection.py`、`desktop/esd/result_card.py`、`desktop/esd/hotkey.py`、`desktop/esd/app.py`、`desktop/esd/pages/history.py`
- 工程与文档：`pyproject.toml`、`README.md`、`CHANGELOG.md`、`docs/optimization-iterations-2027-01-01.md`
- 测试：新增 `tests/test_desktop_capture.py`、`tests/test_desktop_selection.py`、`tests/test_desktop_app.py`、`tests/test_project_metadata.py`；扩展 `test_textio.py`、`test_context.py`、`test_layout.py`、`test_matcher.py`、`test_hooks.py`、`test_diagnose.py`、`test_cli.py`、`test_clipboard.py`、`test_clipcmd.py`、`test_interactive.py`、`test_desktop_theme.py`、`test_desktop_engine.py`、`test_console_capture.py`、`test_diagcmd.py`
- Demo（仓库外本地文件，未部署）：`demo_template.html`、`_verify_demo.js`、重新生成 `errsplain-demo.html`、`_entries_compact.json`