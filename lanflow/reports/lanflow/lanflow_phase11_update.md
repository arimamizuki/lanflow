# LanFlow Phase 11 更新报告（Wave 1：嵌套 `async fn` 协程链与源码级 `#line` / DWARF 调试映射）

## 1. 目标与分工

本阶段由用户指挥协同 **GPT（Codex CLI `gpt-6-sol` / `gpt-6.1-sol` / `gpt-6.2-sol`）** 推进工业级短板补齐 **Wave 1（Wave 1A + Wave 1B）**，完成两项基础能力增强与全量验收后按指令收口停止。

## 2. 主要改动

### Wave 1A：跨函数任意深度嵌套 `async fn` 通用无栈协程状态机
1. **语法、类型系统与单态化（`ast.py`、`parser.py`、`formatter.py`、`typesys.py`、`monomorph.py`）**
   - `FunctionDecl` 增加 `is_async: bool = False`，支持顶层与 `impl` 方法声明 `async fn`；调用侧推导为 `Future<T>` 并检查 `{concurrency}` 效应，函数体内按内部返回类型 `T` 检验。
2. **三端运行库与 SSA 协程帧链（`interpreter.py`、`backend.py`、`ir.py`、`ssa_backend.py`）**
   - AST C11 与解释器均异步派生任务并立即返回 `Future<T>`。
   - SSA 侧将每个 `async fn` 拆解为返回 `Future<T>` 的入口 thunk（`conc.async`）与内部无栈状态机任务 `_LFCoro_*`，多层调用 `top -> mid -> leaf -> await/recv` 通过 `lf_future_park_*` 与 `_lf_rt_requeue_coro` 非阻塞链式挂起/唤醒，不占用 OS 工作线程。

### Wave 1B：`#line` 源码级调试映射与 DWARF 验证
3. **IR Span 与 C11 `#line` 调试输出（`ir.py`、`backend.py`、`ssa_backend.py`、`compiler.py`、`cli.py`）**
   - `IRInstruction` 增加可选 `span` 字段并在 lowering 阶段附着源码位置。
   - `emit_c11`、`emit_c11_from_ssa`、`compiler.py` 构建入口与 `cli.py`（`emit-c`/`build` 的 `--debug` / `-g`）支持 `debug_info=True, source_name=...`：生成带去重 `#line <line> "<file>"` 的 C11 源码并通过 GCC `-g`（禁用 `-s`）生成映射回 `.lf` 原文件的 DWARF `.debug_line` 信息；默认 `debug_info=False` 保持零额外输出。

## 3. 实测验证结果（最终定稿后运行）

- `D:\anaconda\python.exe -m compileall -q lanflow tests benchmarks` — 退出码 `0`
- `D:\anaconda\python.exe -m pytest tests/test_lanflow.py -k Phase11 -v` — **3 passed in 2.63s**
  - `test_nested_and_generic_async_fn_three_way_equivalence`：3 层嵌套与泛型 `async fn<T>` 三端输出一致（`22`）
  - `test_ssa_500_deep_nested_async_fn_chains_on_4_workers`：**500 条 3 层嵌套 `async fn` 链**同时挂起并在 4 OS 工作线程下恢复返回 `4500`
  - `test_line_directives_and_dwarf_debug_line_ast_and_ssa`：AST 与 SSA 均生成 `#line` 并通过 `objdump -Wl` 实测 `.debug_line` 包含 `demo_sort.lf`
- `D:\anaconda\python.exe -m pytest tests/test_lanflow.py -q` — **171 passed in 54.68s**
- `D:\anaconda\python.exe -m unittest discover -s tests -q` — **Ran 171 tests in 53.111s — OK**

## 4. 后续保留边界
按要求完成 Wave 1 即收官停手，其余 3 项中长期工业级扩展（原生异步 Socket/Reactor、LLVM 后端 `map.*`/`conc.*` ABI 全对齐、编译器用 LanFlow 自举）留待后续阶段展开。
