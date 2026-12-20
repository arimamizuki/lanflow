# LanFlow Phase 15+ 开发计划与系统优化技术方案

> **制定日期**：2026-12-12  
> **适用基线**：`v2-dev` 分支 `5ffe61d`（181/181 测试通过）  
> **前置交接文档**：[`../HANDOVER.md`](../HANDOVER.md)

本文面向 LanFlow（澜语）下一阶段迭代开发，将**短板补齐计划（Milestones）**与**可落地的编译优化 / 运行时性能提升方案（Optimization Designs）**拆解为可执行的工作包（W15.1–W15.5），每个工作包均给出具体改动文件、数据结构/算法设计、与既有后端的兼容约束及量化验收指标。

---

## 一、总体研发节奏与里程碑排期（Phase 15–17）

| 阶段 | 核心目标 | 涉及主要模块 | 关键验收门槛 |
| :--- | :--- | :--- | :--- |
| **Phase 15A**（内存与文本基础重构） | 确定性堆回收（Escape Drop / 轻量 RC）+ `Text`/`Bytes` 二元分离 + 短字符串内联（SSO） | `typesys.py`, `borrowck.py`, `interpreter.py`, `backend.py`, `ssa_backend.py`, `native_stdlib.py` | 长循环切片/TCP 回环服务端常驻内存稳定（RSS 不随请求数线性增长）；三端一致 + GCC `-Wall` 零警告 |
| **Phase 15B**（异步 I/O 全链路与管线并入 SSA） | `tcp_connect` Reactor 异步建连 + Reactor 计时小根堆/唤醒管道 + `stage`/`pipeline` 直落 SSA 无栈协程 | `native_stdlib.py`, `ir.py`, `ssa_backend.py`, `compiler.py`, `tests/test_lanflow.py` | 取消 `compiler.py` 的 AST 回退；`W7_pipeline_via_ssa_O3` 真实走 SSA 协程且端到端零退化；千级并发连发 `sleep/connect` 零 10ms 空转等待 |
| **Phase 16**（中端深度优化与 LLVM 运行时对齐） | 任意规模堆数组 `Auto-SoA`、SSA 间接数组改写补全、通道批量收发优化、`llvm_rt.py` 平铺 Map 与事件唤醒 `select` | `ir.py`, `ssa_backend.py`, `llvm_backend.py`, `llvm_rt.py`, `benchmarks/run_benchmarks.py` | 消融测试相对现有 `-O3` 基线再获显著提速；LLVM 原生分支支持 POSIX 与 WASM 并发单测 |
| **Phase 17**（完全自举推进与正式跨语言证明） | `bootstrap/lanflow_front.lf` 扩展至表达式 AST + 类型检查；按 `BENCHMARK_PLAN.md` 补齐 30 次跨语言对比评测 | `bootstrap/`, `benchmarks/run_benchmarks.py`, `docs/` | 自举前端产出完整结构化 AST 与托管前端 `parse_source` 100% 差分一致；产出跨语言 95% 置信区间评测集 |

---

## 二、五大核心技术优化方案详解

### 优化方案 1：基于所有权与逃逸边界的确定性堆释放 + `Text`/`Bytes` 分离

#### 1.1 当前瓶颈（源码定位）
- 目前在 `lanflow/backend.py` 与 `lanflow/ssa_backend.py` 中，局部非逃逸函数已能享受函数级与循环级 `LFArena` 自动回卷（`lf_arena_rewind`）。
- 但在启用并发、协程挂起、或调用 `text_slice`、`tcp_read`、`env_get`、`Map` 扩容及 `Channel` 传递动态值时，对象直接分配在进程堆上且**当前缺乏统一的析构释放路径**（详见 `README.md` 与 `docs/PHASE12_REACTOR.md` 边界说明）。
- `Text` 同时承担 UTF-8 文本与 `text_byte_at`/`text_slice` 字节缓冲角色，跨多字节字符切片在解释器会产生代理转义，且 `tcp_read` 收到非 UTF-8 字节直接失败。

#### 1.2 具体实现方案
1. **将 `Text` 与 `Bytes` 在类型系统解耦**：
   - 在 `lanflow/typesys.py` 新增原始字节缓冲区内建类型 `Bytes`，保留 `Text` 作为严格合法 UTF-8 字符串视图/拥有者。
   - 新增标准原语：`bytes_from_text(Text) -> Bytes`、`bytes_slice(Bytes, Int32, Int32) -> Bytes`、`bytes_len(Bytes) -> Int32`、`bytes_at(Bytes, Int32) -> Int32`、`tcp_read_bytes(Int32, Int32) -> Result<Bytes, Text>`、`tcp_write_bytes(Int32, Bytes) -> Result<Int32, Text>`、`text_from_utf8(Bytes) -> Result<Text, Text>`。
2. **小型 `Text`/`Bytes` 栈上内联（SSO, Small String Optimization）与引用计数头（RC Header）**：
   - 为原生 C11 / LLVM 的动态 `LFText` / `LFBytes` 设计固定 24 字节值结构（类似 64 位下常见 SSO 布局）：`{ uint64_t len_and_flag; union { char inline_buf[16]; struct { const char *ptr; _Atomic uint32_t *rc; } heap; }; }`（或先保持 `const char *` 指针兼容现有 `printf("%s")`，通过 16 字节对齐指针/前置 `LFRcHeader { atomic_uint32_t rc; uint32_t cap; }` 追踪堆块，字面量设 `rc = NULL` 永不释放）。
   - 在 `ir.py` / `borrowck.py` 已判定的**作用域退出与 `move` 语义节点**处，由 `backend.py` 与 `ssa_backend.py` 对离开作用域且未 `move` 的拥有权变量自动插入 `_lf_drop_<Type>(&var)`（`atomic_fetch_sub(&rc, 1) == 1` 时 `free`），对跨协程/通道传递执行 `move` 所有权过户（跳过原帧 `drop`、`rc` 零增减）。

#### 1.3 预期效果与验收指标
- 消除长时循环与高并发 TCP Echo/日志管线的常驻内存爬坡；短于 15 字节的日志标签、状态字、`int_to_text` 实现 **0 次堆 `malloc`/`free`**。
- 编写 100 万轮 `text_slice` + `tcp_read_bytes` 并发压测用例，验证进程 RSS 峰值稳定在常数级。

---

### 优化方案 2：Reactor 调度器零轮询改造与 `tcp_connect` 全异步化

#### 2.1 当前瓶颈（源码定位：`lanflow/native_stdlib.py`）
1. **`_lf_reactor_loop` 每轮堆分配与 `10 ms` 上限忙扫**（`native_stdlib.py:432–475`）：
   - 每次循环都执行 `calloc(count, ...)` 与 `malloc(count, ...)` 构建 `fds`/`nodes` 数组，并两次线性遍历单链表 `_lf_reactor_waits`。
   - 超时时间硬编码上限 `int timeout = 10;`，导致即使下一个定时器在 `500 ms` 后才到期，Reactor 线程每 `10 ms` 仍醒来一次；同时当协程新注册更早的定时器或 socket 时，缺少**立即打断当前 `WSAPoll`/`poll` 的内部唤醒通道**，最坏额外引入近 `10 ms` 尾延迟。
2. **`lf_tcp_connect` 同步阻塞握手**（`native_stdlib.py:258+`）：
   - 先阻塞执行 `getaddrinfo` 与 `connect`，成功后再切为非阻塞，会卡住原生线程池中的工作线程并触发弹性扩线程。

#### 2.2 具体实现方案
1. **Timer 小根堆 + 可复用 `fds` 缓冲 + 跨平台 Self-Pipe/Socketpair 唤醒**：
   - 将定时器队列从线性链表改为数组小根堆（按 `deadline_ms` 排序），`timeout` 精准计算为 `(min_deadline - now)`（无待决定时器时传 `-1` 深度休眠，CPU 空载占用降为 `0%`）。
   - 将 `fds` 与 `nodes` 改为 Reactor 私有持久化动态数组（仅容量不足时 `realloc` 倍增），消除每轮循环 `calloc`/`free`。
   - 增加一个全局自唤醒本地 socket 对（Windows 下 `127.0.0.1` loopback socketpair / POSIX 下 `pipe()`），一旦 `lf_reactor_register` 写入更早定时器或新 socket 监听，立即写入 1 字节唤醒 `WSAPoll`/`poll`，实现 **< 100 μs 响应新注册事件**。
2. **非阻塞 `tcp_connect` 状态机**：
   - 将 socket 在 `connect()` **前**设为非阻塞（`FIONBIO=1` / `O_NONBLOCK`），调用 `connect` 若返回 `WSAEWOULDBLOCK` / `EINPROGRESS`，由 `ssa_backend.py` 挂起当前协程并调用 `lf_net_park_write(fd, ...)` 交由 Reactor 监听可写就绪；唤醒后通过 `getsockopt(..., SOL_SOCKET, SO_ERROR, ...)` 校验握手是否成功并返回 `Result<Int32, Text>`。

#### 2.3 预期效果与验收指标
- 空闲定时与海量挂起等待下零轮询开销；高并发外连场景不再抢占/膨胀工作线程池；消除 `10 ms` Reactor 唤醒抖动。

---

### 优化方案 3：`stage`/`pipeline` 原生下沉 SSA 无栈协程 + 通道批量收发（Batching）

#### 3.1 当前瓶颈（源码定位：`lanflow/compiler.py:124` 与 `lanflow/ir.py`）
- 当前通过 `--via-ssa` 编译包含 `stage`/`pipeline` 的程序时，`compiler.py` 显式回退复用 `emit_c11()`（即基于传统弹性 OS 线程的实现，未能享受到 SSA 中端优化及无栈协程调度红利）。
- 高频管线（如 `W3`/`W7`）每传递 1 条消息都需要对通道执行一次锁/原子操作，在微基准里同步代价占比明显。

#### 3.2 具体实现方案
1. **SSA 协程版拓扑降低（移除回退）**：
   - 在 `ir.py` 中直接将 `PipelineDecl` 里的每个 `StageDecl` 实例降低为带 `_LFCoro_` 状态机的无栈协作任务，经 `lf_runtime_spawn_coro` 投入工作池，与其它 `async fn`/`tcp_*` 共享同一套唤醒队列与 Reactor，打通 `stage` 内部原生调用 `sleep_ms`/`tcp_read`/`await` 不阻塞工作线程的能力，随后移除 `compiler.py` 中 `if program.stages or program.pipelines:` 的回退分支。
2. **纯计算相邻 `stage` 融合（Pure Stage Fusion）与通道批量传输**：
   - 对只包含纯值转换、不涉及外设 I/O 与多路 `select` 的连续 `stage A -> B`，在 `ir.py` 增设可选优化 Pass：当通道拓扑无扇入扇出分支且无阻塞等待时，将多个阶段函数内联融合进同一循环，彻底消除中间有界通道。
   - 对无法融合的高吞吐 MPMC 场景，为局部循环内的连续 `send`/`recv` 引入微批量缓冲区（本地攒批 16/32 条后一次性更新环形队列游标 `tail`/`head` 与唤醒 waiter），将每消息同步开销均摊至 `1/16`。

#### 3.3 预期效果与验收指标
- 更新 `benchmarks/run_benchmarks.py` 的 `W7_pipeline_via_ssa_O3`，证明纯 SSA `stage`/`pipeline` 端到端吐量超越原 AST C11 回退路径（且不依赖大规模 OS 线程栈）。

---

### 优化方案 4：SSA 中端优化深度增强与内存布局扩面

#### 4.1 当前瓶颈（源码定位：`lanflow/ir.py:1348–1470` 与 `ssa_backend.py`）
1. `_analyze_memory_layouts` 中的 **Auto-SoA** 当前限制仅处理元素数可静态确定且满足 `n_elems <= 256` 的栈存模式，对于百万级大数据结构体数组未释放缓存局部性与 SIMD 向量化红利。
2. 已知边界中，纯 SSA/LLVM 路径下**嵌套同作用域循环变量遮蔽**与**通过 `&mut Array<T>` 间接引用执行下标原位赋值**（`(*arr_ref)[i] = val`）尚未完全打通（当前依赖 AST 路径覆盖）。
3. `llvm_backend.py` 目前虽已接通基础运算与 Map/并发 ABI，但在 LLVM 层自身缺少针对循环与内联的定向属性标注（如函数参数 `noalias`/`readonly`/`willreturn` 与数组 `tbaa`）。

#### 4.2 具体实现方案
1. **大尺寸非逃逸 `Array<Record>` 的堆/Arena 版 Auto-SoA**：
   - 放开 `ir.py:1443` 仅限栈数组（`<= 256`）的限制，增加 `"heap_soa"` 模式：当数组元素数 `> 256`（或编译期未知固定大小但严格局部不逃逸、单次只读取少数冷热字段）时，在单块连续 `LFArena`/堆缓冲区按各字段切片对齐分配（`col_f0[], col_f1[], ...`），并在生成 C11 循环上标注 `__restrict` 指针提示，解锁 GCC/Clang 自动 AVX2/SSE2 向量化。
2. **补齐 SSA 解引用下标写入与嵌套词法作用域重命名（Alpha-Renaming）**：
   - 在 `ir.py`（`Lowerer`）为同名嵌套变量维护递增版本后缀映射（例如 `self._scoped_ssa_name`），彻底消除纯 SSA 输出到 C11 时同名局部 C 变量阴影或覆盖问题。
   - 为 `IndexAssignStmt` 扩展目标左值为 `DerefExpr`（`(*p)[i] = v`）的 SSA 指令 `deref_index.set`，并在 `ssa_backend.py` 与 `llvm_backend.py` 同步发射对应指针偏移写入。
3. **LLVM IR 别名与函数属性增强**：
   - 根据 `Borrowck` 输出的 `&T`/`&mut T` 不相交证明，直接在 `llvm_backend.py` 为生成的函数签名参数发射 `noalias`（可变借用）与 `readonly`（只读借用）属性，使后端 Clang/LLVM `-O2/-O3` 激活更激进的负载均衡与死存储消除（DSE）。

#### 4.3 预期效果与验收指标
- 新增 `W5_soa_large_100k_O3` 基准验证大数组 SoA 加速比；纯 SSA 路径下全部复杂嵌套循环与 `&mut Array<T>` 切片原地排序/修改用例与解释器 100% 一致。

---

### 优化方案 5：LLVM 运行时去轮询与跨平台对齐 + 渐进式完全自举

#### 5.1 LLVM 运行时（`lanflow/llvm_rt.py`）性能优化与跨平台校验
1. **平铺化 `LFMap` 值存储**（`llvm_rt.py:43–96`）：
   - 当前每插入一个新键都要额外 `calloc` 一次 `e->value`；改为在 `LFMap` 内维护连续平铺 `unsigned char *values` 缓冲区与紧凑槽位数组（或开放寻址内联槽），插入/查询/扩容从每项多次堆请求降为单块连续内存操作，提升缓存命中率并简化后续析构释放。
2. **消除 `lf_llvm_select_pick` 1ms 轮询等待**（`llvm_rt.py:139–152`）：
   - 当前无消息可读时调用 `lf_pause()`（`Sleep(1)` / `nanosleep(1ms)`），高并发低延迟下会造成 1ms 级尾延迟；改为在全局条件变量或通道等待链表上挂接聚合 waiter（任一参与 `select` 的通道有读写事件即精确唤醒），彻底去掉睡眠轮询。
3. **跨平台 CI / Linux 验证扩展**：
   - 补齐 `llvm_rt.py` POSIX (`pthread`) 分支与 WASI/WASM 并发子集的自动化构建运行测试，验证 Windows 与 Linux 行为对等。

#### 5.2 自举前端向完整编译器流水线渐进迁移（`bootstrap/lanflow_front.lf`）
当前 `bootstrap/lanflow_front.lf`（234 行）已通过原生编译实现毫秒级流式词法扫描与顶层声明计数。为避免“一步到位重写全部 15,655 行代码”导致失控，建议拆分为四步可验证阶段，**每步均保留与 Python 宿主前端的差分校验（Differential Fuzzing）**：
1. **Phase 17.1（完整语法解析 + JSON/S-Expr AST 导出）**：依赖 Phase 15A 的 `Bytes`/堆释放闭环，在 `.lf` 内补齐 Pratt 表达式与模式匹配解析器，导出标准化 AST；要求全量 `examples/*.lf` 与 `tests/` 语法与 `lanflow.parser` 输出完全同构。
2. **Phase 17.2（符号表与双向类型/效应检查）**：用 LanFlow 实现 `TypeChecker` 与 `ExhaustivenessReport` 检查，验证全部正/负例诊断一致性。
3. **Phase 17.3（借用检查与精简 SSA→C11 发射器）**：在 LanFlow 内编写支持自身编译器所需子集（`record`/`enum`/`Array`/`Map`/`Option`/`Result`/`Text`/`Bytes`/文件 IO）的极简编译器后端。
4. **Phase 17.4（三阶段自举闭环验证）**：用 Python 宿主编译 `lanflow_c.lf` 得到 `Stage 1` 可执行文件，再用 `Stage 1` 编译自身源码生成 `Stage 2`，最终证明 **`Stage 1` 生成 C 代码 ≡ `Stage 2` 生成 C 代码**（逐字节一致），达成真正意义上的编译器自举。

---

## 三、变更准入检查表（每次合入主分支前必检）

延续 `ROADMAP_TO_BEST.md` 的工程准入门槛，任何一项优化或特性提交前必须全部满足：
1. **语义零偏差**：`D:\anaconda\python.exe -m pytest tests/test_lanflow.py -q` 全量绿灯（新增特性须附带三端对比用例 `Interpreter ≡ AST→C11 ≡ SSA→C11`）。
2. **零警告与隔离性**：`gcc -std=c11 -O2 -Wall -Werror` 编译生成的纯计算、纯并发、Reactor 网络三类典型样例均零警告，且纯计算生成物不沾染线程、Winsock、`Python.h` 或 `@lf_llvm_` 符号。
3. **量化收益可复现**：优化项必须在 `benchmarks/run_benchmarks.py`（开启 vs 关闭消融对照）测得稳定正向收益；若引入复杂性却无实测提速，直接回退。
4. **缓存与日志同步**：只要修改目标代码生成逻辑，必须递增 `lanflow/cache.py` 中的缓存版本键，并同步更新 `ACF_CHANGELOG.md`。
