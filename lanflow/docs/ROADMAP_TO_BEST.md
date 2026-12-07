# LanFlow 对标最强语言的演进路线

## 总体目标

在保持 **C 级原生执行速度与确定性内存控制** 的同时，通过正交的分层设计融合主流语言的核心优势：

| 对标语言 | 核心吸收优势 | LanFlow 融合机制（不相互冲突） |
|---|---|---|
| **C / C++** | 零开销值语义、硬件可控、`restrict`/SIMD、无缝 C ABI | 单态化 + 值语义 struct + `restrict`/去别名 + 原生 C11/LLVM 输出 |
| **Zig** | 显式/作用域 `Arena`、无隐藏控制流、`comptime`、C 互操作 | 函数级 `LFArena` 自动回收 + `extern "C"` FFI + 编译期求值块 |
| **Rust** | 无 GC 内存/并发安全、`move`+RAII、ADT `enum`、`Option`/`Result`+`?`、Trait | 渐进式所有权（日常靠值语义/Arena，并发靠 `move`）+ CFG 借用检查 |
| **Go** | CSP 并发（`channel`/`select`/`spawn`）、语法简洁、快编译单二进制 | 轻语法 + 无锁环形队列原生并发运行时 + 增量编译缓存 |
| **Erlang / Elixir** | 无共享隔离、背压、监督树容错 | `stage` / `pipeline` 拓扑（含 `feedback` 环）+ 有界容量背压 + 重启策略 |
| **TypeScript / Swift** | 双向局部类型推导、控制流收窄、顶层 IDE/LSP 体验 | 缓存/局部推导 + 源码诊断高亮 + `lanflow fmt` + `LspServer` |
| **Python** | 直观书写、开箱字面量、海量 PyPI 第三方库生态 | 保留 `_FastVM` 字节码解释器；Phase 6D 通过 CPython C-API (`py_import`) 零入侵兼容 PyPI 生态 |

---

## 当前状态（Phase 14）与架构策略

Phase 14 基线通过 179 项测试。已验证的执行/编译路径为 Interpreter、FastVM、AST → C11、SSA → C11、LLVM · WASM；实际使用 GCC `-std=c11 -Wall`、Clang 23.1.7、Zig 0.14.0 和 Wasmtime 48.0.11 验证过对应测试程序。`stage`/`pipeline` 的 `--via-ssa` 拓扑代码生成仍复用 AST C11 路径，不能把 W7 回退结果当作独立 SSA 拓扑后端的性能。

Phase 11–14 已加入跨函数嵌套 `async fn`、C11 `#line`/DWARF、Reactor TCP/定时器、LLVM Map/并发 ABI，以及 LanFlow 编写的词法与结构前端 `bootstrap/lanflow_front.lf`。该前端还不能取代完整的宿主解析与类型检查。Phase 15+ 的主要边界是长驻堆释放、完整 `Text`/`Bytes` 分离和完全自举。以下早期阶段保留为设计及实现历史，未列为当前阶段。

1. **早期 Phase 5–6：流派 2（强前中端 → C11 + GCC/Clang）**
   - 把工程投入全部集中在前中端深度（代数类型、双向推导、借用检查、SSA 优化）与 C ABI 生态；后端继续复用 GCC `-O2/-O3`，避免陷入数万行汇编机器码重写的泥潭。
2. **Phase 7–14：多执行路径与 LLVM/WASM 验证**
   - 开发期 `_FastVM`/轻量快编后端秒级试跑；发布期可选高优化 C11 或扩充 `llvm_backend.py`（解决如 M:N 协程切换、`musttail`、`noalias` 等底层原语需求）。

---

## 早期基线（Phase 1–5B；当时 95/95 测试通过）

- **Phase 1–4**：词法/递归下降+Pratt 解析（含完整位运算优先级）、`TypeChecker` 分支收窄与 `inferred_type` 缓存、多基本块 SSA CFG 与常量折叠/DCE、`monomorph.py` 泛型单态化 + `impl` 去虚化、`Option`/`Result`/`?`/`Tuple`/`Array`/`Text` 拼接 C11 值语义、`_FastVM`（含 `SPAWN_COMPILED`）+ `deque/Condition` 通道。
- **Phase 5A**：开放寻址 `LFMap`（FNV-1a/位混合哈希 + 0.7 负载 `rehash`）、非逃逸函数作用域 `LFArena` 自动释放、`for i in 0..len(arr)` 越界检查消除、`restrict` 提示及 record/泛型辅助类型拓扑排序。
- **Phase 5B**：`comptime` 纯度检查与 5s 超时编译期折叠、`extern "C"` FFI 与 `lanflow build`（`gcc -Wall` 链接 `.c`/`-l` 库）、`optimize_ssa` 非陷阱 LICM、`emit_llvm` LLVM `.ll` 文本后端与 CLI `emit-llvm`。

---

## Phase 6：前中端深水区（历史阶段目标）

### Phase 6A（代数类型 + 双向推导 + 泛型数据结构）
- **带载荷代数枚举 `enum` + `match` 穷尽解构**：如 `enum Shape { Circle(Float64), Rect(Float64, Float64), Empty }`，支持构建器调用、`match` 绑定参数解构、穷尽/冗余模式检查（`PatternChecker`），并直接编译为 C11 tagged union（`struct { tag; union { ... }; }`）。
- **局部双向类型推导**：`let x = 42`、`var s = 0`、无标注 `fn(x) -> x + 1` lambda 参数与返回推导（保留既有显式标注 100% 兼容）。
- **泛型 `record` / `enum` 与多重约束 `where T: A + B`**：扩展 `monomorph.py` 支持泛型结构体与带载荷泛型枚举单态化直出 C11。

### Phase 6B（Rust 级借用检查器）
- **核心接口**：`Borrowck.check(module) -> OwnershipFacts`。
- **能力目标**：只读借用 `&T` / 可变借用 `&mut T`（NLL 非词法作用域思路）、别名独占冲突检测、跨分支/循环生命周期悬垂引用拦截，报错精准定位到行列 token。

### Phase 6C（中端 SSA 全面升级并打通 C11）
- **能力目标**：`ir.py` 扩面支持 `record`/`enum`/`Array` 等核心聚合体操作；新增 CSE 公共子表达式消除、区间值域消界；打通 **`SSA -> C11`** 通道，让中端优化成果直接驱动 C11 原生提速。

### Phase 6D（Python 第三方库兼容桥 — 路线 A）
- **能力目标**：`py_import` / `PyValue` 嵌入式 CPython C-API 互操作；解释器模式直通本机 Python 库，C11 仅在使用 `py_import` 时自动链接本机 Python 动态库，未使用时保持零依赖独立 `.exe`；探索 Buffer Protocol 零拷贝共享。

### Phase 6E（创新优化候选与准入铁律 — 须先证有效且零 Bug）
- **候选创新**：
  1. **所有权驱动的 Auto-SoA（热冷字段拆分布局）**：非逃逸 `Array<Record>` 在热点循环仅访问部分字段时，由中端自动重组为 SoA 对齐数组，解锁缓存带宽与 SIMD。
  2. **契约驱动的零防御分支克隆（Fast-Path 多版本专精）**：结合路径收窄与值域分析，为已证明合法的热路径克隆无冷分支版本，方便 GCC/LLVM 满级向量化。
  3. **线性区域零拷贝过户 + 纯计算 Stage 静态融合**：`move` 语义驱动的 Sub-Arena 页指针传递，以及无阻塞相邻 `stage` 编译期循环融合（随 Phase 7 原生运行时协同验证）。
- **准入铁律（缺一不可，未通过绝不合入主分支）**：
  1. **语义零偏差（Bug-Free Gate）**：任何保守边界/逃逸不确定场景一律退回标准安全表示；开启编译期差分对比（解释器 oracle ≡ 优化前 C11 ≡ 优化后 C11）及 `-Wall -Wextra -Werror` 零警告。
  2. **真实加速可量化（Effectiveness Gate）**：必须在 `benchmarks/run_benchmarks.py` 对标测试中相对于未开启该优化的 `-O3` 基线测出明确、稳定可复现的吞吐/耗时提升（并排除纯进程启动抖动）；没有真实收益直接舍弃，不堆复杂度。

---

## Phase 7：原生并发运行时与工程工具链（历史阶段目标）

- **已实现**：C11 有界 MPMC Channel、`stage`/`pipeline` 原生执行、`select`、取消令牌、确定性种子回放、无栈协程与后续 Reactor；工程侧已具备 `PackageGraph`、`IncrementalCache`、`LspServer`、`Formatter`、`lanflow build --release` 和 WASM 输出。
- **未完成的原验收指标**：LSP P95 < 100 ms、1,000 文件项目的模块级增量重编等仍需独立量化，不能仅凭当前内容寻址二进制缓存宣称达标。
