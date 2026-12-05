# LanFlow Phase 8 更新报告（Phase 8A 运行时与生命周期加固 + Phase 8B 闭包 / Split-Struct 借用 / LLVM 降级扩展）

## 1. 目标与核心成果

Phase 8 围绕早期诊断出的语言运行库与前端/后端核心短板推进两阶段协同优化：
- **Phase 8A**：解决高并发场景长生命周期线程句柄/元数据泄漏、长循环 Arena 膨胀、CPython `PyValue` 引用计数确定性释放、以及 `Channel` 阻塞等待的实时取消唤醒问题。
- **Phase 8B**：补全一等闭包（`Fn<...>` 胖指针）、Split-Struct 不相交字段细粒度可变借用（含嵌套字段原位借用与 `(*p).x = ...` 写入）以及扩展 LLVM IR / WASM 降级（枚举、元组、借用与值类型记录可寻址槽位）；并在本阶段由独立 GPT（`sol`）审计与协作修复了 LLVM 值类型记录降级中的真实缺陷，最终通过全量三端等价与终审验证。

## 2. 主要改动

### Phase 8A：运行时生命周期、循环 Arena、`PyValue` RAII 与可唤醒取消
1. **自回收 detached OS 线程运行库（`lanflow/backend.py`）**
   - `_emit_concurrency_runtime()` 移除无界增长的 `LFThreadNode` 链表，改用 `lf_rt_active` + `lf_rt_mu` + `lf_rt_cv` 进行零泄漏生命周期跟踪；工作线程在 Win32 下主动 `CloseHandle`，POSIX 下以 `PTHREAD_CREATE_DETACHED` 启动，退出时通知等待者；`lf_runtime_join_all()` 确保全部衍生线程完成且释放资源后再销毁运行态同步对象。
2. **循环级 `LFArenaMark` / `lf_arena_rewind`（`lanflow/backend.py`）**
   - 为 `WhileStmt` / `DoWhileStmt` / `ForStmt` 注入循环水位保存与回退（涵盖正常迭代结束、`continue` 与 `break` 退出边，并支持从空 Arena 起步的既有块原位复用），通过 `_loop_can_rewind_arena` 自动跳过写入外层 `heap_var_names` 的循环；同时引入 `any_arena_used` 修复后置单态化函数覆盖 `arena_needed` 标记的问题。
3. **CPython `PyValue` RAII 引用计数管理（`lanflow/backend.py`、`lanflow/ssa_backend.py`）**
   - AST C11 通过 `stmt_py_tmps` 与 `block_py_locals_stack` 在块末及提前退出路径精确 `Py_XDECREF`；SSA→C11 通过统一的拥有权寄存器不变量（`_emit_assign`、`param`、`phi` 边拷贝暂存、`ret`、`try.unwrap`、`falls_through`）消除 CPython 对象泄漏与双重释放。
4. **可被取消信号直接唤醒的 `recv_cancel(ch, tok) -> Option<T>`（`lanflow/typesys.py`、`lanflow/interpreter.py`、`lanflow/backend.py`、`lanflow/ssa_backend.py`）**
   - 三端同步实现 `recv_cancel(ch, tok)`，C11 端严格遵守 `tok->mu -> ch->mu` 单向加锁顺序，将栈分配 `LFCancelWaiter` 注册进 `LFCancelTokenImpl`，由 `lf_cancel` 持 `tok->mu` 直接唤醒通道等待者（零死锁与零轮询阻塞唤醒），并补充 `SelectStmt` `lf_thread_yield_backoff`。

### Phase 8B：一等闭包、Split-Struct 借用与扩展 LLVM IR 降级
5. **一等闭包与 `Fn<...>` 胖指针（`lanflow/typesys.py`、`lanflow/backend.py`、`lanflow/ir.py`、`lanflow/ssa_backend.py`）**
   - 前端静态分析 `captured_vars` 并传播 `Fn<...>` 类型；AST C11 与 SSA→C11 均生成 `{ void *env; R (*call)(void *, ...); }` 胖指针，无捕获闭包固定 `env = NULL` 零堆开销，逃逸闭包自动使用堆分配并安全避开局部 Arena 重用与 `"Fn"` 简单析构误判；`ir.py` 完成 `_lift_closure`、`closure.make` / `closure.call`（含 DCE 保护）与 `task_kind == "closure"` 区分。
6. **Split-Struct 不相交字段借用与原位路径降级（`lanflow/borrowck.py`、`lanflow/ir.py`、`lanflow/typesys.py`、`lanflow/interpreter.py`）**
   - `borrowck.py` 基于 `(owner, path)` 与 `_paths_overlap` 允许不重叠结构体字段并发可变借用（如 `&mut p.x` + `&mut p.y`、嵌套 `&mut box.left.x` + `&mut box.right.y`），继续阻断同字段别名、整体与字段冲突及数组下标别名；`ir.py` `_emit_borrow_place` 沿指针链生成原位 `borrow.field`，并打通 `(*p).x = ...` 在类型系统、借用检查、解释器与 SSA/LLVM 的完整支持。
7. **扩展 LLVM IR 降级与 GPT 协同修复（`lanflow/llvm_backend.py`、`tests/test_lanflow.py`）**
   - 新增 `%enum.*` 布局、`enum.make`/`enum.is_tag`/`enum.field`、单元枚举 `i32`、元组字面量与索引、`borrow.*`/`deref.*`/`field.set` 与泛型字段类型解析。
   - 根据独立 GPT 审计发现并协同由 GPT 完成两轮修复：在函数入口块预置可寻址值类型记录 `alloca` 槽位，使用 `deferred_phi_stores` 保证连续 `phi` 处于基本块顶部，通过 `load_val` 确保 `ret` / `call` / `move` / 复合构造读取槽位最新值，并在 `field.get`/`field.set`/`borrow.var`/`borrow.field` 直取槽位地址以消除非法 `getelementptr ..., ptr %v` 与副本修改缺陷。

## 3. 验证与基准实测数据

- **语法与全量单元测试（最终代码状态下实测通过）**：
  - `D:\anaconda\python.exe -m compileall -q lanflow tests benchmarks` — 退出码 `0`
  - `D:\anaconda\python.exe -m pytest tests/test_lanflow.py -q` — **157 passed in 36.73s**（含 `Phase8ALifetimeAndWakeupTests` 4 项与 `Phase8BFeaturesTests` 6 项，覆盖三端等价性、10,000 次热循环 `sys.getrefcount` 零泄漏、10,000 次 Arena 循环内存上限、200 次突发 `spawn` 自回收、`recv_cancel` 即时唤醒、一等闭包、split-struct 借用、以及 LLVM `phi`/值类型记录槽位传参与返回回归测试）
  - `D:\anaconda\python.exe -m unittest discover -s tests -q` — **Ran 157 tests in 34.770s — OK**
- **基准测试（`D:\anaconda\python.exe benchmarks/run_benchmarks.py`）**：
  - `W1_interp_50k`：`95.327 ms` vs `W1_c11_100M_O3`：`24.046 ms` / `W1_ssa_c11_100M_O3`：`25.852 ms`
  - `W1_c11_bounds_elim_O3`：`14.882 ms` / `W1_ssa_c11_bounds_elim_O3`：`16.514 ms`
  - `W3_c11_channel_50k_O3`：`25.926 ms` / `W3_ssa_c11_channel_50k_O3`：`24.926 ms`（较 Phase 7A 的 29.279 ms / 28.423 ms 进一步降低）
  - `W5_aos_bigrecord_64_O3`：`66.417 ms` vs `W5_ssa_opt2_autosoa_64_O3`：`43.467 ms`
  - `W6_ast_arena_arr_O3`：`92.231 ms` vs `W6_ssa_opt2_stack_arr_O3`：`17.499 ms`
- **独立 GPT 协同验收**：
  - 最终只读终审（覆盖 `llvm_backend.py` 槽位与 `phi` 修复及新增回归测试：`5 passed, 152 deselected`）给出明确结果：**`最终结论：通过`**（所有临时 Codex 会话已自动销毁清理）。
- **已知范围限制**：
  - 本机未安装 `opt` / `llc` / `clang` / `wasm-ld`，因此 LLVM `.ll` 验证与 WASM 产物主要通过静态结构/指令流回归断言验证，暂未在本机直接编译运行 LLVM 原生二进制。
