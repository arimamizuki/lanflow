# LanFlow 第四阶段优化记录（编译扩面 + 执行加速）

日期：2026-12-04

## 本阶段目标

解决“高阶特性无法走 C11 后端、被迫退回慢速 AST 解释器”以及“解释器热路径自身开销过高”的双重性能瓶颈。

## 已完成改动

- **泛型单态化（`lanflow/monomorph.py`）**：新增 `monomorphize_program(program)`，基于 `TypeChecker` 精化的 `inferred_type` 按具体调用点实参特化泛型函数与 `where T: Interface` 调用，使泛型代码直接编译为零开销 C11 函数。
- **C11 后端扩展 ABI（`lanflow/backend.py`、`lanflow/typesys.py`）**：
  - `TypeChecker` 缓存并向子表达式传递精确 `inferred_type`（覆盖 `none()`、`ok()`、`err()`、`some()`、`unwrap()`）；
  - C11 后端支持 `impl` 静态去虚化方法调用、`Option<T>` 与 `Result<T, E>` 值语义 tagged struct、`TryExpr (?)` 提前返回、`Tuple<T...>`、`Array<T>`（字面量/越界检查读写/`len`/`for item in arr`）、`Map<K, V>`（字面量/下标读写/`map_contains`/`map_get`）、`IfExpr`、`MatchExpr` 与 `Text` 拼接；
  - 依赖排序生成 C 类型定义，避免嵌套组合类型（如 `Option<Tuple<...>>`、`Map` + `Option`）前置声明失败。
- **解释器扁平槽位 VM 与通道优化（`lanflow/fastvm.py`、`lanflow/interpreter.py`）**：
  - 新增扁平局部变量槽指令编译与 `_exec_compiled` 字节码执行循环（已覆盖 `SpawnStmt` 并发任务体 `SPAWN_COMPILED`），消除热路径 `Environment` 字典分配、递归作用域查找、异常控制流及按运算符重建 lambda 字典的开销；
  - `Channel` 改用 `collections.deque` + `threading.Condition` 取代 `queue.Queue` 的 50ms 轮询。
- **按位与解析与单态化类型保留（`lanflow/parser.py`、`lanflow/monomorph.py`）**：修复 `TokenKind.AMP` / `BITOR` 优先级分层并保留单态化调用的 `inferred_type`。
- **基准测试脚本（`benchmarks/run_benchmarks.py`）**：落地 W1~W4 可复现基准对比脚本。

## 实测结果

- 回归测试：`pytest tests/test_lanflow.py -q`（86 passed）、`unittest discover -s tests -q`（84+2=86 tests OK）、`compileall`（退出码 0），包含 `gcc -std=c11 -O2` 端到端编译运行与解释器结果一致性验证。
- 性能对比（`benchmarks/run_benchmarks.py` 同机实测中位数）：
  - 50,000 次位运算累加循环解释执行：**557.34 ms -> 89.99 ms**（含前端 check；纯累加循环为 75.99 ms，约 **6.2×~7.3× 提速**）；
  - 2,000 条有界 `Channel(32)` + `spawn` 并发吞吐：**50.13 ms (39,898 msg/s) -> 13.307 ms (150,297 msg/s)**（提升约 **3.77×**）；
  - 100,000,000 次位运算循环（C11 `-O3`）：**24.734 ms**（含拉起子进程）；
  - 原本被迫走解释器的泛型、`Option`/`Result`/`?`、`Tuple`、`Array`、`Map`、`impl` 方法现已直接编译为 C11 `-O2/-O3` 原生代码。
