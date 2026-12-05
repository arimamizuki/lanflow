# LanFlow Phase 7A 更新报告（原生多核并发运行时与无锁 MPMC Channel）

## 1. 目标与核心成果

Phase 7A 完成 `ROADMAP_TO_BEST.md` 中“超越 Go/Erlang 的多核并发底座”，在保持现有解释器 `seed` 确定性调度调试优势的同时，将 `Channel<T>`、`spawn`、`async`/`await`（`Future<T>`）、`select` 表达式与 `SelectStmt`、`Mutex<T>`、`Atomic<T>`（含 `atomic_add`）以及 `CancelToken` 全量打通至 **AST → C11** 与 **SSA → C11** 双原生代码生成后端，实现 **Interpreter ≡ AST C11 ≡ SSA→C11** 三端严格等价与 `-std=c11 -O2 -Wall` 零警告通过。

## 2. 主要改动

1. **前端与解释器（`lanflow/typesys.py`、`lanflow/interpreter.py`、`lanflow/fastvm.py`、`lanflow/monomorph.py`、`lanflow/compiler.py`）**
   - 注册 `CancelToken` 与并发原语 `mutex_get`/`mutex_set`/`atomic_add`/`cancel_token`/`cancel`/`is_cancelled`（`concurrency` 效果集，禁止 `comptime` 求值）。
   - 修复 `AsyncExpr` 支持从 `return` 语句双向推导 `Future<T>` 返回类型；`SpawnStmt`/`AsyncExpr` 捕获列表 `captured_vars` 在 `monomorph.py` 单态化改写期间完整保留并替换类型变量。
   - `run_source(source, seed=...)` 与 `Interpreter(..., seed=...)` 为 `select(Array<Channel<T>>)` 提供可复现调度回放；`_FastVM` 安全回退并保持 `_compile_c11_binary` 在非 Windows 上按需链接 `-lpthread`。

2. **AST C11 无锁并发运行时（`lanflow/backend.py`）**
   - **纯程序零膨胀门禁**：`_program_uses_concurrency()` 静态检查整程序 AST，仅在真实使用并发特性时才包含 `_WIN32_WINNT 0x0600` `<windows.h>`/`<process.h>`（或 POSIX `<pthread.h>`/`<sched.h>`）与 `<stdatomic.h>`，纯标量/结构化程序 C 输出零变动。
   - **无锁 Vyukov 有界 MPMC `LFChannel_<T>`**：槽位采用 `_Alignas(64)` 缓存行对齐消除伪共享；空/满慢路径使用 `memory_order_seq_cst` 栅栏 + `wait_send`/`wait_recv` 计数并在持有通道 `mu` 下二次校验（且剥离 `_lf_chan_push_raw` / `_lf_chan_pop_raw` 避免 POSIX 非递归互斥锁自死锁），彻底消除唤醒丢失；对非 2 的幂容量（如 `channel(1)`、`channel(3)`）通过 `strict_cap` 与原子 `enq_pos - deq_pos` 门票窗口严格保留背压上限。
   - **跨线程生命周期安全与线程安全一次初始化**：`lf_runtime_init()` 使用 `InitOnceExecuteOnce`（Windows，`INIT_ONCE_STATIC_INIT`）与 `PTHREAD_MUTEX_INITIALIZER`（POSIX）；`lf_runtime_spawn()` 在持有 `lf_rt_mu` 锁内启动并登记线程句柄；`main` 在所有 `return`、`?`（`TryExpr` / `try.unwrap`）早退与隐式结尾前均优先调用 `lf_runtime_join_all()` 再清理资源，且并发程序自动禁用函数级局部 `LFArena`，确保派生/异步任务捕获的 `Array`/`Map`/`Text` 堆对象不存在悬垂或并发 UAF；`CancelToken` 提供原子写入与低延迟 `is_cancelled` 轮询检查。

3. **SSA 任务提升与控制流降低（`lanflow/ir.py`、`lanflow/ssa_backend.py`）**
   - `Lowerer._lift_task` 将 `SpawnStmt`/`AsyncExpr` 提升为 `IRFunction(is_task=True)` 进入同一 `optimize_ssa` 管线；`SelectStmt` 通过 `conc.select_pick` + 条件分支 + `conc.select_take` 构建真实基本块与外层作用域裁剪后的 `phi` 合流；`optimize_ssa` 保护 `conc.*` 指令不被 LICM/CSE/DCE 误删。
   - `_SSAC11Emitter` 与 `_CEmitter` 共享同一套无锁运行时与头文件装配路径，避免重复实现。

## 3. 验证与实测数据

- **编译器语法与类型全库检查**：`D:\anaconda\python.exe -m compileall -q lanflow tests benchmarks` — 退出码 0。
- **完整单元测试套件**：
  - `D:\anaconda\python.exe -m pytest tests/test_lanflow.py -q` — **140 passed in 31.36s**（更新既有 `Phase3` 通道断言，新增 8 项 `Phase7ANativeConcurrencyTests` 覆盖零头文件、三方等价、`SelectStmt`、50k 多生产者无锁通道零丢失、非 2 幂 `channel(1)`/`channel(3)` 多生产者争用、任务捕获 `Array`/`Map`/`Text` 与 `?` 早退生命周期、<500ms 取消响应及确定性 `seed` 重放，全部使用 `gcc -std=c11 -O2 -Wall` 验证空 `stderr`）。
  - `D:\anaconda\python.exe -m unittest discover -s tests -q` — **140 tests OK**。
- **跨后端实测基准（MinGW GCC 8.1.0 `-O3`，`benchmarks/run_benchmarks.py`）**：
  - `W3_c11_channel_50k_O3`（2 生产者各 25,000 条消息 -> 单消费者 `channel(256)` 汇总 `50000`）：**29.279 ms**（min **23.435 ms**，exit 0）。
  - `W3_ssa_c11_channel_50k_O3`（同一压测走 SSA→C11 `optimize=2`）：**28.423 ms**（min **20.248 ms**，exit 0）。
  - `W5_ssa_opt2_autosoa_64_O3`（45.691 ms vs AoS 85.568 ms）与 `W6_ssa_opt2_stack_arr_O3`（17.68 ms vs Arena 95.25 ms）无回退。
