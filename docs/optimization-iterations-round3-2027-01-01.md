# errsplain 第三轮本地优化迭代记录（86–115）

日期：2027-01-01
范围：在第二轮（1–85）未提交基线上继续由主代理独立完成 30 轮实质优化。全部改动保留在工作区，未执行 `git commit / push / tag / Release`，版本号保持 `0.1.13`。

---

## 迭代 86：超大日志只读尾部并避开 UTF-8 字符中间

- **目标 / 痛点**：`read_report_file` 一次读完整文件，几十 MB 构建日志会把内存吃满；从中间截断还可能落在 UTF-8 多字节字符的续字节上导致整段解码失败。
- **改动**：`errsplain/textio.py` 新增 `_MAX_REPORT_BYTES = 4 MiB` 与 `_read_bytes_capped`，超限时 seek 到尾部读取，并丢弃开头的 UTF-8 续字节。
- **测试**：`tests/test_textio.py` 新增超大文件尾部读取不产生替换字符、小文件不变两个用例。
- **验证**：`tests.test_textio` OK。

---

## 迭代 87：未闭合反引号不再把后续正文当代码保护

- **目标 / 痛点**：`protect_code` 在反引号数量为奇数时会把最后一段未闭合内容也替换成不断行空格，折行时整段撑破行宽。
- **改动**：`errsplain/layout.py::protect_code` 只保护成对的代码片段，未闭合的最后一段保持普通文本并保留反引号。
- **测试**：`tests/test_layout.py` 新增未闭合反引号与完整成对片段两个断言。
- **验证**：`tests.test_layout` OK。

---

## 迭代 88：OCR 引擎检测缓存与单调时钟计时

- **目标 / 痛点**：每次 `available()` 都重新导入 WinRT 并枚举语言；`time.time()` 差值会受系统时钟调整影响。
- **改动**：`desktop/esd/ocr.py::_has_engine` 增加 `@lru_cache(maxsize=1)`；识别耗时改用 `time.perf_counter()`。
- **测试**：`tests/test_desktop_ocrfix.py::TestOcrGuards` 新增缓存断言。
- **验证**：`tests.test_desktop_ocrfix` OK。

---

## 迭代 89：空尺寸图片识别前明确拒绝

- **目标 / 痛点**：宽高为 0 的图片进入缩放/OCR 流程会抛不明确异常，甚至卡在底层 WinRT。
- **改动**：`desktop/esd/ocr.py::recognize` 先检查宽高，非正数直接抛 `OcrUnavailable("图片尺寸为空，无法识别")`。
- **测试**：`tests/test_desktop_ocrfix.py` 新增宽为 0、高为 0 两个用例。
- **验证**：`tests.test_desktop_ocrfix` OK。

---

## 迭代 90：hook 托管块结束标记必须先于结束位置

- **目标 / 痛点**：`_block_span` 只检查 `END` 终点不早于 `BEGIN` 起点，极端相邻/重叠标记下判断不够直接。
- **改动**：`errsplain/hooks.py::_block_span` 改为 `end == -1 or end <= begin`，并要求结束标记独立存在。
- **测试**：`tests/test_hooks.py` 新增倒序、紧邻、带前后文三种区间断言。
- **验证**：`tests.test_hooks` OK。

---

## 迭代 91：悬浮卡摘要严格不超过长度上限

- **目标 / 痛点**：`_shorten` 在标点恰好位于 `limit` 下标时会多带一个字符（长度 `limit + 1`），悬浮卡可能溢出一行。
- **改动**：`desktop/esd/pages/floating.py::_shorten` 改为 `0 < cut < limit`，并处理空文本与非正上限。
- **测试**：`tests/test_desktop_app.py` 新增边界截断、空文本、零上限用例。
- **验证**：`tests.test_desktop_app` OK。

---

## 迭代 92：悬浮卡定位统一裁剪到屏幕可用区域

- **目标 / 痛点**：原 `show_near_cursor` 只做水平裁剪和简单上下翻转；小屏或卡片比屏幕大时会产生负坐标或遮挡屏幕边缘。
- **改动**：`desktop/esd/pages/floating.py` 新增纯函数 `_place_near_cursor`，水平与垂直均按边距裁剪，屏幕过小时从左上边距开始。
- **测试**：`tests/test_desktop_app.py` 新增右下角、左上角与超小屏三个用例。
- **验证**：`tests.test_desktop_app` OK。

---

## 迭代 93：控制台捕获清理 NUL 字符

- **目标 / 痛点**：Windows 控制台缓冲区空单元格或双字节尾部可能带 `\x00`，进入匹配器前会污染文本。
- **改动**：`errsplain/console_capture.py::extract_recent_text` 在清理行时移除 `\x00`。
- **测试**：`tests/test_console_capture.py` 新增 NUL 清理用例。
- **验证**：`tests.test_console_capture` OK。

---

## 迭代 94：端口诊断支持 `port=5432` / `port: 9090`

- **目标 / 痛点**：原 `_PORT_RE` 只识别 `port 8080`，对 `port=5432`、`server.port: 9090` 无法抽取端口。
- **改动**：`errsplain/diagnose.py::_PORT_RE` 的 `port` 分支支持可选 `=`/`:` 分隔符。
- **测试**：`tests/test_diagnose.py` 新增三种端口写法。
- **验证**：`tests.test_diagnose` OK。

---

## 迭代 95：域名诊断支持 `EAI_NONAME` / `EAI_NODATA`

- **目标 / 痛点**：Python `socket.gaierror` 的常见错误码不在 `_HOST_RE` 列表中，导致域名抽取失败。
- **改动**：`errsplain/diagnose.py::_HOST_RE` 增加 `EAI_NONAME|EAI_NODATA`。
- **测试**：`tests/test_diagnose.py` 新增 `EAI_NONAME` 域名抽取用例。
- **验证**：`tests.test_diagnose` OK。

---

## 迭代 96：空命令输入不再让 `_looks_runnable` 下标越界

- **目标 / 痛点**：`_looks_runnable("")` 或纯空白会在 `tokens[0]` 抛 `IndexError`，调用方传入异常数据时不稳定。
- **改动**：`errsplain/models.py::_looks_runnable` 先拒绝空字符串与空 token 列表。
- **测试**：`tests/test_commands.py` 新增空字符串与纯空白断言。
- **验证**：`tests.test_commands` OK。

---

## 迭代 97：直接构造词条的 commands 也做安全过滤

- **目标 / 痛点**：`validate_entry` 已校验 JSON 词库，但测试或调用方直接构造 `Entry(commands=...)` 时可能带多行、NUL、重复项或空白。
- **改动**：`errsplain/models.py::Entry.runnable_commands` 过滤空串、含 `\x00\r\n` 的项并去重去首尾空白。
- **测试**：`tests/test_commands.py` 新增直接构造不安全 commands 的过滤用例。
- **验证**：`tests.test_commands` OK。

---

## 迭代 98：划词取词超时规范化并改用单调时钟

- **目标 / 痛点**：负数、NaN、inf 超时会让等待循环行为异常；`time.time()` 受系统时间调整影响。
- **改动**：`desktop/esd/selection.py` 新增 `_normalize_timeout`（非法回退 0.45s，负数/非有限归零），`copy_selection` 改用 `time.perf_counter()`。
- **测试**：`tests/test_desktop_selection.py` 新增超时规范化用例。
- **验证**：`tests.test_desktop_selection` OK。

---

## 迭代 99：OCR 中文换行合并按语境处理

- **目标 / 痛点**：OCR 按图上位置切行，中文被切成 `端口被\n占用` 时原实现拼成 `端口被 占用`，精确匹配会落空。
- **改动**：`desktop/esd/ocrfix.py` 新增 `_join_pair`：中文之间及中文标点处不补空格，英文/数字行之间仍补一个空格。
- **测试**：`tests/test_desktop_ocrfix.py` 新增中文合并与英文保留空格两类用例。
- **验证**：`tests.test_desktop_ocrfix` OK。

---

## 迭代 100：多行日志的现场诊断使用完整原文

- **目标 / 痛点**：多行日志进入匹配前会被 `pick_best_line` 缩成一行；`--diagnose` 却用缩小后的文本，可能丢掉模块名/端口/路径等诊断信息。
- **改动**：`errsplain/cli.py` 在缩行前保存 `原始查询`，JSON 诊断与打印诊断均基于完整原文。
- **测试**：`tests/test_cli.py` 新增多行输入 `--diagnose` 传入原文的断言。
- **验证**：`tests.test_cli` OK。

---

## 迭代 101：磁盘诊断捕获 expanduser 的 RuntimeError

- **目标 / 痛点**：找不到用户主目录时 `Path.expanduser()` 抛 `RuntimeError`，原 `check_disk` 只捕获 `OSError`，会中断整个诊断流程。
- **改动**：`errsplain/diagnose.py::check_disk` 捕获 `RuntimeError` 并返回「无法检测」Finding。
- **测试**：`tests/test_diagnose.py` 新增 expanduser 抛 RuntimeError 的用例。
- **验证**：`tests.test_diagnose` OK。

---

## 迭代 102：端口占用检查拒绝越界端口号

- **目标 / 痛点**：`check_port_owner` 对 0、70000、负数或 bool 仍会执行 netstat/lsof，结果无意义甚至异常。
- **改动**：`errsplain/diagnose.py::check_port_owner` 入口校验 1～65535 的整数。
- **测试**：`tests/test_diagnose.py` 新增 0、70000、-1、True 四个用例。
- **验证**：`tests.test_diagnose` OK。

---

## 迭代 103：证书检查校验空域名与非法端口

- **目标 / 痛点**：`check_certificate("")` 或非法端口会进入 `socket.create_connection`，抛出未预期错误。
- **改动**：`errsplain/diagnose.py::check_certificate` 提前拒绝空域名和不在 1～65535 范围的端口。
- **测试**：`tests/test_diagnose.py` 新增空域名与多个非法端口用例。
- **验证**：`tests.test_diagnose` OK。

---

## 迭代 104：OCR 语言标签统一缓存，设置页/截图页复用

- **目标 / 痛点**：设置页与截图页各自重新枚举 WinRT OCR 语言，首次初始化会卡顿且逻辑重复。
- **改动**：`desktop/esd/ocr.py` 新增 `@lru_cache(maxsize=1) language_tags()`；`_has_engine` 复用该缓存；`pages/settings.py`、`pages/capture_page.py` 改用该函数。
- **测试**：`tests/test_desktop_ocrfix.py` 新增返回 tuple 与缓存断言。
- **验证**：`tests.test_desktop_ocrfix` OK。

---

## 迭代 105：自适应输入框高度参数规范化

- **目标 / 痛点**：`AutoTextEdit(min_height=80, max_height=40)` 会让高度上限小于下限，`setFixedHeight` 行为矛盾；负值也会传入 Qt。
- **改动**：`desktop/esd/widgets.py::AutoTextEdit.__init__` 下限至少 20，最大值不小于最小值。
- **测试**：`tests/test_desktop_app.py` 新增倒置高度与负值参数用例。
- **验证**：`tests.test_desktop_app` OK。

---

## 迭代 106：平台命令过滤丢弃空白命令

- **目标 / 痛点**：传入 `""`、`"   "` 或非字符串时原函数会显示空白命令按钮/行。
- **改动**：`desktop/esd/result_card.py::commands_for_platform` 先 strip 并过滤空/非字符串项。
- **测试**：`tests/test_desktop_theme.py` 新增空白与非字符串命令断言。
- **验证**：`tests.test_desktop_theme` OK。

---

## 迭代 107：CLI 帮助补充子命令与诊断示例（UX）

- **目标 / 痛点**：`errsplain --help` 的 epilog 只有基础示例，用户不容易发现 `diagnose`、`hook`、`clip`、`watch`、`cuowu`。
- **改动**：`errsplain/cli.py::build_parser` 的 epilog 增加 `--diagnose` 示例与子命令一览。
- **测试**：`tests/test_cli.py` 新增帮助文本包含子命令与示例的断言。
- **验证**：`tests.test_cli` OK。

---

## 迭代 108：翻译页粘贴剪贴板时记录正确来源

- **目标 / 痛点**：点击「粘贴剪贴板」后仍以「输入」记录历史，用户无法区分粘贴与手输；按钮 clicked 信号可能把 bool 传给槽函数。
- **改动**：`desktop/esd/pages/translate.py` `_submit(source="输入")`，`_paste` 调用 `_submit("剪贴板")`；按钮与快捷键连接改为无参 lambda。
- **测试**：`tests/test_desktop_app.py` 新增粘贴来源为「剪贴板」、手动提交为「输入」的断言。
- **验证**：`tests.test_desktop_app` OK。

---

## 109：Docker 端口检查拒绝非法端口

- **目标 / 痛点**：`check_docker_port(0/65536/负数/False)` 仍调用 `docker ps` 并构造无意义查询。
- **改动**：`errsplain/diagnose.py::check_docker_port` 入口增加 1～65535 的整数校验。
- **测试**：`tests/test_diagnose.py` 新增四个非法值用例。
- **验证**：`tests.test_diagnose` OK。

---

## 110：inode 诊断解析相对路径与 expanduser 异常

- **目标 / 痛点**：`check_inode("build.log")` 的 `Path.anchor` 为空会误查 `/`；`expanduser()` 抛 `RuntimeError` 未捕获。
- **改动**：`errsplain/diagnose.py::check_inode` 先 expanduser、resolve 再取 anchor，并捕获 `RuntimeError`。
- **测试**：`tests/test_diagnose.py` 新增 expanduser 抛 RuntimeError 的用例。
- **验证**：`tests.test_diagnose` OK。

---

## 111：剪贴板被占用时短暂重试打开

- **目标 / 痛点**：输入法或截图工具会短暂占用剪贴板，原 `OpenClipboard` 一次失败就报「无法打开剪贴板」。
- **改动**：`errsplain/clipboard.py` 新增 `_open_clipboard_retry`（最多 3 次、间隔 50ms），`get_text` / `set_text` 共用。
- **测试**：`tests/test_clipboard.py` 新增重试成功与耗尽重试两个用例（Windows 分支）。
- **验证**：`tests.test_clipboard` OK。

---

## 112：历史页搜索支持来源字段

- **目标 / 痛点**：历史记录支持按「截图 / 划词 / 输入」来源区分，但搜索只匹配 query 与 title，搜「截图」找不到记录。
- **改动**：`desktop/esd/pages/history.py::_filter_items` 将 `source` 纳入匹配文本。
- **测试**：`tests/test_desktop_app.py` 新增按来源搜索的断言。
- **验证**：`tests.test_desktop_app` OK。

---

## 113：上下文探测对无穷大 parents 不抛 OverflowError

- **目标 / 痛点**：`float("inf")` 传给 `detect_stack(parents=...)` 时 `int()` 抛 `OverflowError`，未被原异常列表捕获。
- **改动**：`errsplain/context.py::detect_stack` 捕获 `OverflowError` 并回退默认层数。
- **测试**：`tests/test_context.py::TestParentsOverflow` 新增 `parents=float("inf")` 用例。
- **验证**：`tests.test_context` OK。

---

## 114：Docker 容器列表失败不再误报为 0 个

- **目标 / 痛点**：`docker ps` 返回非零时 `stdout` 为空，原实现仍追加「运行中的容器：0 个」，误导用户。
- **改动**：`errsplain/diagnose.py::check_docker` 检查 `docker ps` 的 returncode，非零时报告「无法查询」。
- **测试**：`tests/test_diagnose.py` 新增 docker ps 失败的用例。
- **验证**：`tests.test_diagnose` OK。

---

## 115：终端宽度查询与输出重配置的异常兜底

- **目标 / 痛点**：极简环境/伪终端下 `shutil.get_terminal_size()` 可能抛 OSError，`columns` 可能异常；已关闭的流 `reconfigure` 可能抛 ValueError。
- **改动**：`errsplain/cli.py::_term_width` 捕获 OSError/ValueError/TypeError 回退 100，列数转 int 且保底 46；`_safe_output` 增加 ValueError 捕获。
- **测试**：`tests/test_cli.py` 新增终端宽度查询异常与极窄列回退用例。
- **验证**：`tests.test_cli` OK。

---

## 全量验证（本轮 86–115）

- `ruff check .`：All checks passed!
- `mypy errsplain`：Success: no issues found in 16 source files
- `errsplain --validate`：OK: 2136 条词条校验通过
- `unittest discover -s tests`：Ran 695 tests，OK（skipped=1）
- 词库质量审计：词条 2136 / 分类 171、schema_errors 0、回归 1331/1331、普通文本误命中 0/115
- 桌面端离屏 selftest：全部通过
- 所有改动保持未提交状态，未执行 commit / push / tag / Release，版本号仍为 0.1.13。
