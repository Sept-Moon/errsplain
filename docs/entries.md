# 收录的报错

目前 **2136 条**，覆盖 **171 个分类**，仍在持续增加。

其中有一批是按大学课程、实验和作业场景补的：pip 换源与虚拟环境、Jupyter 内核起不来、pandas 读 Excel 与取行越界、C 语言 OJ 的越界与 `-lm` 链接、断言失败与 ASan 释放后使用、C++ 类型转换与漏 include、`javac`/`jar` 打包、MySQL 建库与授权、Windows 上 `python` 跳到应用商店和 WinError 10013、前端接口 404；再往后补了数据结构课设的指针与堆破坏、操作系统的 `pthread`/共享内存/消息队列、Spring Boot 课设的 Bean 与上下文、SQL Server 登录、Vue 3 响应式，以及 pandas 的 `.ix` 与列类型警告；再补编译原理的 flex/bison、图形学的 OpenGL 环境、JavaWeb 的 Servlet/Tomcat 部署、爬虫的 requests 证书与代理。最新补了首次推送 / 克隆的 Git 报错、MySQL 1046/1364、pandas 读 Excel / 空 CSV、npm EJSONPARSE、前端 DOM 空元素绑定事件，以及 Keil C51 L15/C249、STC-ISP 烧录检测、ST-Link、Arduino avrdude、Vivado 与 Quartus 综合报错；随后又补了 Git RPC failed / early EOF / MERGE_HEAD / 嵌套仓库 / config 损坏、Python 缺冒号与意外 EOF、pandas 标量 DataFrame / 找不到工作表 / 无数值列画图、pip SSL 证书失败、Java 构造方法不匹配、C/C++ const 赋值、JS 非法选择器、React 对象 child、Axios 状态码、浏览器 SSL 协议与证书不受信任、Verilog 多驱动与锁存器、STM32CubeIDE 调试启动失败、Keil L250 2KB 限制和 Ubuntu apt 锁；第三批补了 Keil A1163E / L6235E / ST-Link 固件升级、Python 默认参数顺序 / 小写关键字 / 字面量赋值、pandas 列名长度不匹配 / DataFrame 构造 / concat 空列表、Java lambda effectively final / 受检异常未处理、C 重复 main / else 悬空 / expected expression、C++ 漏头文件、前端 ESM import / 浏览器 file:// 资源 / React 18 createRoot / React Router 上下文、Ubuntu apt 找不到包、SQL 重复列名、Vivado Place 30-574 与 Quartus 输出恒定电平警告。

1000 条扩充计划的第一批 +200 条（1145 → 1345）覆盖 C/C++ MSVC 与 GCC 报错码、Java / Go / Rust / Node 高频异常、Python 与 pandas 数据清洗、curl 退出码、前端 React/Vue/Vite/Webpack/浏览器报错、MySQL、Git、Linux、Docker / Kubernetes、Windows 错误码、ESP32 / Arduino、Verilog / FPGA、C#、Kotlin / Swift / Dart / Ruby，以及 PowerShell、Android、iOS、Nginx、MongoDB、CMake、LaTeX、Spark、Hive 等新方向。第二批 +200 条（1345 → 1545）补上了构建工具（CMake、Ninja、Autotools）、云原生（Docker Compose、Kubernetes、Terraform、Ansible）与云平台（AWS、GCP）、数据库与中间件（PostgreSQL、MySQL、SQLite、Redis、Elasticsearch、Kafka）、移动端与桌面软件（Android、iOS、Excel、VBA、MATLAB、LaTeX、R、Julia）、函数式与脚本语言（Haskell、Erlang、Elixir、Perl、Pascal、Fortran）、以及 Node / Webpack / 测试自动化报错。第三批 +200 条（1545 → 1745）补齐了 C/C++ 编译器与链接器（GCC、MSVC、ld、Makefile、gdb、valgrind）、Rust / Go / Zig、STM32 HAL / Keil / ESP-IDF / FreeRTOS、Vivado / Quartus / FPGA、Linux 命令与 Bash、Windows / CMD / PowerShell、SSH / scp / curl、Git 与 Docker，以及证书、编码与压缩归档。第四批 +200 条（1745 → 1945）补上了 Python 标准库与 argparse、NumPy / pandas / matplotlib / scikit-learn / PyTorch / CUDA、Django / Flask、Java 异常与 JDBC、Spring / MyBatis、MySQL / PostgreSQL / SQLite / Oracle / SQL Server、MongoDB / Redis / Elasticsearch / Kafka / RabbitMQ、C# 与 Ruby。第五批 +200 条（1945 → 2145）补齐了 JavaScript / TypeScript、Node 与 Vite / Webpack / Rollup、React / Vue / Next.js / Angular、微信小程序 / uni-app / 鸿蒙、Android / iOS / Flutter、Unity / Godot / Unreal、pytest / Jest / Selenium / Playwright / Cypress、GitHub Actions / Jenkins、Excel / Word / VBA / LaTeX / MATLAB / R / Markdown，以及计算机基础与 OJ 常见运行期报错，整套 1000 条扩充计划至此完成。

### 编程语言与框架
| 分类 | 数量 | 典型报错 |
|------|------|----------|
| **go** | 35 | 未使用变量、类型不匹配、import cycle、死锁、nil 指针、并发写 map、模块代理、调用参数个数不符、短变量声明无新变量、常量溢出 int、JSON 字段类型不匹配、DATA RACE 数据竞争 |
| **python** | 161 | ModuleNotFoundError、SyntaxError、NameError/UnboundLocal、IndexError、循环导入、文件重名、编码、端口占用、sqlite 表不存在、引号括号未配对、Tab 与空格混用、不可哈希类型、JSON 不可序列化、缺冒号、意外 EOF、JSON 多余内容 / 缺逗号、argparse 参数与选项冲突、pickle / configparser / tarfile / SMTP 异常、NotADirectoryError / FileExistsError、subprocess 超时、BrokenProcessPool、asyncio 任务未完成与 Event loop is closed、requests 超时、struct 解包、正则 re.error、csv 空字节 |
| **java** | 117 | cannot find symbol、类型不兼容、缺 return、public 类与文件名不符、包不存在、静态上下文、数组越界、并发修改、依赖版本冲突、缺分号、初始化块抛异常、缺 JavaFX 模块、本地线程栈溢出、比较器违约、构造方法参数不匹配、lambda effectively final、受检异常未处理、PatternSyntaxException、RejectedExecutionException、UnknownHostException、各种 JDBC / SQL 异常、SSLHandshakeException / CertificateException、URI / URL 格式错、NIO 文件异常（FileAlreadyExists / AccessDenied / InvalidPath）、内部类缺外部实例 |
| **cpp** | 48 | undefined reference、段错误、头文件缺失、CMake、make、链接器找不到库、重载歧义、模板推导、vtable、STL 运行时、LNK2019、const char* 转 char*、does not name a type、use of deleted function、引用绑定类型不符、override 没重写虚函数、析构非 virtual、私有成员未用、类型转换歧义、派生类隐藏基类重载 |
| **c** | 83 | 隐式声明、少分号、大括号不配对、类型不兼容、格式符不匹配、找不到 main、stray 字符、double free、ASan 越界、全角标点、注释未闭合、除零崩溃、结构体成员访问、缺 pthread 链接、有符号无符号比较、给 const 只读变量赋值、main 重复定义、else 悬空、重复 case 标签、非常量初始化全局变量、typedef 重复定义、缺参数原型、返回类型不一致 |
| **csharp** | 43 | CS0103/CS1061/CS0029/CS0161/CS0120/CS1503/CS7036、空引用、索引越界、集合修改、程序集加载、SDK 缺失、KeyNotFoundException、ArgumentNullException、ArgumentOutOfRangeException、HttpRequestException、JsonException、DllNotFoundException、BadImageFormatException、MissingMethodException、TaskCanceledException、OverflowException |
| **typescript** | 21 | TS2304/2322/2339/2531/7006、找不到模块、属性无初始化、TS2554 参数个数、TS2769 重载不匹配、TS7053 隐式 any、TS2306 不是模块、TS2688 缺类型声明、TS1016/TS1109、未开 `--jsx` 标志 |
| **spring** | 34 | Bean 创建失败、找不到 Bean、上下文加载失败、数据源配置、端口占用、Whitelabel 404、javax 换 jakarta、BeanDefinition 读取失败、类型转换失败、属性名不存在、无 HTTP 消息转换器、Content-Type 不支持、缺少上传部件、Bean 循环依赖、BindException、DataIntegrityViolation、BadSqlGrammar、NoHandlerFound、MyBatis 绑定语句找不到 / TooManyResults / 参数找不到 |
| **rust** | 33 | 借用检查、move、trait bound、类型不匹配、生命周期、E0433/E0425/E0596/E0599、链接器失败、非 Send 的 future、nightly 特性、unwrap/expect panic、panicked at、UTF-8 字符边界切片、non-exhaustive match、build.rs 失败、BorrowMutError、trait 冲突实现 |
| **kotlin** | 10 | Unresolved reference、空安全、Gradle 插件版本不兼容、缺参数值、Platform declaration clash、类型推断失败 |
| **php / ruby** | 14/15 | Parse error、未定义函数/类、数组键不存在、内存与执行超限、header 已发送、PDO 连不上、TypeError、动态属性废弃、Composer 解析、Rails 常量未定义、记录找不到、缺必填参数、翻译缺失、Validation failed、ArgumentError |
| **dart / flutter** | 19 | Null 断言失败、RenderFlex 溢出、Provider 找不到、方法未定义、pub 版本冲突、资源加载失败、销毁后 setState、缺 Material 祖先、MissingPluginException、iOS 部署版本过低、命名参数与必填参数、BoxConstraints 无限约束 |
| **maven / gradle** | 9/10 | 只有 JRE 没 JDK、插件没绑生命周期、class 文件版本、source 版本不支持、Gradle 与 JDK 不兼容、任务失败、依赖解析、daemon 崩溃、构件传输失败、依赖版本收敛、Gradle 版本过低、daemon 创建失败、JVM 路径无效 |
| **scala / swift / perl / lua** | 5/9/4/2 | 参数不足 / 成员不存在 / 类型参数数量、Swift 缺参数与类型不匹配、SwiftPM 找不到产品、Perl strict refs 与未初始化值、Lua 模块找不到 |
| **elixir / haskell / erlang** | 5/6/2 | No match of right hand side、函数子句不匹配、非穷尽模式、read 解析失败、badarith、未定义函数、arity 不符 |
| **zig / fortran / pascal / asm** | 3/2/2/1 | unreachable 与下标越界、Fortran 数组越界与格式串不符、Pascal 找不到单元与标识符未声明、汇编操作数非法 |
| **objc / clojure / ocaml / crystal / racket / groovy** | 2/1/1/1/1/1 | ARC 禁止手动 release、unrecognized selector、属性找不到、命名空间不在 classpath、符号解析不了、类型不匹配、泛型重载分派失败、合约违例、未绑定标识符、类/属性方法找不到 |
| **wordpress** | 5 | 连不上数据库、卡维护模式、站点严重错误、上传目录没权限、REST 返回非 JSON |
| **symfony** | 4 | 缓存目录不可写、服务不存在、路由找不到、Doctrine 关联映射错 |
| **compiler** | 3 | Bison shift/reduce 与 reduce/reduce 冲突、flex scanner jammed、词法扫描遇到不认识的字符 |

### Web 后端与前端工程
| 分类 | 数量 | 典型报错 |
|------|------|----------|
| **flask** | 7 | TemplateNotFound、没设 secret_key、请求上下文外用了 request、BuildError 反向解析失败、视图没返回合法响应 |
| **fastapi** | 6 | 422 参数校验、Pydantic v1→v2 迁移、uvicorn 加载不了 ASGI、response_model 不符、multipart 依赖缺失 |
| **django** | 19 | DisallowedHost、CSRF 403、TemplateDoesNotExist、FieldError 关键字、get() 多条、ProtectedError、迁移分叉、外键参数类型、缺 app_label、匹配不到对象、Apps aren't loaded yet、表不存在、导入失败 |
| **nestjs / koa** | 5/2 | 依赖注入解析不了、适配器找不到、模块未导入、Provider 未注册、未知依赖、next() 调用多次、ctx 上下文未就绪 |
| **sass** | 2 | 变量未定义、导入的文件找不到 |
| **svelte / nuxt / astro** | 1/3/1 | 组件导入解析不到、SSR 报错、.nuxt 缓存损坏、.astro 组件找不到、服务端禁用模块、构建期解析失败、内容集合找不到 |
| **postman** | 3 | 代理/证书导致请求发不出去、断言失败、集合运行器脚本报错 |
| **openapi** | 1 | 接口规范校验不通过、schema/operationId 报错 |

### 嵌入式与单片机
| 分类 | 数量 | 典型报错 |
|------|------|----------|
| **mcu** | 25 | 单片机 C51 编译（C100/C102/C129/C141/C202/C206/C231/C237/C267/C318、C249 DATA 段太大）、汇编 A45、链接 L1/L2/L10/L16/L104/L107/L210、WARNING L15 中断共用函数、Target not created、XDATA 段太大 |
| **arm** | 42 | Cortex-M 链接 L6218E/L6200E/L6406E/L6407E/L6915E/L6235E/L6242E/L6221E/L6286E/L6220E/L6967E/L6226E/L6788E、半主机与 printf 重定向、HardFault、BusFault / MemManage / UsageFault、未对齐访问、下载失败（No target connected / Flash Download failed / Core is locked）、OpenOCD / CubeProgrammer、SWD 连不上 |
| **stm32** | 7 | HAL_TIMEOUT / HAL_BUSY / HAL_ERROR、I2C 总线一直忙、DMA 传输错误、看门狗复位、SWD 被禁用连不上调试器 |
| **keil** | 4 | armcc #165 参数不足、#130 expected a declaration、声明后未引用、DFP 器件支持包缺失 |
| **verilog** | 14 | 语法错误、隐式线网、多驱动、标识符未声明、位宽不匹配、Quartus Error 10170、multiple constant drivers、inferring latch、输出恒定电平警告 |
| **vhdl** | 6 | 语法错误、标识符未声明、类型不匹配、信号多处驱动、设计单元找不到、infer register edge |
| **fpga** | 28 | 时序 slack 不满足、引脚未约束、组合逻辑成环、比特流生成失败、资源超容量、Vivado Synth 8-439 / 8-5535 / filemgmt 56-176 / BD 41-237 / Common 17-180 / 17-49 / Labtools 27-3222 / Place 30-574、主时钟约束非法、输出无驱动、信号未使用、Quartus 分析与全编译失败、Error 10149 / 10161、未定义实体、Icarus 事件表达式失败 |
| **esp32** | 8 | 烧录连不上芯片、Brownout 供电不足、Guru Meditation 崩溃、组件目录找不到、组件依赖解析失败、esptool 无法识别芯片、idf.py 找不到、Python 依赖版本不符 |
| **arduino** | 5 | 没选开发板/端口、串口被占用、avrdude programmer is not responding、器件签名 Expected signature 不匹配 |
| **freertos** | 5 | 任务栈溢出、堆分配失败、vApplicationMallocFailedHook、vApplicationStackOverflowHook、xTaskCreate 返回 pdFAIL |
| **platformio** | 2 | board ID 不认识、env 配错、目标平台包未安装 |

### 数据科学与机器学习
| 分类 | 数量 | 典型报错 |
|------|------|----------|
| **ml** | 75 | CUDA 显存不足、设备不一致、矩阵维度、反向传播两次、DataLoader 进程被杀、dtype 不匹配、WinError 126、特征与标签样本数不一致、TF 用了 CPU 版、Keras 输入形状、HuggingFace tokenizer / RepositoryNotFoundError、大模型 API 限流与超长上下文、FAISS/Chroma 检索、OpenCV 无显示、sklearn 未 fit、PyTorch reshape / 交叉熵标签越界 / 原地操作 / pickle 局部对象 / 维度越界 / 权重形状不符、CUDA illegal memory access / device-side assert、TF 模型加载失败 |
| **numpy** | 5 | 扁平迭代器下标越界、stack 形状不一致、等分切分不能整除、线性代数要求至少二维、形状无法广播 |
| **pandas** | 14 | 多个列名传入、一维数据、列名长度不匹配、DataFrame 构造、concat 空列表、时间解析失败、分箱边界重复 / 非递增 / 非一维、透视索引重复、时间戳超出纳秒范围、InvalidIndexError、MergeError、没有公共连接列 |
| **matplotlib** | 3 | 中文显示成方块（缺字体）、Invalid RGBA argument、图窗超过 20 个警告 |
| **sklearn** | 3 | 预测时特征名不一致、特征数量不符、模型校验数据失败 |

### 游戏、科学计算与办公
| 分类 | 数量 | 典型报错 |
|------|------|----------|
| **unity** | 16 | MissingReference、引用未在 Inspector 赋值、脚本编译错误、场景未加入构建、缺组件、输入轴未定义、Android 打包失败、脚本丢失、Animator 状态找不到、MissingComponentException、Shader 编译失败、资产引用丢失、资源槽位为空、用 new 创建 MonoBehaviour 被拒 |
| **unreal** | 11 | 模块与引擎版本不符、模块加载失败、找不到 .generated.h、资源丢失、着色器编译失败、打包失败、插件加载失败、包内缺少导入、Shader Map 失败、Fatal error 崩溃 |
| **godot** | 10 | 空实例取属性、方法不存在、节点找不到、资源加载失败、GDScript 语法错误、信号连接失败、缩进错误、访问已释放节点 |
| **matlab** | 16 | 下标越界、函数或变量未定义、矩阵维度不匹配、输入参数不足、下标类型不合法、Parse error、括号不匹配、元胞引用错误、vertcat 维度、奇异矩阵警告、plot 长度不一致 |
| **r** | 12 | 行数不一致、列数多于列名、xlim 需要有限值、if 缺长度、predict 没有适用方法、对象不存在、ggplot 拼接错误、参数匹配歧义、因子层级不匹配、绘图设备问题 |
| **julia** | 7 | UndefVarError、MethodError、BoundsError、包不在当前环境、矩阵维度不匹配、依赖缺失、输入提前结束 |
| **vba** | 11 | Run-time error 6/9/11/13/53/91/1004/438、Compile error、对象必需、Overflow、除零 |
| **excel** | 14 | #REF!、#VALUE!、#DIV/0!、#NUM!、#GETTING_DATA、循环引用、openpyxl 读不了文件、溢出错误、CSV 数字转换、xlsx 损坏、工作表受保护 |
| **latex** | 18 | Undefined control sequence、Missing $ inserted、文件找不到、表格列数不符、Unicode 字符错、引用未定义、Overfull hbox、环境未定义 / 不匹配、双上标、多余大括号、引文未定义、宏包选项冲突、bib 文件找不到、缺 document 环境 |
| **word** | 3 | 文件无法读取（unreadable content）、宏被禁用、交叉引用书签失效（Bookmark not defined / 未定义书签） |
| **wps** | 3 | 文档打不开、文件已损坏、格式兼容与保存格式不支持 |
| **markdown** | 3 | markdownlint MD018 标题缺空格、MD040 代码块缺语言、MD052 引用链接标签未定义 |
| **graphics** | 7 | OpenGL 驱动不支持(65542)、glut.h/glew.h 缺失、glGenBuffers 未声明、无显示器、着色器编译失败、程序链接失败（glfw/glew/glut 未链接）、上下文创建失败、帧缓冲不完整 |

### 数据库与消息队列
| 分类 | 数量 | 典型报错 |
|------|------|----------|
| **oracle** | 12 | ORA-12541、ORA-12514、ORA-00942、ORA-01017、ORA-28000、ORA-01843 月份非法、ORA-01722 数字转换失败、ORA-00936、ORA-00911、ORA-02291 外键父键不存在、ORA-01400 不能插入 NULL |
| **sql** | 30 | 语法错误、表/列不存在、列数不匹配、主键冲突、外键约束、GROUP BY 校验、子查询多行、锁等待与死锁、字段超长、字符集、导入导出限制、重复列名 |
| **postgresql / mysql / sqlite** | 13/16/12 | 表不存在、唯一键冲突、认证失败、连接拒绝、数据库被锁、打不开文件、列不存在、只读、文件损坏、表重名、镜像损坏、库不存在、1046 未选库、1364 字段无默认值、密码过期、索引名重复、Can't DROP、排序规则混用、列已存在、外键 / CHECK 约束、identity 列显式插入、文本转类型失败、除零、事务嵌套 |
| **sqlserver** | 11 | 登录失败(18456)、连接超时、死锁、对象名无效、列名不存在、identity 插入、主键/唯一键冲突、类型转换失败、字符串截断、未声明变量 |
| **elasticsearch** | 8 | 集群 RED、磁盘水位只读、mapping 冲突、索引不存在、版本冲突、search_phase 失败、文档不存在 |
| **clickhouse** | 2 | 内存超限(Code 241)、分区片段过多(Code 252) |
| **redis / mongodb / cassandra / neo4j / mariadb** | 18/16/1/5/1 | 连接拒绝、认证失败、副本不足、WRONGTYPE、内存超限、集群不可用、RDB 持久化失败、副本集无主、唯一索引冲突、命令参数错、未知命令、事务中止、脚本忙、ACL 权限、BSON 过深、过期时间非法、浮点非法、BulkWriteError、网络超时 |
| **rabbitmq / rocketmq / kafka** | 8/1/14 | 连接拒绝、队列积压、队列不存在、NameServer 不通、请求超时、连不上 broker、序列化/反序列化、消息过大、位移提交、非法主题、无 leader、主题已存在、参数不一致、交换器不存在、CONNECTION_FORCED、FRAME_ERROR、位移越界、生产者被隔离、FetchSession 失效 |
| **dm / kingbase / oceanbase / tidb / gaussdb** | 各 1 | 表空间不足、连接被拒、租户内存超限、Region 不可用、认证被拒 |
| **dynamodb / influxdb / hive / spark / bigquery** | 1/1/2/3/1 | 预置吞吐超限、字段类型冲突、Metastore 连不上、SemanticException、容器内存超限、Job aborted、找不到列名 / 表或视图、查询配额超了 |
| **flink / hbase / hadoop** | 2/1/1 | JobManager 提交失败、Checkpoint 做不出来、连不上 Master/ZK、YARN 容器内存超限被驱逐 |
| **grpc** | 1 | 服务/方法找不到、proto 描述符与生成代码版本不一致 |

### 前端与移动端
| 分类 | 数量 | 典型报错 |
|------|------|----------|
| **frontend** | 158 | 原生 JS（读空值、不是函数、未声明、JSON 解析与循环引用、栈溢出、promise、模块化、SSR 环境判断、ESM import 顶层 / 裸模块名、本地 file:// 资源）、给 null 绑定 addEventListener、querySelector 非法选择器、CORS、HMR 不生效、白屏、Vite 预转换失败与依赖过期、Webpack loader 报错、Rollup 解析失败、React / Vue / Next.js / Nuxt / Angular 常见报错（受控输入、无路由匹配、defineProps 作用域、NG0200、表单无值访问器、Suspense 缺 fallback、next/font 拉取失败）、ResizeObserver 循环警告、file:// 下 pushState 失败、本地 ajax 被 CORS 拦、postMessage 目标源不一致、btoa 非 Latin1、CSS 选择器与属性值错误、Cookie 被拒、图片缺 alt、source map 加载失败 |
| **npm / node / yarn** | 12/50/3 | 找不到模块、EACCES、ERESOLVE、EADDRINUSE、ENOENT、EJSONPARSE、404、lockfile 需更新、ERR_MODULE_NOT_FOUND、ERR_REQUIRE_ESM、ERR_UNKNOWN_FILE_EXTENSION、ERR_PACKAGE_PATH_NOT_EXPORTED、ERR_OUT_OF_RANGE、ERR_INVALID_URL、ERR_SOCKET_ALREADY_BOUND、Premature close、ERR_INVALID_ARG_VALUE |
| **pnpm** | 4 | store 损坏、peer 依赖冲突、锁文件与清单不一致、ERR_PNPM_NO_MATCHING_VERSION |
| **android** | 33 | Gradle 同步失败、SDK 未配置、INSTALL_FAILED_*（含 SIGNATURE_MISMATCH / VERIFICATION_FAILURE）、adb 离线、构建 OOM、JDK 版本要求、模拟器进程终止、Android 12 exported 必填、SDK 许可未接受、运行时权限 SecurityException、NDK 未配置、服务被拒、AVD 不存在、Gradle 分发包下载失败、Room 缺迁移、style 资源找不到、通知渠道缺失、DataBinding 类生成失败、主题不兼容、类找不到 |
| **ios** | 14 | 代码签名失败、CocoaPods 报错、Build input file 找不到、Provisioning profile 不含设备、真机库链接模拟器、No destinations、头文件找不到、scheme 找不到、Framework not found、多处命令产出同一文件、符号未定义 |
| **mobile** | 2 | React Native Metro 打包、Android 构建失败 |
| **wxmp** | 8 | 请求域名不在白名单、分包体积超限、页面未注册、app.json 非法 JSON、pages.json 找不到页面、组件未声明、navigateTo 失败、模板根节点不唯一 |
| **harmony** | 3 | hvigor/ohpm 同步失败、hdc 找不到设备、ohpm 依赖找不到 |
| **electron** | 1 | 主进程入口找不到、启动即退出 |
| **ci** | 12 | GitHub Actions 失败 / 密钥缺失 / workflow 语法 / job 超时 / 权限不足 / setup-node 版本解析失败 / 动作解析不到、Jenkins 构建失败 / 沙箱拦截 / Git 拉取失败、GitLab CI 配置错误 |
| **test** | 27 | JUnit、PHPUnit、RSpec、Cypress（测试文件找不到 / 元素不可见）、Playwright（导航失败 / 浏览器启动失败）、Selenium（NoSuchElement / NoSuchFrame / NoAlert / ElementNotInteractable / session not created / TimeoutException）、pytest fixture、unittest 断言失败 / Ran 0 tests、Jest/Vitest 超时 / describe 未定义 / 覆盖率未达标、React act 警告 |
| **lint** | 7 | Prettier、Black、Ruff、Flake8、mypy、ESLint 内部报错、ESLint 插件找不到 |

### 云原生与基础设施
| 分类 | 数量 | 典型报错 |
|------|------|----------|
| **kubernetes** | 19 | ImagePullBackOff、CrashLoopBackOff、Pending、PVC 未绑定、OOMKilled、x509、Helm 发布失败、探针失败、RBAC forbidden、taint 不容忍、unauthorized、selector 不可变、Pod 无匹配 |
| **docker** | 45 | 守护进程未启动、端口占用、entrypoint、Compose 端口冲突与未定义服务、依赖未就绪、删除冲突、容器名占用、构建步骤失败、COPY 找不到文件、挂载权限、磁盘满、架构不匹配、Compose 语法错、No such image / volume / object、volume / network in use、container is not running / is running、Dockerfile 解析错与未知指令、Unable to find image、authentication required、network already exists、insecure registry、Target stage does not exist、bind source 缺失 |
| **terraform** | 4 | 状态锁、Provider 下载失败、状态不一致、资源未声明 |
| **aws / ansible / gcp** | 5/3/2 | 凭证缺失、AccessDenied、区域未配置、NoSuchKey、ListBuckets 拒绝、主机不可达、sudo 密码、module 找不到、无激活账号 |
| **azure / aliyun / cloudflare / vercel** | 各 1 | AADSTS 登录失败、OSS AccessKey 无效、Cloudflare 52x 回源失败、Vercel 构建退出码非零 |
| **nginx / apache / tomcat / iis** | 10/3/4/2 | 端口占用、配置语法、502、403、500.19、应用池崩溃、组件启动失败、Tomcat 404、JSP 编译失败、bio_new_file 失败、proxy_pass URI 正则错、location 不允许、server_name 冲突 |
| **conda / poetry / pip** | 4/4/5 | 渠道连不上、Python 版本无兼容、PackagesNotFoundError、prefix 已存在、锁文件不一致、找不到 pyproject.toml、包要求更高 Python、哈希不匹配、wheel 构建失败 |
| **version / package** | 3/2 | nvm、pyenv、rbenv、apt/dpkg、Homebrew |
| **cmake / ninja / meson / bazel / autotools / vcpkg / conan** | 5/2/1/1/2/1/1 | 找不到 build program、cache 目录不一致、no rule to make target、依赖探测不到、configure 跑不起来、目标不存在、构建中断、找不到包、源码目录不存在 |

### 系统、工具与运维
| 分类 | 数量 | 典型报错 |
|------|------|----------|
| **windows / win** | 40/1 | 命令找不到、执行策略禁止脚本、拒绝访问、端口占用、文件被占用、DLL 缺失、蓝屏崩溃、驱动缺失(Code 28/43)、注册表导入被拒、存储不足、路径语法不正确、目录名无效、文件已存在、CMD 语法错 / 缺操作数 / 批处理标签找不到 / 驱动器未就绪、0x80004005、WinError 183、需要管理员权限、服务无法启动、路径过长 |
| **powershell** | 12 | Cannot find path、Cannot overwrite variable、日期无法解析、值无法转换类型、找不到位置参数、Method invocation failed、null-valued expression、PropertyNotFoundException、Invalid JSON 原语 |
| **wsl** | 4 | 分发版未安装/注册失败、网络不通或 DNS 解析不了、0x800701bc 内核未更新、0x8007019e 功能未启用 |
| **macos** | 4 | xcrun 路径不对、dyld 找不到库、bad CPU type、Gatekeeper 拦截 |
| **linux** | 64 | Permission denied、command not found、shell 语法、SELinux、iptables、NFS、bad interpreter、CRLF、段错误、OOM、磁盘/inode 满、动态库缺失、glibc 版本、只读文件系统、sudo、make、SSH、串口没权限、apt/dpkg 锁、apt 找不到包、cp / mv / rm / ls / mkdir / touch / chown / tar / date / basename / dirname / dnf / yum / mount / kill / grep / ln 的常见报错、find 路径顺序、inotify 上限 |
| **shell / awk / sed** | 8/2/2 | unbound variable、重定向歧义 / 语法错、数组下标非法、integer expression expected、operand expected、变量名非法、source 缺文件名、awk 打不开文件、sed 替换表达式错 |
| **network** | 61 | curl 全套错误码(6/7/28/35/51/55/56/60)、wget、ssh（连接关闭、算法协商失败、no matching key exchange / host key / no mutual signature、认证全失败、主版本不一致、permission denied）、scp lost connection、DNS、HTTP 4xx/5xx（含 400/405/409/415/429）、代理、ECONNRESET、WebSocket 握手、HTTP/2 协议错误、浏览器 SSL 协议错误、证书颁发机构不受信任、Unable to negotiate |
| **system** | 9 | Too many open files、OOM Killed、inode 耗尽、Resource unavailable、systemd 失败 / Unit not found、环境变量未设置、SIGQUIT 退出 |
| **git** | 54 | 无关历史、detached HEAD、合并冲突、SSH 密钥、Git LFS、文件名过长、本地修改会被覆盖、index.lock、rebase 中断、对象损坏、没配身份、子模块未初始化、被服务端钩子拒绝、src refspec 不匹配、没设上游分支、origin 已存在、clone 目标已存在、LF/CRLF 警告、ambiguous argument、RPC failed、early EOF、MERGE_HEAD、嵌套仓库、config 损坏、cannot lock ref、remote HEAD 损坏、分支已存在、tag 已存在、远端仓库不存在、远端路径不是仓库、不是 work tree、写 index 失败、分支不是祖先、unborn branch、分支已分叉、couldn't find remote ref、受保护分支推送被拒、无法删除当前分支、branch not found、不认识的子命令、No stash entries、Not possible to fast-forward、端口 443 超时、终端提示被禁用 |
| **security** | 16 | 证书过期、certbot 续期失败、SSH 私钥权限过松、证书域名不匹配、TLS 版本谈不拢、GPG 缺公钥 / 签名失败 / 缺私钥、DH 密钥过短、混合内容、JWT 失效、密钥泄露被拦、OAuth 回调不匹配、CSP 拦截、未知签发机构、哈希摘要不匹配 |
| **gcc / gdb / msvc / ld** | 2/1/2/3 | unrecognized command-line option、internal compiler error、C1001、No symbol table、LNK1181、relocation truncated to fit、wrong format、cannot find entry symbol |
| **makefile / valgrind** | 1/4 | missing separator、Invalid read / write of size、条件跳转用未初始化值、Mismatched free/delete |
| **editor / email / encoding** | 8/2/4 | Vim swap、tmux 会话、SMTP 认证 / 收件人被拒、BOM 编码、非法 base64、非法 UTF-8、非法字符 |
| **archive** | 8 | 压缩包损坏（不可预料的压缩文件末端、CRC 校验失败、中央目录缺失）、加密压缩包要密码、不是 tar 包、gzip / bzip2 提前结束 |
| **mcp** | 1 | 服务端启动失败、JSON-RPC 握手阶段退出断开 |
| **oj** | 9 | 判题结果：Wrong Answer、Time Limit Exceeded、Memory Limit Exceeded、Runtime Error、Presentation Error、Compilation Error、Output Limit Exceeded、多组输入读不对、ASan heap-buffer-overflow |
| **general** | 23 | 权限不足、连接拒绝、连接超时、SSL 证书、磁盘已满、死循环、Trace/breakpoint trap、SIGABRT、out of memory、Run-Time Check Failure #2 栈被写坏、memory leak，以及编译失败/链接错误/文件找不到/程序崩溃/缺少依赖/版本不兼容/内存不足/npm 安装失败/串口打不开等只说结果的通用口语条 |

词库是项目的生命线，欢迎 PR 补充——见 [CONTRIBUTING.md](CONTRIBUTING.md)。同一个错误（如 `ECONNREFUSED`）可能匹配到多个工具的词条，结果按相关度排序并标注分类，照着你的实际环境选即可。`general` 分类是**通用兜底**：当报错不带具体工具上下文时，会给出系统级的排查方向。