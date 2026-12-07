# LanFlow 澜语

LanFlow 是一门正在开发的静态类型语言，仓库包含解析器、类型检查器、解释器、原生编译器、LLVM/WASM 输出、工程工具及示例。Phase 14 基线有 **179 项测试通过**；本次收口后的测试结果见 `ACF_CHANGELOG.md`。这不是完全自举的编译器。

## 已实现

| 路径 | 当前能力 |
| --- | --- |
| Interpreter | 源码解释执行、类型与效果检查、确定性种子回放 |
| FastVM | 字节码快速执行路径 |
| AST → C11 | 原生 C11 生成、`stage`/`pipeline`、并发运行时、Reactor TCP 与定时器 |
| SSA → C11 | SSA 优化、无栈协程、原生 C11；`stage`/`pipeline` 拓扑生成目前回退复用 AST C11 发射器 |
| LLVM · WASM | LLVM IR、原生 LLVM Map/并发 ABI、WASM 目标与实机执行验证 |

语言支持 record、enum、泛型、闭包、`Option`/`Result`、所有权与借用检查、`channel`/`select`、`async fn`（包括嵌套调用）及 `stage`/`pipeline`。原生构建支持 `--release`、`--debug`（C11 `#line` 与 DWARF）、增量缓存、外部 C 文件与 `-l` 链接库。工程工具包括 `lanflow fmt`、包依赖图与 LSP。

Phase 12–14 增加了 Reactor TCP/定时器、LLVM Map/并发 ABI，以及用 LanFlow 编写的词法与结构前端 [`bootstrap/lanflow_front.lf`](bootstrap/lanflow_front.lf)。该前端可扫描示例和自身源码，尚不执行完整表达式解析、AST 构建或类型检查。

已验证的工具链包括 GCC `-std=c11 -Wall`（所测生成程序零警告）、Clang 23.1.7、Zig 0.14.0 与 Wasmtime 48.0.11。LLVM/WASM 验证覆盖相应测试用例，不能据此推断全部语言特性已在这些目标上可用。

## 快速使用

在本目录运行：

```powershell
D:\anaconda\python.exe -m pytest tests/test_lanflow.py -q
D:\anaconda\python.exe -m lanflow.cli examples\hello.lf run
D:\anaconda\python.exe -m lanflow.cli examples\hello.lf build --release -o hello.exe
D:\anaconda\python.exe -m lanflow.cli examples\hello.lf emit-c --via-ssa
D:\anaconda\python.exe -m lanflow.cli fmt --check examples\hello.lf
```

`fmt` 保留独立成行及行尾的 `//` 注释；遇到无法无损保留的块注释会报错，并保持原文件不变。性能测量方法见 [`benchmarks/BENCHMARK_PLAN.md`](benchmarks/BENCHMARK_PLAN.md)，历史测量数据保留在 `benchmarks/`，具体结果只适用于记录的负载和环境。

## 当前边界

长期驻留的堆对象尚未全面释放；`Text` 与 `Bytes` 尚未完整分离；完全自举的编译器仍需 Phase 15+ 工作。`--via-ssa` 对含 `stage`/`pipeline` 的程序采用 AST C11 回退，相关 W7 基准名称已显式标注。路线与待办见 [`docs/ROADMAP_TO_BEST.md`](docs/ROADMAP_TO_BEST.md)。
