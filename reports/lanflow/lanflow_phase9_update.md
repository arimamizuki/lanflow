# LanFlow Phase 9 & Phase 10 更新报告（pipeline 流式并发 / 逃逸感知 Arena & 标准库 / SSA 无栈协程 / LLVM·WASM 实机执行）

## 1. 目标与核心成果

在 Phase 8 收官之后，Phase 9A / 9B 与 Phase 10 连续攻克了 LanFlow 剩余的四个系统级短板：
- **Phase 9A**：打通语言原生声明式并发模型 `stage` / `pipeline`（含拓扑校验、反馈环与泛型舞台函数单态化）的三端可执行实现，并将工作线程池改造为阻塞感知弹性调度池（`_lf_rt_enter_block`/`_lf_rt_exit_block` + `_Thread_local int _lf_rt_worker` + `LF_RT_MAX_WORKERS = 256u`）。
- **Phase 9B**：为未逃逸的并发函数/阶段/任务重新启用函数级与循环级局部 `LFArena`；补全文件与文本处理 + 命令行参数标准库；并修复 SSA 中 `&&` / `||` 急切求值破坏短路求值的缺陷，同时修复 `Phase7A` 高竞争计数测试中的竞态断言。
- **Phase 10**：实现基于 SSA CFG 的 **无栈协程状态机（Stackless Coroutines，Rust / C++20 路线）**，让海量挂起于 `recv` / `send` / `await` 的协程帧脱离 OS 线程绑定并在固定少量 worker 线程上复用；同时扩展 `llvm_backend.py` 支持一等闭包与捕获环境，在本地真实安装 **Clang 23.1.7 / Zig 0.14.0 / Wasmtime 48.0.11** 跑通原生二进制与 `.wasm` 模块的真实编译执行验证。

## 2. 主要改动

### Phase 9A：`stage` / `pipeline` 与阻塞感知工作池
1. **原生 `stage` / `pipeline` 执行与单态化修复（`lanflow/monomorph.py`、`lanflow/interpreter.py`、`lanflow/backend.py`、`lanflow/ssa_backend.py`）**
   - 修复 `monomorph.py` 对 `program.stages` 的单态化求值顺序，确保 `stage` 内引用的泛型函数被完整纳入 `Program.functions`。
   - 为每条流水线边按 `capacity` 生成并清理 `Channel<T>`，使用 `LFWaitGroup`（`lf_wait_group_init`/`wait`/`destroy`）协同阶段生命周期，参数封装使用 `_lf_args` / `_lf_raw` 避免用户形参 `a` / `raw` 命名冲突。
2. **阻塞感知 Work-Stealing / 弹性池（`lanflow/backend.py`）**
   - 增加 `_Thread_local int _lf_rt_worker`，在阻塞点上报 `lf_rt_busy` 与 `lf_rt_blocked`，当 `lf_rt_busy + lf_rt_blocked >= lf_rt_workers` 时平滑扩容（上限 `LF_RT_MAX_WORKERS = 256u`），防止嵌套任务/通道依赖链锁死固定数量工作线程。

### Phase 9B：逃逸感知局部 Arena、原生标准库与 `&&`/`||` 短路修复
3. **逃逸感知局部 `LFArena`（`lanflow/backend.py`、`lanflow/ssa_backend.py`）**
   - 引入 `_node_escapes_concurrency` / `_fn_escapes_concurrency` 与 `_is_arena_safe_param_type`，使不跨越任务/返回值边界逃逸的函数与舞台安全使用局部 Arena，零泄漏且避免退化回逐次堆 `malloc`。
4. **标准库扩展与命令行入口（`lanflow/typesys.py`、`lanflow/interpreter.py`、`lanflow/backend.py`、`lanflow/ssa_backend.py`）**
   - 补全 `write_file`（`{io}` 效应 + `COMPTIME_IMPURE_BUILTINS`）、`text_contains`、`text_split`、`text_replace`、`text_join`、`int_to_text`、`program_args`（仅当程序使用 `program_args()` 时发射带 `_lf_main_argc/_lf_main_argv` 入口与 `<errno.h>`，纯计算程序保持零多余头文件）。
5. **SSA `&&` / `||` 短路 CFG 修复（`lanflow/ir.py`）**
   - 在 `Lowerer._expr` 将 `&&` / `||` 降级为 `_if_expression` 控制流分支，保证如 `len(args) == 2 && args[0] == "hello"` 的右值仅在左值满足时求值。

### Phase 10：SSA CFG 无栈协程与 LLVM / WASM 真实编译执行
6. **SSA CFG 无栈协程状态机（`lanflow/backend.py`、`lanflow/ssa_backend.py`）**
   - `ssa_backend.py` 对满足 `_can_lower_stackless` 的 `spawn` / `async` 任务生成 `_LFCoro_<fn>` 状态机帧（将所有跨挂起点的 SSA 寄存器提升为结构体字段 `_f->_s_*`）和 `switch (_f->_state)` 恢复入口，并将 `recv`、`send`、`conc.await` 降级为非阻塞 park/yield 原语。
   - `backend.py` 运行库提供 `LFCoroPollFn`、`LFCoroWaiter`、`lf_runtime_spawn_coro`、`_lf_rt_requeue_coro`、`_lf_rt_coro_suspended` 及通道/Future 协程等待队列（`lf_chan_park_recv_<tag>`、`lf_chan_park_send_<tag>`、`lf_future_park_<tag>`）。实测 500 个同时等待 `await fut`（超过 `LF_RT_MAX_WORKERS=256`）加上 200 个有界 `channel(1)` 背压协程在 SSA 无栈模式下正常完成（而等价有栈 256 OS 线程池必然在此类下游队列排序场景发生线程池饥饿死锁）。
7. **LLVM 闭包支持与实机编译执行（`lanflow/llvm_backend.py`、`lanflow/ir.py`、`tests/test_lanflow.py`）**
   - 为 `llvm_backend.py` 增加 `Fn<...>` (`{ ptr, ptr }`)、`closure.make` / `closure.call` 与捕获环境结构体 `%env.<name>`（原生目标使用 `@malloc`，独立 `wasm32` 目标内置轻量 `@_lf_wasm_alloc`）；并修复真实 LLVM 验证暴露的 `%enum.<name>` 具名结构体返回值匹配问题及 `ir.py` 穷举 `match` 末分支的冗余 `phi` 前驱边。
   - 新增 `W7`（原生流水线）与 `W8`（2,000 并发任务/协程）宏基准测试，并新增 `Phase10LLVMAndWASMExecTests` 使用真实安装到 `D:\tools\` 的 **Clang 23.1.7**（`llvm-mingw`）、**Zig 0.14.0** 与 **Wasmtime 48.0.11** 校验真实 `.exe` 与 `.wasm` 运行输出（`111`）。

## 3. 验证与基准实测数据（全部于最终代码定稿后实测）

- **全量语法与测试**：
  - `D:\anaconda\python.exe -m compileall -q lanflow tests benchmarks` — 退出码 `0`
  - `D:\anaconda\python.exe -m pytest tests/test_lanflow.py -q` — **168 passed in 54.77s**（覆盖 Phase 9A 4 项、Phase 9B 3 项、Phase 10 4 项及 Phase 7A 修复后并发压测）
  - `D:\anaconda\python.exe -m unittest discover -s tests -q` — **Ran 168 tests in 53.060s — OK**
- **LLVM / WASM 实机工具链验证（`Phase10LLVMAndWASMExecTests` 实测）**：
  - `D:\tools\llvm-mingw\bin\clang.exe`（Clang 23.1.7 `-O2`）将含 `Record` + 多态 `Enum` + `MatchExpr` + `Array` + 逃逸捕获闭包/非捕获闭包的 `.ll` 编译为原生 `.exe` 并运行返回 **`111`**（与解释器一致）。
  - `D:\tools\zig\zig.exe`（Zig 0.14.0 `-target wasm32-freestanding -O ReleaseSmall -fno-entry`）将 `wasm32-unknown-unknown` `.ll` 编译为 `.wasm`，经 `D:\tools\wasmtime\wasmtime.exe`（48.0.11 `--invoke main`）运行输出 **`111`**。
- **全量宏基准（`D:\anaconda\python.exe benchmarks/run_benchmarks.py`）**：
  - `W1_interp_50k`：`95.959 ms` vs `W1_c11_100M_O3`：`25.119 ms` / `W1_ssa_c11_100M_O3`：`22.787 ms`
  - `W1_c11_bounds_elim_O3`：`13.56 ms` / `W1_ssa_c11_bounds_elim_O3`：`14.648 ms`
  - `W3_c11_channel_50k_O3`：`28.031 ms` / `W3_ssa_c11_channel_50k_O3`：`26.292 ms`
  - `W5_aos_bigrecord_64_O3`：`67.0 ms` vs `W5_ssa_opt2_autosoa_64_O3`：`42.389 ms`
  - `W6_ast_arena_arr_O3`：`93.311 ms` vs `W6_ssa_opt2_stack_arr_O3`：`14.509 ms`
  - `W7_pipeline_c11_O3`：`22.382 ms` / `W7_pipeline_ssa_O3`：`31.853 ms`（min `19.273 ms`，10,000 条流水线消息，`stdout: 150025000`）
  - `W8_coro_pool_O3`：`23.658 ms` / `W8_ssa_stackless_coro_O3`：`27.964 ms`（2,000 挂起与唤醒任务，`stdout: 26000`）

## 4. 已知边界与后续方向
- 无栈协程目前覆盖可直接以单一帧状态机降级的扁平及循环型 `spawn`/`async` 任务（支持内部挂起在 `recv`、`send`、`await` 上）；跨多层深函数调用的嵌套协程帧（`async fn` 级联）及 `conc.*` / `map.*` 直接下沉至 LLVM IR 作为下一步独立扩展预留。
- 本轮 Codex CLI 外部评审因环境网络路由持续出现 `workspace routing discovery timed out`，全部实现与收敛已在本会话通过真实 `gcc -Wall`/`-O3`、`Clang 23.1.7`、`Zig 0.14.0`、`Wasmtime 48.0.11` 与全量 168 项测试独立验证。
