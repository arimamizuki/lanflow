# LanFlow 实现方案

## 1. 端到端数据流

源文件先经过 Lexer.tokenize，得到带有行列信息的 Token 列表。Parser.parse 使用递归下降解析顶层函数和语句，使用 Pratt 解析器处理二元表达式优先级。解析结果是 ast.py 中的 Program、FunctionDecl、Block、Stmt 和 Expr 节点。

compiler.py 提供三个稳定入口。

- parse_source 只完成词法和语法。
- check_source 在 AST 上运行 TypeChecker。
- run_source 在检查通过后调用 Interpreter。

CLI 的 check 命令用于编辑器和持续集成，run 命令用于示例执行。

## 2. 静态检查边界

当前 TypeChecker 已经检查以下不变量。

1. 程序必须包含 main 函数。
2. 变量初始化类型和显式类型一致。
3. 算术、逻辑和比较运算符使用正确的操作数类型。
4. 函数调用参数个数和参数类型匹配。
5. let 绑定不可赋值，var 绑定可以赋值。
6. send 的消息变量在当前函数环境内变为 moved，后续读取会报错。
7. for-in 只接受 Array<T>。
8. return 表达式类型与函数返回类型一致。
9. Float64、Char、Text/Char 拼接和 Array<T> 下标表达式的类型正确性。
10. 数组下标必须是 Int32，越界在运行时转换为带源码位置的 LanFlowError。
11. do-while 至少执行一次，并在条件位置检查 Bool 类型。
12. record 字面量必须提供全部字段且字段类型匹配；字段写入要求绑定为 var。
13. enum 值只能来自已声明 variant；match 必须覆盖 enum 的全部 variant，重复或遗漏都会报错。
14. Option/Result 构造器和 unwrap 由统一运行时值表示；try/catch 只捕获 LanFlowError，并把诊断文本绑定到 catch 变量。
15. lambda 使用词法环境捕获；module/import 递归加载相对路径，并在导入栈中检测循环依赖。
16. type alias 在 TypeChecker 中递归展开并检测别名环；as 只允许显式数值转换，禁止无规则的隐式窄化。
17. C11 后端先验证标量函数、局部变量、表达式、返回和 print；遇到尚未固定 ABI 的 record/channel/闭包节点会明确拒绝生成。
18. 泛型函数在调用点按实参推导类型并替换返回类型；约束、泛型 record 和完整单态化属于后续阶段。
19. defer 块在当前作用域退出时逆序执行，ReturnSignal、LanFlowError 和循环控制都会经过清理路径。
20. interface/impl 检查方法签名和实现完整性；`receiver.method()` 在类型检查和解释器中注入 receiver 参数。
21. effects 标注形成调用边界：声明为 `effects {cpu}` 的函数不能调用 IO 或并发操作；未标注函数保持开放集合以兼容现有程序。
22. stage 记录容量和效果集合，pipeline 检查每条边的两端 stage 是否存在；调度、背压和运行时队列仍由后续执行层提供。
23. `emit-ir` 输出标量函数的 SSA 文本 IR；完整控制流基本块、phi、所有权事实和优化 pass 仍在中端路线中。
24. `for` 支持半开区间 `start..end`，区间端点必须为 Int32，运行时使用 Python range 的半开语义。
25. Mutex<T> 使用 RLock 实现显式 lock/unlock，Atomic<T> 使用独立锁实现原子 load/store，相关内置调用受 concurrency effect 约束。
26. FileCap 是显式能力值，read_file 要求 FileCap 和 io effect，并返回 Result<Text, Text>。
27. async 块创建 Future<Unit> 并在后台线程运行，await 等待完成并传播 LanFlowError，调度器、取消和 Future<T> 返回值仍待完善。
28. if 表达式要求两个分支类型一致，并返回该类型的值。
29. match 表达式要求枚举 variant 穷尽且所有分支类型一致，运行时返回选中分支的值。
30. 位运算 `&`、`|`、`^` 和移位 `<<`、`>>` 只接受 Int32 操作数。
31. UInt8/UInt16/UInt32/UInt64 支持字面量范围检查和基础整数运算，后续需要补充溢出策略和完整 ABI。
32. 复合赋值在解析阶段展开为读取、二元运算和写回，继续使用 var 可变性和类型检查规则。
33. 数组下标赋值要求数组绑定为 var，并检查下标和元素类型。
34. 类型检查器维护循环深度，函数、stage 和闭包边界重置该状态；循环外的 break/continue 会在检查阶段拒绝。
35. 泛型函数可写 `where T: Interface` 约束；调用点完成类型推导后，必须找到目标类型对应的 interface/impl，否则拒绝调用。
36. `select(channel)` 和 `select([channel_a, channel_b])` 提供非阻塞轮询，返回 `Option<T>`；分支式 select 已加入，相同通道集合使用轮询游标保证公平性。
37. 类型名解析会在类型上下文把词法层的 `>>` 移位 token 拆成两个泛型闭合符，因此 `Array<Channel<Int32>>` 可以无空格解析。
38. 分支式 `select` 支持 `case value = recv(channel) => { ... }` 和 `default => { ... }`；类型检查验证接收类型，运行时按 case 顺序执行第一个就绪分支。
39. select 对相同通道集合维护轮询游标；多个通道同时就绪时从上次位置继续，避免固定优先级造成饥饿。
40. pipeline 边可写成 `feedback source -> target`；普通边参与环路检查，包含显式 feedback 边的循环才会被放行，重复边仍然拒绝。
41. C11 后端先发出所有函数原型，再发出函数体，保证前向调用在标准 C11 编译器中不依赖隐式声明。
42. spawn 捕获检查拒绝共享普通可变绑定；只有 Channel、Mutex 和 Atomic 等同步对象可以跨任务共享，普通可变数据必须显式改为消息传递或加锁。
43. Result 表达式支持 Rust 风格 `?`：类型检查器要求操作数为 `Result<T, E>`，当前函数返回 `Result<_, E>` 且错误类型一致；解释器遇到 Err 时用内部传播信号直接返回调用边界。
44. 元组支持异构 `Tuple<T...>` 类型、`(a, b)` 字面量和常量下标；类型检查阶段验证下标范围，解释器使用不可变 Python tuple 保存值。
45. 映射支持 `Map<K,V>` 类型、`Map{key: value}` 字面量、键索引和可变更新；类型检查器分别验证键和值类型，缺失键由解释器报告明确错误。
46. 无符号整数的 `&`、`|`、`^`、`<<` 和 `>>` 结果保持左操作数的 `UInt8/UInt16/UInt32/UInt64` 类型，避免位运算后意外退化为 `Int32`。
47. 条件语句支持多个 `elif` 分支，解析器将其折叠为嵌套 `IfStmt`，因此类型检查和解释执行继续共享同一套分支语义。
48. 映射提供 `map_get(map, key) -> Option<V>` 和 `map_contains(map, key) -> Bool`，调用点检查键类型，缺失键走 `none` 分支。

TypeChecker 目前以函数内环境做局部检查。if、while、for 和 spawn 使用环境副本，下一阶段应改为控制流图上的数据流合并，以准确处理分支中的 moved 状态。

## 3. 解释器运行时

Interpreter 使用 Environment 保存名称到 Cell 的映射。Cell 除了值之外还保存 moved 标志。Channel 基于 Python queue.Queue 实现有界队列，send 在队列满时阻塞，recv 在队列为空且未关闭时等待，关闭且队列为空时返回 None。

spawn 为每个语句块创建守护线程。当前版本在检查阶段拒绝捕获普通可变绑定，仅允许不可变值和同步对象跨任务共享；生产级实现仍需把允许传入任务的值复制或转移到独立任务环境。

## 4. 由原型升级到编译器

第一阶段可以把解释器的 CallExpr、send、recv、spawn 和数组操作降低为简单 SSA 指令。第二阶段实现基本块、控制流边和 phi 节点，把所有权状态作为数据流事实附着在值上。第三阶段将 SSA 指令映射到 LLVM IR 或 C11，并把 Channel 操作映射到一个小型运行时库。

建议的后端接口如下。

~~~text
lower(program: Program) -> Module
optimize(module: Module, level: int) -> Module
emit_llvm(module: Module) -> str
emit_c11(module: Module) -> str
~~~

## 5. 测试证据

tests/test_lanflow.py 覆盖词法、语法、静态类型、record 字段、移动后使用、数值/字符/下标、算术执行和通道执行。当前验证命令为：

~~~powershell
python -m unittest discover -s tests -v
python -m compileall -q lanflow
python -m lanflow.cli examples\hello.lf check
python -m lanflow.cli examples\hello.lf run
~~~

三个示例的预期行为如下。

| 示例 | check | run |
| --- | --- | --- |
| hello.lf | ok | 打印 42 |
| control_flow.lf | ok | 打印 6 |
| channel.lf | ok | 打印 41，main 返回 42 |

## 6. 当前限制

原型没有把报告中所有语法都实现为可执行代码。interface、效果系统和 C ABI 目前仍属于设计规格。Option/Result、闭包和模块已有教学型运行时实现，后续还需要把它们扩展为完整的类型推导、可见性和跨模块边界检查。
