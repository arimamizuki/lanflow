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
17. C11 后端先验证标量函数、局部变量、表达式、返回和 print，再降低 `if`、`while`、`do-while`、赋值、`break` 和 `continue`；遇到尚未固定 ABI 的 record/channel/闭包节点会明确拒绝生成。
18. 泛型函数在调用点按实参推导类型并替换返回类型；约束、泛型 record 和完整单态化属于后续阶段。
19. defer 块在当前作用域退出时逆序执行，ReturnSignal、LanFlowError 和循环控制都会经过清理路径。
20. interface/impl 检查方法签名和实现完整性；`receiver.method()` 在类型检查和解释器中注入 receiver 参数。
21. effects 标注形成调用边界：声明为 `effects {cpu}` 的函数不能调用 IO 或并发操作；未标注函数保持开放集合以兼容现有程序。
22. stage 记录容量和效果集合，pipeline 检查每条边的两端 stage 是否存在；调度、背压和运行时队列仍由后续执行层提供。
23. `emit-ir` 输出标量函数的 SSA 文本 IR；当前已经支持嵌套 `if/else` 的基本块、分支跳转和 phi 合并，循环、所有权事实和优化 pass 仍在中端路线中。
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

TypeChecker 目前以函数内环境做局部检查。if、while、for 和 spawn 使用环境副本，下一阶段应改为控制流图上的数据流合并，以准确处理分支中的 moved 状态。SSA lowering 已经为嵌套 `if/else` 建立 then、else 和 join 基本块，并在赋值结果不同的情况下生成 phi。循环仍需要扩展为统一的函数级 CFG。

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

## 2026-12-04 SSA CFG 与 moved 状态补充

SSA lowering 现已为 while 与 do-while 保留循环头、循环体、条件块和退出块的可达前驱。循环体内的赋值与 `send` 移动都会进入循环头 phi，while 的多条 continue 回边全部写入 phi 参数，break 与条件退出会在 loop_exit 合并。if/else 与循环退出的 phi 会传播 `[moved]` 状态，读取 moved binding 报错，重新赋值后恢复可读。

## Phase 3 收尾

Phase 3 已完成 SSA 优化与控制流覆盖。`optimize_ssa(module, level)` 在保持 phi、终结指令和 call 副作用的前提下执行常量折叠、移位折叠、无副作用 move 传播和死代码删除。SSA lowering 支持范围 `for`、步进、`break`、`continue` 与 `IfExpr`，并在合并点传播 moved 状态。

C11 后端支持 `record` 定义和字面量、字段读写、`enum` 与 `match` 到 `switch`、半开范围 `for` 和递归 `type alias` 展开。`channel`、`send`、`recv`、`spawn`、`await` 等尚未固定 ABI 的能力会在 C11 生成前明确拒绝。专项回归和验收命令见 `reports/lanflow/lanflow_phase3_update.md`。

## Phase 4 编译扩面与执行加速

Phase 4 围绕“把高级特性接入原生 C11”和“加速解释器热路径”落地了两项改进：

- **泛型单态化与值语义 C11 ABI（`lanflow/monomorph.py`、`lanflow/backend.py`、`lanflow/typesys.py`）**：`TypeChecker` 缓存并精化表达式 `inferred_type`；`monomorphize_program` 按调用点实参类型特化泛型函数；`emit_c11` 支持泛型函数、`impl` 静态方法、`Option<T>`、`Result<T, E>` 与 `?` 提前返回、`Tuple<T...>`、`Array<T>`（字面量/下标读写/`len`/`for`）、`IfExpr`、`MatchExpr` 和 `Text` 拼接，并在本机 `gcc -std=c11 -O2` 通过端到端结果一致性测试。
- **解释器扁平槽 VM 与高效通道（`lanflow/fastvm.py`、`lanflow/interpreter.py`）**：引入 `_Compiler` + `_exec_compiled` 扁平局部变量槽位执行循环与函数热路径，替代每轮迭代字典分配与异常跳转；`Channel` 改用 `collections.deque` + `threading.Condition` 消除 50ms 轮询等待。
- **解析修复（`lanflow/parser.py`）**：补全 `TokenKind.AMP`（`&`）运算符优先级。详细基准与验证见 `reports/lanflow/lanflow_phase4_update.md`。

## Phase 5A 原生性能内核

Phase 5A 聚焦 C11 后端生成代码本身的性能与内存行为（`lanflow/backend.py`）：

- **开放寻址哈希表 `LFMap`**：`Map<K, V>` 由线性查找改为开放寻址 + 线性探测；`Text` 键用 FNV-1a，整数键用位混合哈希，负载因子达到 0.7 时 `lf_map_rehash_*` 扩容（容量为 2 的幂）。查找/插入均摊 O(1)。
- **作用域 Arena（`LFArena`）**：参数与返回类型均不含 `Array`/`Map`/`Text`、且函数体内确有堆分配（数组/Map 字面量、Map 写入、`Text` 拼接）的函数，在入口声明 `LFArena _arena = {0};`，所有返回路径（含 `?` 提前返回）先把返回值求到临时变量，再 `lf_arena_free(&_arena)`。会逃逸堆数据的函数仍走 `NULL` arena（`calloc`），不会产生悬垂指针。
- **循环边界检查消除**：`for i in 0..len(arr)`（起点为非负字面量，且循环体内不重新赋值 `arr` 或 `i`）中的 `arr[i]` 读写直接生成 `arr.data[i]`；其他下标仍走带检查的 `lf_arr_get_*`/`lf_arr_set_*`。
- **`restrict` 与声明顺序**：运行时辅助函数参数加 `restrict`；`record` 与 `LFArray_*`/`LFOption_*`/`LFResult_*`/`LFTuple_*`/`LFMap_*` 辅助类型按依赖拓扑排序输出，支持 `record` 内嵌 `Array<Point>`/`Option<Point>`。

验证与基准见 `reports/lanflow/lanflow_phase5a_update.md`。

## Phase 5B：SSA LICM、LLVM IR、`comptime` 与 `extern "C"` FFI

Phase 5B 补齐编译期求值、C FFI 零开销调用、SSA 循坏不变量外提与 LLVM IR 后端：

- **`comptime` 编译期求值（`lanflow/typesys.py`、`lanflow/ast.py`、`lanflow/parser.py`）**：支持 `comptime <expr>`（含嵌套与纯递归函数）。`TypeChecker` 在纯效果集合 `set()` 下检查，禁用 I/O、并发与外部运行时变量捕获；类型检查结束前带 5 秒超时在编译期折叠成带类型的字面量节点（标量与 `Text`），C11 输出不再保留运行时调用。
- **`extern "C"` FFI 与 `lanflow build`（`lanflow/backend.py`、`lanflow/compiler.py`、`lanflow/cli.py`）**：支持 `extern "C" fn name(params) -> T`（限制为标量/`Text`/`Unit` 等 C ABI 安全类型，调用需要 `ffi` 效果）；C11 后端输出标准 `extern` 原型，`lanflow build <file> -o <exe> [--c-src <file>] [-l <lib>]` 调用 `gcc -std=c11 -Wall` 一键编链。跨模块 `import` 同步合并 `externs`。
- **SSA LICM 与 LLVM IR 后端（`lanflow/ir.py`、`lanflow/llvm_backend.py`）**：`optimize_ssa` 增加 `_hoist_loop_invariants`，按不动点将纯且不可陷阱（排除 `/`、`%`）的循环不变量外提至唯一前驱跳转块；新增 `emit_llvm(module, target, optimize) -> LLVMModule` 生成 LLVM opaque-pointer（`.ll`）IR 并接入 CLI `lanflow emit-llvm`。

详细验证见 `reports/lanflow/lanflow_phase5b_update.md`。

## Phase 6A：带载荷代数枚举、局部双向推导与泛型数据结构单态化

Phase 6A 聚焦前中端语言表达力提升并保持 C11 原生闭环：

- **带载荷代数枚举 ADT 与 `PatternChecker`（`lanflow/ast.py`、`lanflow/parser.py`、`lanflow/typesys.py`）**：支持 `enum Shape { Circle(Int32), Rect(Int32, Int32), Empty }` 与 `enum Box<T> { Full(T), NoneBox }`，`match` 语句和表达式支持绑定解构、`PairVal.Two(a, _)` 部分忽略和 `_ => ...` 通配分支；`PatternChecker`（返回 `ExhaustivenessReport`）统一校验漏分支、重复/不可达分支与参数数量。
- **局部双向类型推导与多约束（`lanflow/typesys.py`、`lanflow/parser.py`）**：支持无标注 `let` 推导（含泛型 `Pair { ... }`、`Box.Full(...)`）、上下文下推至 `[]` / `none()` / `Box.Empty`、省略参数/返回类型标注的 `LambdaExpr` 双向推导，以及 `where T: A + B` 多重接口约束。
- **泛型数据结构单态化与 C11 Tagged Union（`lanflow/monomorph.py`、`lanflow/backend.py`、`lanflow/interpreter.py`、`lanflow/fastvm.py`）**：`monomorph.py` 支持泛型 `record`/`enum` 按具体实例特化（含字段/载荷中的嵌套泛型），`backend.py` 对带载荷枚举生成 ISO C11 tagged union（`Tag + union { struct ... } as` + 内联构造器 + 前序 `prelude` 解构），纳入 `_is_heap_free_type` 与拓扑排序，并通过 `gcc -std=c11 -O2 -Wall` 零警告运行校验；解释器与 `_FastVM` 同步保持完整语义一致。

详细验证见 `reports/lanflow/lanflow_phase6a_update.md`。

## Phase 6B：Rust 级借用检查器与零成本 C11 指针输出

Phase 6B 在保持日常值语义/Arena 易用性的同时引入只读/可变借用与 NLL 生命周期安全检查：

- **引用语法与类型检查（`lanflow/token.py`、`lanflow/ast.py`、`lanflow/parser.py`、`lanflow/typesys.py`）**：新增 `mut` 关键字、`&T`（`Ref<T>`）与 `&mut T`（`MutRef<T>`）、`BorrowExpr`、`DerefExpr`、`DerefAssignStmt`，支持结构体与下标自动解引用穿透；禁用向不可变变量借 `&mut` 与通过 `&T` 写入，允许 `&mut T -> &T` 协变传递。
- **NLL 借用检查引擎 `Borrowck`（`lanflow/borrowck.py`）**：提供 `Borrowck.check(program) -> OwnershipFacts`。结合块级末次使用活性分析（非重叠 `&x` 后可合法再借 `&mut x`），严格拦截共享/可变冲突（含函数多参数同源借用）、借用期原值读写或 `send` 移动、以及 `return &local`（含间接引用链）悬垂逃逸。
- **执行与 C11 零成本代码生成（`lanflow/interpreter.py`、`lanflow/fastvm.py`、`lanflow/backend.py`）**：解释器提供 `RefValue` 原地引用语义，`_FastVM` 对含引用形参或借用解引操作安全回退；C11 后端输出 `const T *` / `T *`（形参附 `restrict`）、右值只读临时变量兜底、自动 `->` 解引用，`MutRef<Array/Map/Text>` 形参自动关闭局部 `LFArena` 防止悬垂。

详细验证见 `reports/lanflow/lanflow_phase6b_update.md`。

## Phase 6C：中端 SSA 升级与统一 `SSA → C11` 后端

Phase 6C 完成全特性中端 SSA 降级升级，并建立独立且真实的 `SSA → C11` 直接编译管线（不再经由 AST 回落）：

- **SSA 全特性降级与优化升级（`lanflow/ir.py`）**：
  - 扩充 `IRFunction.value_types`（含参数、复合字面量、`cast`、`enum.make`/`enum.is_tag`/`enum.field` 与 `phi` 类型传播）及 `IRModule` 元数据（`externs`、`records`、`enums`、`type_aliases`、`impls`）；
  - 新增 `record.make`/`field.get`/`field.set`、`array.make`/`map.make`/`tuple.make`、`index.get`/`index.set`、`borrow.var`/`borrow.field`/`borrow.index`/`borrow.val`、`deref.get`/`deref.set`、`enum.make`/`enum.is_tag`/`enum.field`、`try.unwrap` 及 `for x in Array` 降级；
  - 修复 `IfExpr` / `MatchExpr` 在表达式中切换当前块后的控制流衔接问题（`self._cur_block` 传播与 `_emit_expr`）；
  - `optimize_ssa` 增加交换律 CSE 归一化、固定寄存（`borrow.*`/`field.set`/`index.set`）保护与可靠诱导变量数组越界检查消除（`_eliminate_ssa_bounds_checks`，生成 `index.get_unchecked`/`index.set_unchecked`）。
- **独立 `SSA → C11` 后端（`lanflow/ssa_backend.py`、`lanflow/backend.py`）**：复用 `_CEmitter` 的类型/结构体/标签枚举/运行时模板辅助提取（`_collect_type_defs`、`_assemble_c_unit`），并修复 `Array`/`Map` 构造宏中 `const const char *` 重复声明警告；`_SSAC11Emitter` 直接遍历可达 SSA CFG（`_bb_*` 标签、入口与回边并行 `phi` 临时暂存拷贝、`index.*_unchecked -> .data[idx]`、`LFArena` 按需自动回收）生成无 `-Wall` 警告的 ISO C11。
- **编译器、CLI 与基准对接（`lanflow/compiler.py`、`lanflow/cli.py`、`benchmarks/run_benchmarks.py`）**：提供 `emit_c11_ssa_source`/`emit_c11_ssa_file` 及 `via_ssa=True` 接口，`lanflow emit-c` / `build` 支持 `--via-ssa` 与 `--opt 0..3`；基准新增 `W1_ssa_c11_100M_O3`（26.308 ms）与 `W1_ssa_c11_bounds_elim_O3`（13.861 ms），与 AST C11 与解释器结果完全一致。

详细验证见 `reports/lanflow/lanflow_phase6c_update.md`。

## Phase 6D：CPython 生态兼容桥（`py_import` / `PyValue`）

Phase 6D 打通 LanFlow 与本机 CPython / PyPI 第三方库生态的双向互操作，同时保持纯 LanFlow 原生二进制零依赖：

- **语法、类型系统与多文件合并（`lanflow/token.py`、`lanflow/ast.py`、`lanflow/parser.py`、`lanflow/typesys.py`、`lanflow/monomorph.py`、`lanflow/compiler.py`）**：
  - 新增 `py_import <module|"module.sub"> [as alias]` 顶层声明及 `PyImportDecl`（默认别名为末段模块名，跨文件 `import` 与 `monomorph.py` 自动保留合并）。
  - 新增不透明句柄类型 `PyValue` 及安全转换原语 `py_int`/`py_float`/`py_bool`/`py_text`/`py_len`/`py_from`；支持对 `PyValue` 属性访问（`m.pi`）、方法/可调用对象调用（自动封送标量、`Array<T>`、`Map<K, V>` 与 `PyValue`）、下标读写（`d["k"]` / `d["k"] = v`）及 `print(PyValue)`；禁止在 `comptime` 中调用 Python，并检查 `py_from`/参数可封送类型与别名冲突。
- **解释器、`FastVM` 与双 C11/SSA 后端按需编链（`lanflow/interpreter.py`、`lanflow/fastvm.py`、`lanflow/backend.py`、`lanflow/ir.py`、`lanflow/ssa_backend.py`）**：
  - 解释器直接通过 `importlib.import_module` 接入本机/PyPI 模块，`FastVM` 对含 `PyValue`/`py_import` 函数安全回退解释器。
  - AST C11 与 SSA→C11 共同复用 `_CEmitter` 中的 CPython C-API 运行时模板（`PyConfig`/`Py_InitializeFromConfig` 于 `main` 入口首行统一初始化，`lf_py_box_*`/`lf_py_as_*`/`lf_py_call*`/`lf_py_getitem`/`lf_py_setitem` 正确维护引用计数，`py_text` 接入 `LFArena` 按需分配，并同步修复双后端 `Text == Text` 使用 `strcmp` 消除 `-Waddress`）。
  - **零额外依赖门禁**：仅当生成 C 代码包含 `#include <Python.h>` 时，`compiler.py` `_compile_c11_binary` 才自动注入本机 Python 头文件路径、`LF_PY_HOME` 与动态库链接参数；普通纯 LanFlow 程序完全不引入 Python 依赖。

详细验证见 `reports/lanflow/lanflow_phase6d_update.md`。

## Phase 6E：创新优化验证与双重准入落地（Auto-SoA + 逃逸证明栈上数组提升）

Phase 6E 严格遵循 `ROADMAP_TO_BEST.md` 的 **Bug-Free + Effectiveness 双重门禁**，先做真机 `-O3` 实验筛查后再合入主干：

- **被实测淘汰的候选方案**：对运行时普通 `for i in s..e` 在 `lf_arr_get` 前额外克隆 `if (s >= 0 && e <= len)` 快路径分支在本地 MinGW GCC 8.1.0 `-O3` 实测为 `9.0 ms vs 9.0 ms`（`static inline` 已被编译器自行外提化简，无额外收益），依门禁规则直接舍弃，不引入代码膨胀。
- **所有权驱动的 Auto-SoA 与冷字段列裁剪（`lanflow/ir.py`、`lanflow/ssa_backend.py`）**：
  - `optimize_ssa(..., level=2)` 中新增 `_analyze_memory_layouts`：识别局部未逃逸 `Array<Record>`（通过 `move_closure` 验证仅用于 `len`/`index.get[_unchecked]` 且元素只进入 `field.get`），收集实际被读取的热字段 `used_fields`，并标记可完全消除结构体构造的 `elide_records`（严格要求定义与数组构造同基本块且无外部使用）。
  - `_SSAC11Emitter` 将热字段改写为连续列存储（`<= 256` 元素直接驻留栈上数组 `_soa_<id>_<fld>[N]`，更大规模用 `LFArena` `restrict` 列指针），对未触发消除的动态下标继续通过 `lf_check_idx` 保持越界陷阱语义一致；所有冷字段读写与中间结构体全部裁剪。
- **逃逸证明的栈上数组提升（`lanflow/ir.py`、`lanflow/ssa_backend.py`）**：
  - 对 `1 <= N <= 256` 且生命周期未逃出当前函数（不进入 `ret`/`phi`/`borrow.*`/结构体/Map/外调）的固定 `array.make` 标为 `stack_arrays`，在 `ssa_backend.py` 中直接绑定至函数栈数组 `_stk_<id>[N]`，若无其他堆操作则直接免除 `LFArena` 声明与 `malloc`/`free` 开销。
- **双重门禁验证（`benchmarks/run_benchmarks.py`、`tests/test_lanflow.py`）**：
  - `Phase6EInnovationGateTests` 覆盖四方等价（`Interpreter ≡ AST C11 ≡ SSA opt=1 ≡ SSA opt=2`）、`gcc -std=c11 -O2 -Wall` 零警告及逃逸/`phi`/越界陷阱保守回退；`W5` 与 `W6` 实测分别获得从 `67.229 ms → 43.19 ms` 与 `88.732 ms → 19.559 ms` 的可复现加速。

详细验证见 `reports/lanflow/lanflow_phase6e_update.md`。

## Phase 7A：原生多核并发运行时与无锁 MPMC Channel

Phase 7A 打通 LanFlow 在 **Interpreter ≡ AST C11 ≡ SSA→C11** 三端完全等价的原生多核并发执行能力，并确保非并发纯程序维持零线程/原子头文件膨胀：

- **前端类型、确定性重放与解释器对齐（`lanflow/typesys.py`、`lanflow/interpreter.py`、`lanflow/fastvm.py`、`lanflow/monomorph.py`、`lanflow/compiler.py`）**：
  - 新增 `CancelToken` 类型与 `mutex_get` / `mutex_set` / `atomic_add` / `cancel_token` / `cancel` / `is_cancelled` 原语（均纳入 `COMPTIME_IMPURE_BUILTINS` 与 `concurrency` 效果集），支持 `AsyncExpr` 从 `return` 语句双向推导 `Future<T>`，`SpawnStmt`/`AsyncExpr` 均精确记录 `captured_vars` 并随 `monomorph.py` 单态化保留替换。
  - `Interpreter` 与 `run_source(..., seed=...)` 支持 `select(Array<Channel<T>>)` 的可复现轮询随机种子调度；`_Compiler` 对并发类型安全回退解释器。
- **零唤醒丢失的缓存行对齐 Vyukov 无锁 MPMC 运行时与 AST C11（`lanflow/backend.py`）**：
  - 按需引入条件头（Windows `_WIN32_WINNT 0x0600` + `INIT_ONCE` / `CRITICAL_SECTION` / `CONDITION_VARIABLE` / `_beginthreadex`；POSIX `PTHREAD_MUTEX_INITIALIZER` / `pthread_mutex_t` / `pthread_cond_t` / `pthread_t`）与 C11 `<stdatomic.h>`；非并发纯程序通过 `_program_uses_concurrency` 零侵入跳过。
  - 实现缓存行填充（`_Alignas(64)`）的 Vyukov 无锁有界 MPMC `LFChannel_<T>`（`SeqCst` 双边 fence 防唤醒丢失，非 2 幂容量保留精确背压流控）、可重入 `LFMutex_<T>`、`LFAtomic_<T>`（含 `lf_atomic_add_*`）、`LFFuture_<T>`、`LFCancelToken`（提供低延迟原子取消标志与 `is_cancelled` 轮询检查）、`lf_runtime_spawn`/`lf_runtime_join_all`（`InitOnceExecuteOnce`/`PTHREAD_MUTEX_INITIALIZER` 线程安全一次初始化 + 锁内登记线程句柄，在含 `return` / `?` 早退与隐式结尾在内的 `main` 所有退出边前优先完成全部任务汇合；同时对并发程序全局关闭函数级局部变量栈式 `LFArena` 以防任务捕获堆对象悬垂）与 `SelectStmt` 轮转公平多路复用。
- **SSA 并发任务提升、CFG Select 与零警告汇编链接（`lanflow/ir.py`、`lanflow/ssa_backend.py`、`lanflow/compiler.py`）**：
  - `Lowerer` 通过 `_lift_task` 将 `SpawnStmt`/`AsyncExpr` 提升为独立优化的 `IRFunction(is_task=True)`，`SelectStmt` 降低为 `conc.select_pick` + 条件分支 + `conc.select_take` 真 SSA `phi` 控制流，`optimize_ssa` 将 `conc.*` 纳入纯度与 DCE 保护白名单；`_compile_c11_binary` 在非 Windows 下按需追加 `-lpthread`。
- **并发与性能门禁验证（`tests/test_lanflow.py`、`benchmarks/run_benchmarks.py`）**：
  - `Phase7ANativeConcurrencyTests` 覆盖纯程序零头文件检查、三端等价性（`Channel`/`spawn`/`Mutex`/`Atomic`/`Future`/`CancelToken`/`select`/`SelectStmt`/循环内阻塞 `select break`）、50,000 条多生产者无锁通道零丢消息压测、<500ms 取消响应及确定性 `seed` 重放；`benchmarks/run_benchmarks.py` 新增 `W3_c11_channel_50k_O3`（29.279 ms）与 `W3_ssa_c11_channel_50k_O3`（28.423 ms）。

详细验证见 `reports/lanflow/lanflow_phase7a_update.md`。

## Phase 7B：现代工程化工具链（包管理 / 增量缓存 / 格式化 / LSP / Release & WASM）

Phase 7B 在语言与原生并发运行时之上补齐现代工程开发体验：

- **包管理与依赖图解析（`lanflow/pkg.py`、`lanflow/compiler.py`）**：
  - 实现 `PackageManifest`（`lanflow.toml`、`[package]` / `[dependencies]`）、`PackageGraph`（本地与版本约束解析、循环依赖检测、拓扑构建顺序 `build_order()`）及 SHA-256 树指纹 `lanflow.lock` 生成与校验（`write_lockfile`/`verify_lockfile`）和 `init_package` 脚手架。
  - `compiler.py` `load_file` 自动向上发现 `lanflow.toml` 并解析跨包 `import`，完整打通多包解释执行、静态检查与原生构建。
- **内容寻址增量编译缓存与发布构建（`lanflow/cache.py`、`lanflow/compiler.py`）**：
  - 新增 `IncrementalCache`：递归遍历全部局部/跨包 `import` 源码、构建模式（`ast`/`ssa`/`-rel`）、优化级别与外链 C 文件计算确定性 SHA-256 缓存键，命中时秒级复用已编译二进制或生成产物；支持 `--release`（`-O3 -DNDEBUG -s`）。
- **规范代码格式化器与完整 LSP（`lanflow/formatter.py`、`lanflow/lsp.py`、`lanflow/cli.py`）**：
  - `format_source`/`format_file` 基于合法语法解析与 `//` 行注释重附着提供严格幂等的 4 空格格式化，CLI 新增 `lanflow fmt [--check]`。
  - `LspServer` 支持 JSON-RPC 2.0 内存调用与标准流 `Content-Length` 帧循环（`lanflow lsp`），覆盖 `initialize`、`didOpen`/`didChange`/`publishDiagnostics`（含语法、类型与 `Borrowck` 借用违例诊断）、`documentSymbol`、`hover`（含泛型签名）、`definition`、`completion` 与 `formatting`。
- **扩展 CLI 与 WASM / 聚合体 LLVM IR（`lanflow/llvm_backend.py`、`lanflow/cli.py`）**：
  - `llvm_backend.py` 扩展支持 `wasm32-unknown-unknown` 目标布局（`target datalayout`、`wasm-export-name="main"`）以及 `const.char`、`cast`、无符号比较、`array.make`/`index.get`/`index.set`/`len`、值语义 `%rec.*` 结构体 `record.make`/`field.get`；CLI 新增 `pkg init|lock|check`、`cache stats|clear`、`fmt`、`lsp`、`--release`、`--cache` 与 `emit-llvm --wasm`。

详细验证见 `reports/lanflow/lanflow_phase7b_update.md`。

## Phase 8A：运行时生命周期、循环 Arena 回收、`PyValue` RAII 与可唤醒取消

Phase 8A 针对高并发长生命周期服务、长循环与 CPython 互操作的内存与唤醒短板完成四项运行时加固，同时继续保持纯 LanFlow 非并发/非 Python 程序零额外头文件与零运行时开销：

- **自回收 detached OS 线程运行库（`lanflow/backend.py`）**：
  - 移除单调递增的全局 `LFThreadNode` 链表，改由原子/受保护活跃任务计数器 `lf_rt_active` + `lf_rt_mu` + `lf_rt_cv` 管理生命周期；工作线程结束时主动递减计数并在清零时唤醒主线程，Win32 下立即 `CloseHandle`，POSIX 下通过 `pthread_attr_setdetachstate(..., PTHREAD_CREATE_DETACHED)` 自回收句柄；`lf_runtime_join_all()` 在任务全部退出且脱离线程释放后返回，彻底消除长循环连续 `spawn` 造成的内核句柄与元数据节点累积泄漏。
- **循环级 `LFArenaMark` / `lf_arena_rewind` 内存回退（`lanflow/backend.py`）**：
  - 为 `LFArena` 新增 `LFArenaMark { LFBlock *blk; size_t used; }`、`lf_arena_mark()` 与 `lf_arena_rewind()`（包含初始空 block 场景的原位复用），在 `WhileStmt` / `DoWhileStmt` / `ForStmt` 迭代前记录水位并在每次迭代末尾（含 `continue` / `break` 分支前）安全回退局部临时堆对象，同时由 `_loop_can_rewind_arena` 自动跳过写入外层 `heap_var_names` 的循环以防止悬垂指针；同步引入 `any_arena_used` 修复多函数+单态化顺序重设导致 `LFArena` 定义遗漏的问题。
- **确定性 CPython `PyValue` RAII 引用计数回收（`lanflow/backend.py`、`lanflow/ssa_backend.py`）**：
  - AST C11 通过 `stmt_py_tmps`（单条语句内中间临时量）与词法作用域 `block_py_locals_stack` 在块结束、`return`、`break`、`continue` 路径精确 `Py_XDECREF`；SSA→C11 通过统一的拥有权寄存器不变量（`_emit_assign`、`param`、`phi` 边拷贝暂存、`ret`、`try.unwrap`、`falls_through`）完成确定性释放，经 10,000 次热循环 `sys.getrefcount` 净零增量校验无泄漏且无双重释放。
- **可被取消信号直接唤醒的 `recv_cancel(ch, tok) -> Option<T>` 与退避调度（`lanflow/typesys.py`、`lanflow/interpreter.py`、`lanflow/backend.py`、`lanflow/ssa_backend.py`）**：
  - 新增 `recv_cancel(ch, tok)`，解释器、AST C11 与 SSA→C11 三端等价。C11 侧采用严格单向加锁顺序（`tok->mu -> ch->mu`）并将栈分配 `LFCancelWaiter` 挂入 `LFCancelTokenImpl` 等待队列，在 `lf_cancel` 持 `tok->mu` 时同时唤醒阻塞在对应 channel 上的工作线程（无轮询等待延迟），并同步为 `SelectStmt` 加入 `lf_thread_yield_backoff` 降低空闲自旋占用。

## Phase 8B：一等闭包、Split-Struct 不相交字段借用与扩展 LLVM IR 降级

Phase 8B 补齐语言表达力、借用器精细度与 LLVM/WASM 后端覆盖面：

- **一等闭包 `LambdaExpr` / `Fn<...>` 胖指针（`lanflow/typesys.py`、`lanflow/backend.py`、`lanflow/ir.py`、`lanflow/ssa_backend.py`）**：
  - 类型系统计算 `captured_vars` 并推断 `Fn<...>` 类型；AST C11 与 SSA→C11 统一降级为 `{ void *env; R (*call)(void *, ...); }` 胖指针：无捕获闭包保持 `env = NULL` 零堆分配，局部捕获优先使用函数级 Arena，存在闭包逃逸（如返回闭包或跨任务捕获）时按需使用堆分配并将 `"Fn"` 排除在简单释放类型外；`ir.py` 新增 `_lift_closure`、`closure.make`、`closure.call`（并纳入 DCE 保护名单）及与并发任务区分的 `task_kind == "closure"` 语义。
- **Split-Struct 不相交字段借用检查与 SSA 原位多层借用（`lanflow/borrowck.py`、`lanflow/ir.py`、`lanflow/typesys.py`、`lanflow/interpreter.py`）**：
  - `lanflow/borrowck.py` 将借用记录升级为 `(owner, path)` 路径并用 `_paths_overlap` 判断重叠：同时允许 `&mut p.x` 与 `&mut p.y`（以及嵌套 `&mut box.left.x` 与 `&mut box.right.y`）并存，同时继续严格拦截同字段写写/读写别名、整体与字段冲突（`&p` vs `&mut p.x`）及数组下标别名。
  - `lanflow/ir.py` 新增递归原位借用降级 `_emit_borrow_place`，使 `&mut box.left.x` 直接沿指针链路生成 `borrow.field` 指向真实子字段而非复制中间值，且支持 `(*p).x = ...` 对借用记录字段的原位写入（同步补全 `typesys.py` / `borrowck.py` / `interpreter.py` / `ir.py`）。
- **扩展 LLVM IR 降级与可寻址值类型槽位（`lanflow/llvm_backend.py`）**：
  - 完善多态枚举 `%enum.*` 布局、`enum.make`/`enum.is_tag`/`enum.field`、单元枚举 `i32` 判定、`tuple.make` 与元组下标提取、`borrow.*`/`deref.*`/`field.set` 等 opaque `ptr` 操作及泛型字段类型解析（`_raw_tn` / `_split_top_args`）。
  - 协同 GPT 独立审计并修复值类型记录的两类关键缺陷：在函数入口块统一为 `addressable` 值寄存器分配 `alloca` 槽位并在定义点（对 `phi` 通过 `deferred_phi_stores` 延迟至块首连续 `phi` 之后）写入，所有按值读取（`ret`/`call`/`move`/聚合构建等）统一走 `load_val` 从槽位读回最新值，而 `field.get`/`field.set`/`borrow.var`/`borrow.field` 直访槽位避免非法 `getelementptr ..., ptr %v`、临时副本语义与冗余 `load`。

详细验证与基准结果见 `reports/lanflow/lanflow_phase8_update.md`。

## Phase 9A：原生 `stage` / `pipeline` 流式执行与阻塞感知工作线程池

Phase 9A 打通原生流水线语法到 C11 与 SSA 的完整可执行通路，并解决全员阻塞引发的池耗尽死锁：

- **原生 `stage` / `pipeline` 拓扑代码生成（`lanflow/typesys.py`、`lanflow/interpreter.py`、`lanflow/monomorph.py`、`lanflow/backend.py`、`lanflow/ssa_backend.py`）**：
  - `monomorph.py` 修复求值顺序（先展开 `new_stages` 再组装 `concrete_fns + specialized_order` 并重写 `stage`），使流水线阶段内的泛型函数与泛型类型单态化不丢失；解释器修复 `_run_pipeline` 的 `ReturnSignal` 处理。
  - AST C11 与 SSA→C11 自动分配/销毁连接边的有界 `Channel<T>`，以阶段 `capacity` 作为缓冲区容量（支持反馈环边），使用 `LFWaitGroup` / `lf_wait_group_destroy` 管理全部并发阶段，并将任务参数结构体指针/形参命名为 `_lf_args` / `_lf_raw` 以避免用户阶段参数 `a` / `raw` 遮蔽。
- **阻塞感知并发运行库（`lanflow/backend.py`）**：
  - 引入 `_Thread_local int _lf_rt_worker` 与动态扩容上限 `LF_RT_MAX_WORKERS = 256u`，在阻塞原语（`lf_chan_send`/`lf_chan_recv`/`lf_future_await`/`lf_wait_group_wait`/`lf_mutex_lock` 等）中通过 `_lf_rt_enter_block()` / `_lf_rt_exit_block()` 上报活跃阻塞状态，并在 `lf_rt_busy + lf_rt_blocked >= lf_rt_workers` 时按需增量派生额外工作线程以消除深度链式阻塞死锁。

## Phase 9B：逃逸感知局部 `LFArena`、原生标准库扩展与短路 `&&`/`||` SSA 修复

- **逃逸分析感知的局部 `LFArena`（`lanflow/backend.py`、`lanflow/ssa_backend.py`）**：
  - 并发函数若自身未使参数/局部变量逃逸至跨线程任务或 `return` 堆引用，可保留函数级与循环级局部 `LFArena`，通过 `_node_escapes_concurrency` / `_fn_escapes_concurrency` 与 `_is_arena_safe_param_type` 区分并发安全边界。
- **原生标准库与运行时内置扩展（`lanflow/typesys.py`、`lanflow/interpreter.py`、`lanflow/backend.py`、`lanflow/ssa_backend.py`）**：
  - 补全三端等价的 `file_cap` / `read_file` / `write_file`（`{io}` 效应与 `COMPTIME_IMPURE_BUILTINS` 校验）、`text_contains` / `text_split` / `text_replace` / `text_join` / `int_to_text` 与 `program_args`（C11 端按需生成 `main(int _lf_main_argc, char **_lf_main_argv)` 与 `<errno.h>`，纯计算程序零额外头文件开销）。
- **`&&` / `||` SSA 短路控制流修复（`lanflow/ir.py`）**：
  - 将 `BinaryExpr` `"&&"` 与 `"||"` 统一通过 `_if_expression` 降级为短路 CFG，消除原本在 SSA 侧左右两侧同时急切求值导致 `len(args) == 2 && args[0] == "hello"` 越界崩溃的问题。

## Phase 10：基于 SSA CFG 的无栈协程（Stackless Coroutines）与真实 LLVM / WASM 执行验证

- **SSA CFG 无栈协程状态机（`lanflow/backend.py`、`lanflow/ssa_backend.py`）**：
  - `ssa_backend.py` 通过 `_can_lower_stackless` 为可无栈降级的 `spawn` / `async` 任务生成持久协程帧 `_LFCoro_<fn>`（`int _state; LFCoroWaiter _waiter; ...` 提升后的 SSA 寄存器 `_f->_s_*`）及 `switch (_f->_state)` 状态机调度。
  - `backend.py` 运行库新增 `LFCoroPollFn` / `LFCoroWaiter`、`lf_runtime_spawn_coro`、`_lf_rt_requeue_coro`、`_lf_rt_coro_suspended`，以及非阻塞挂起/唤醒原语 `lf_chan_park_recv_<tag>` / `lf_chan_park_send_<tag>` / `lf_future_park_<tag>`（含 `lf_chan_close_<tag>` / `lf_future_complete_<tag>` 协程等待链表的无锁重入队）。
  - 相比受 `LF_RT_MAX_WORKERS = 256` 限制的有栈 OS 线程池，500+ 个并发 `await` 与有界背压发送协程可在固定 4 个 OS 工作线程上挂起而不发生线程池饥饿死锁（已由 `Phase10StacklessCoroutinesTests` 验证）。
- **LLVM 闭包降级与真实 LLVM / WASM 二进制执行闭环（`lanflow/llvm_backend.py`、`lanflow/ir.py`、`tests/test_lanflow.py`）**：
  - `llvm_backend.py` 新增 `Fn<...>` (`{ ptr, ptr }`)、`closure.make`、`closure.call`、捕获结构体 `%env.<name>`（原生目标使用 `@malloc(i64)`，独立 `wasm32` 目标按需生成内部 `@_lf_wasm_alloc` 线性内存分配器），同步修复 `%enum.<name>` 具名结构体一致性和 `ir.py` 穷举 `MatchStmt`/`MatchExpr` 末分支的冗余 `phi` 前驱边问题。
  - 本地安装 `LLVM/Clang 23.1.7`（`llvm-mingw`）、`Zig 0.14.0` 与 `Wasmtime 48.0.11`，实现从 `.lf` → SSA → `.ll` → 原生 `.exe` 与 `.wasm` 的真实编译执行闭环验证。

详细验证与基准结果见 `reports/lanflow/lanflow_phase9_update.md`。

## Phase 11（Wave 1）：跨函数嵌套 `async fn` 协程链与 `#line` / DWARF 源码级调试映射

- **跨函数任意深度嵌套 `async fn` 无栈协程链（Wave 1A）**：
  - [ast.py](file:///D:/autoCompileFuzz/lanflow/lanflow/ast.py)、[parser.py](file:///D:/autoCompileFuzz/lanflow/lanflow/parser.py)、[formatter.py](file:///D:/autoCompileFuzz/lanflow/lanflow/formatter.py) 新增 `async fn` 声明与 `impl` 异步方法支持（与 `async { ... }` 表达式共存）。
  - [typesys.py](file:///D:/autoCompileFuzz/lanflow/lanflow/typesys.py)、[monomorph.py](file:///D:/autoCompileFuzz/lanflow/lanflow/monomorph.py)、[interpreter.py](file:///D:/autoCompileFuzz/lanflow/lanflow/interpreter.py)、[backend.py](file:///D:/autoCompileFuzz/lanflow/lanflow/backend.py) 对外导出 `Future<T>` 与 `{concurrency}` 效应并支持泛型 `async fn<T>` 单态化。
  - [ir.py](file:///D:/autoCompileFuzz/lanflow/lanflow/ir.py) 与 [ssa_backend.py](file:///D:/autoCompileFuzz/lanflow/lanflow/ssa_backend.py) 将每个 `async fn` 拆解为同步入口 thunk（`conc.async`）与独立内部协程任务（`_LFCoro_*` + `lf_future_park_*`），使 `top -> mid -> leaf -> await/recv` 形成可组合挂起恢复链，实测 **500 条 3 层嵌套链**在固定 4 个 OS 工作线程上非阻塞完成。
- **`#line` 指令与 DWARF `.debug_line` 源码级调试映射（Wave 1B）**：
  - [ir.py](file:///D:/autoCompileFuzz/lanflow/lanflow/ir.py) `IRInstruction` 新增可选 `span` 字段记录指令源码行号；[backend.py](file:///D:/autoCompileFuzz/lanflow/lanflow/backend.py)、[ssa_backend.py](file:///D:/autoCompileFuzz/lanflow/lanflow/ssa_backend.py)、[compiler.py](file:///D:/autoCompileFuzz/lanflow/lanflow/compiler.py)、[cli.py](file:///D:/autoCompileFuzz/lanflow/lanflow/cli.py) 支持 `--debug` / `-g` 与 `debug_info=True`，按语句/指令去重发射 `#line <line> "<file>"` 并传递 `-g` 给 GCC，实测 `objdump -Wl` 校验 `.debug_line` 段包含原 `.lf` 源码文件名与行号（默认非 debug 模式保持零改动）。

详细验证结果见 `reports/lanflow/lanflow_phase11_update.md`。

## Phase 12–14（Wave 2–4）：异步 Reactor、LLVM 全并发/Map 对齐与自举前端

- **Phase 12（Wave 2：非阻塞系统 I/O Reactor + 定时器 + TCP Socket）**：
  - [typesys.py](file:///D:/autoCompileFuzz/lanflow/lanflow/typesys.py)、[interpreter.py](file:///D:/autoCompileFuzz/lanflow/lanflow/interpreter.py)、[native_stdlib.py](file:///D:/autoCompileFuzz/lanflow/lanflow/native_stdlib.py)、[backend.py](file:///D:/autoCompileFuzz/lanflow/lanflow/backend.py)、[ssa_backend.py](file:///D:/autoCompileFuzz/lanflow/lanflow/ssa_backend.py)、[compiler.py](file:///D:/autoCompileFuzz/lanflow/lanflow/compiler.py) 接入 `now_ms`、`sleep_ms`、`env_get` 与 8 个 TCP 原语（`tcp_listen` / `tcp_listener_port` / `tcp_accept` / `tcp_connect` / `tcp_read` / `tcp_write` / `tcp_close` 走 4095 槽位安全句柄表，Windows 按需链接 `-lws2_32` 与 `WSAPoll`，POSIX 走 `poll`；纯计算程序零额外依赖）。SSA 无栈协程在 `sleep_ms` 及阻塞 `accept`/`read`/`write` 处挂起并通过独立 Reactor 线程 `_lf_rt_requeue_coro` 唤醒（详见 [PHASE12_REACTOR.md](file:///D:/autoCompileFuzz/lanflow/docs/PHASE12_REACTOR.md)）。
- **Phase 13（Wave 3：LLVM 后端对齐 `Map` 与 `conc.*` 运行时 ABI）**：
  - [llvm_backend.py](file:///D:/autoCompileFuzz/lanflow/lanflow/llvm_backend.py)、[llvm_rt.py](file:///D:/autoCompileFuzz/lanflow/lanflow/llvm_rt.py)、[compiler.py](file:///D:/autoCompileFuzz/lanflow/lanflow/compiler.py) 打通 `Map<K, V>`、`Option<T>`、并发任务 (`spawn`/`async`)、`Channel<T>`、`select`、`Atomic<T>`、`Mutex<T>` 到 `@lf_llvm_*` C11 运行时 ABI 与 `build_llvm_native_source`（Clang `-std=c11 -O2 -Wall -Werror` 零警告），同时保持独立纯计算与 `wasm32 -nostdlib` 路径零 `@lf_llvm_*` 引用。
- **Phase 14（Wave 4：自举第一里程碑 `bootstrap/lanflow_front.lf` 与 SSA LICM 修复）**：
  - 补全三端一致的 UTF-8 字节原语 `text_len`、`text_byte_at`、`text_slice`；使用纯 LanFlow 写出词法与结构语法前端 [bootstrap/lanflow_front.lf](file:///D:/autoCompileFuzz/lanflow/bootstrap/lanflow_front.lf)，经 AST C11 与 SSA `-O2` 编译后零警告运行并成功解析自身源码（`ok tokens=2931 fns=15 records=2 enums=0 pipelines=0`）与全部 15 个 `examples/*.lf`。
  - 在自举编译压测中捕获并修复了 [ir.py](file:///D:/autoCompileFuzz/lanflow/lanflow/ir.py) SSA 循环不变量外提（LICM）误将循环外分支块归入循环体的控制流前驱判定缺陷，以及 C11 后端死 `phi` 临时变量声明残留问题。

详细验证与基准结果见 `reports/lanflow/lanflow_phase12_to_14_update.md`。
