# 收录的报错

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
