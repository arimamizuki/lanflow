# Phase 59　工程、资源和开发工具

## 从一个小项目开始

按[本机驱动构建说明](NATIVE_DRIVER.md)准备 `build/native`，然后使用[双包日志摘要](../examples/log_summary/README.md)。依赖是相邻目录中的 events，主程序从参数读入 UTF-8 文件，统计 INFO、WARN、ERROR 和其他行。在工作副本中修改依赖、诊断、重新锁定和运行。旧锁不能随包跨目录复用，预览包不带本机绝对路径锁。

```sh
cmake -DBUILD=build/native -DWORK=build/workshop-new -P bootstrap/check_workshop.cmake
python -m lanflow.cli fmt examples/log_summary --check
python -m pytest -q tests/test_editor_offsets.py tests/test_bounded_run.py tests/test_replay_tools.py
```

[演练脚本](../bootstrap/check_workshop.cmake)只编辑工作目录内的副本。15 步包括参数错误、文件不存在、空输入、CRLF、过期锁、未定义名称的文件和行号、上次可执行文件保留、修复后不同的计数。Windows 首轮用 CMake 文本写出时多加一次回车，现已显式设置 CRLF 并核对输入字节。日志中的第一个编译错误是有意引入的。独立搭档仍需从自己的检出按说明操作一次。

## 开发工具和目标平台

`00ea312` 修复了 LSP 的 UTF-16 位置、跳转到声明关键字、过期版本、关闭文档后残留诊断和格式化范围，并保留 UTF-8 BOM 与换行风格。新增 7 项修复前全失败。格式化全量样例还发现导入访问不存在的字段。`0396307` 保留模块名和别名。17 个随附示例均通过重复格式化，日志工程经格式化后再次实际构建、运行。当前 LSP 使用完整文档同步，导航仅限当前文档中的顶层符号。工具链的 Python 部分保持单独安装。

| 配置 | 实测覆盖和限制 |
| --- | --- |
| Windows x86-64 | `27acefe` 干净构建 586 通过，含 WebAssembly。`35191c9` 的宿主与实验脚本 596 通过。使用独立 LLVM-MinGW、Zig 0.14.0、Wasmtime 48.0.11。 |
| Linux x86-64 | `27acefe` 干净构建 582 通过、4 跳过。`35191c9` 为 592 通过、4 跳过。Alpine musl 客体没有 Zig 或 Wasmtime。 |
| 自举直接 LLVM | 两端各 215 项专项，11 组大数组、84 个拒绝诊断、[143 行对照](matrix/phase59-27acefe.csv)和[运行时清单](matrix/runtime-27acefe.csv)。解释器与直接 LLVM O0、O3 全过。其他路径各有拒绝，整表的非零代码仍如实保留。 |
| 宿主 WebAssembly | 独立目标由 Python 宿主发射 IR，经 Zig 构建后由 Wasmtime 运行。闭包、Bytes、数组引用边界和 WASI Map 与协作任务已测。未验收真实并行线程、任意宿主文件权限、网络、动态库、原生 ABI 或自举 wasm 编译器。不把协作任务报告成多线程。 |

```sh
zig version
wasmtime --version
python -m pytest -q -ra tests/test_lanflow.py -k "wasi or wasm"
```

## 大输入故障和修复

项目原来的排序程序含连续 20 万个零，记录扫描包含 10 万个数组项。原序列解析反复复制增长的字符串，自举分配区会保留旧前缀。第一次 Windows 大输入试验中排序发射超时，前端进程私有提交量一度约 45.9 GB，机器内存受压，手工停止了随后的扫描。没有将失败当作成绩。随后引入[受限子进程工具](../benchmarks/bounded_run.py)，Windows 在启动目标前把工作进程放入有提交量上限的 Job，并在超时时终止子树。Linux 限制每个进程的地址空间，超时时终止进程组。两种限制不能横向比较，只用于可信的本地测试。

`8aae245` 在 768 MiB 约束下复现 4096 项数组发射失败。`27acefe` 分块合并长序列并一次构造词元状态，按兄弟节点遍历集合，避免每个元素从头查找。仅对可证明相同的整数字面量与无地址的固定绑定生成前缀复制循环。最后一项不同、函数调用和副作用保持逐项求值。Windows 开发版直接前端同输入测得约 44.85 MiB 的作业提交峰值，含受限工作进程。完整 20 万项排序仍需约 2.62 GiB。Linux 的 3 GiB 临时客体加了独立的 4 GiB 交换盘才运行大组，结束后已关闭交换。交换盘数据不能用于性能对比。

```sh
python -m bootstrap.check_sequences --build build/native --output build/sequences-new
```

## 历史实验与五语言正确性复验

[入口脚本](../benchmarks/run_rattle_eval.py) 始终新建结果目录，已有路径会拒绝。默认 direct 在独立变量中保存自举 IR、编译命令和二进制摘要。可以指定 `--python`、`--clang`、`--clangxx`、`--rustc` 和旧宿主组的 `--gcc`。先准备好工具的 PATH。Windows 使用 GNU 目标 Rust 和 LLVM-MinGW。以下命令应在包含 `35191c9` 改动的本地检出运行。

```sh
python benchmarks/run_rattle_eval.py --build build/native --check-only --output build/project-check
python benchmarks/run_rattle_eval.py --group defects --output build/diagnostics
python benchmarks/check_replay.py windows/project-check linux/project-check build/replay.csv
```

检查 3 个工作负载的所有生成源码摘要、预先固定的期望值、编译命令退出码、直接 LLVM 标记和实际输出。两端各 15 组全部一致，见[交叉核对明细](matrix/replay-35191c9.csv)。生命游戏 64 行 64 列、200 步为 983886，16 字段的 10 万条记录扫描 128 轮为 140800000，20 万项快速排序为 310277158。没有按机器速度缩短输入。记录组在 LanFlow 中重用 16 个周期值，其余实现采用循环构造，跨语言构造开销需另作区分。只复核整数输出与源码，未逐元素证明排序稳定性。两端的 12 个手工负例都被 LanFlow 宿主检查器拒绝，C 严格警告识别 2 个，Python 语法检查识别 1 个。检查能力和问题范围不同，不能外推为语言安全百分比。

Windows 的试验文件在 `build/phase59/windows-x86_64/27acefe/replay1` 与 `defects2`，Linux 在 `build/phase59/linux-x86_64/35191c9/direct59b` 与 `defects59b`。Windows 第一次诊断脚本只识别 GCC 格式，未识别 Clang 的警告标记。修正后重跑。该轮均为正确性检查。未重新计时的旧 latency、speed 模式仍使用宿主或 C11，不能和自举直接 LLVM 合并。原 [JSON](../benchmarks/rattle_eval_results.json)未改写。Rattle 的输入与待核问题见[资产登记](PHASE59_ASSETS.md)。
