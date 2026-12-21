# LanFlow 澜语

[当前进度](docs/SELFHOST_PROGRESS.md) · [本地预览复验](docs/PHASE60_PREVIEW.md) · [搭档试装](docs/PREVIEW_INSTALL.md) · [开发期实验资产](docs/PHASE59_ASSETS.md)

[搭档交接](HANDOVER_PHASE43.md) · [完整开发规划 · Phase 44–61](docs/DEVELOPMENT_PLAN_PHASE44_60.md) · [首批任务与分工](docs/DEVELOPMENT_PLAN_PHASE44_60.md#首批任务)

**最终验收**　[Phase 61 · 开发完成后的 Rattle 对照实验](docs/PHASE61_RATTLE_EVALUATION.md)。全部开发完成后须用最终候选实测，提交原始数据与报告。

LanFlow 是一门静态类型语言，包含解释器、原生编译器、LLVM/WASM 输出、工程工具及示例。现在可从仓库内的 C 源码种子独立构建三代编译器，无需安装 Python。自举子集和完整宿主的差异见[自举构建说明](bootstrap/README.md)。

从本目录执行以下命令，即可构建自举编译器并检验各代生成的 C 源码是否一致。

```sh
cmake -P bootstrap/selfhost.cmake
# 直接由澜语生成第二、三代 LLVM IR 并验证固定点
cmake -DDIRECT_LLVM=ON -DOUT=build/direct -P bootstrap/selfhost.cmake
```


## 已实现

| 路径 | 当前能力 |
| --- | --- |
| Interpreter | 源码解释执行、类型与效果检查、确定性种子回放 |
| FastVM | 字节码快速执行路径 |
| AST → C11 | 原生 C11 生成、`stage`/`pipeline`、并发运行时、同步 TCP 与定时器 |
| SSA → C11 | SSA 优化、无栈协程、原生 C11；`stage` 阶段函数体经 SSA 生成 |
| LLVM · WASM | LLVM IR、原生 LLVM Map/并发 ABI、WASM 目标与实机执行验证 |

语言支持 record、enum、泛型、闭包、`Option`/`Result`、所有权与借用检查、`channel`/`select`、`async fn`（包括嵌套调用）及 `stage`/`pipeline`。原生构建支持 `--release`、`--debug`（C11 `#line` 与 DWARF）、增量缓存、外部 C 文件与 `-l` 链接库。工程工具包括 `lanflow fmt`、包依赖图与 LSP。

## 澜语自举编译器（Phase 18.1）

[lanflow_front.lf](bootstrap/lanflow_front.lf) 用澜语实现词法分析、声明和语句解析、模式匹配及 Pratt 表达式解析。编译后用 `front <file.lf>` 查看摘要，追加 `--ast` 输出 S 表达式。追加 `--check` 可由原生前端直接检查单文件的声明、作用域、类型、效应与模式穷尽性。

在项目目录运行以下命令会构建 AST → C11 和 SSA → C11 两版前端，比较示例、前端自身、测试源码片段和生成表达式。

```text
python bootstrap/check_front.py --mutations 24 --seed 17
```

`--mutations` 指每个示例文件的变异尝试次数，默认 0，生成后去重。`--seed` 固定随机序列。可重复传入 `--exe` 复用已有二进制，或通过 `--corpus` 增加源码目录。

在 Windows 项目目录构建并对照两条编译路径。语义检查本身不需要 Python，最后一条差分命令需要 Python 宿主作为参照。

```powershell
python -m lanflow.cli bootstrap/lanflow_front.lf build --release -o front_ast.exe
python -m lanflow.cli bootstrap/lanflow_front.lf build --release --via-ssa -o front_ssa.exe
.\front_ast.exe examples/hello.lf --check
python -m bootstrap.check_semantics front_ast.exe front_ssa.exe --corpus
```

检查通过输出 `ok` 并返回 0，语义失败输出 `err <首条诊断>` 并返回 1，语法失败沿用 `err line=<行号>`。语义诊断暂不含源码位置。默认差分验证 [固定用例](bootstrap/semantic_cases.json)，`--corpus` 还对照示例、前端自身和能解析的测试片段，单独统计跳过的语法失败。每次同时检查退出码和完整输出。

参照范围是 `TypeChecker(parse_source(source)).check_types()`。它不解析跨文件依赖，不执行编译期表达式，也不做后续的借用与生命周期检查。完整构建继续使用宿主检查流程。新增内置函数时需同步前端的 `intrinsic`、`effectOf` 和相关特化规则。

### 借用检查与自编译

`--borrow` 在类型正确的前提下追踪活跃引用、字段和索引路径、调用中的临时借用以及返回值逃逸。`--emit-c` 执行上述两层检查，成功时只向标准输出写 C11 源码，失败时返回 1 并输出诊断。两者都不执行宿主的编译期求值。用下列命令复用已有的两版前端。

```powershell
.\front_ast.exe examples/hello.lf --borrow
python -m bootstrap.check_borrows front_ast.exe front_ssa.exe --corpus
python -m bootstrap.check_codegen front_ast.exe front_ssa.exe --host-reference
```

也可以直接运行 `python -m bootstrap.check_codegen`。脚本用 Python 宿主从同一份 [编译器源码](bootstrap/lanflow_front.lf) 构建两版第一代程序，分别由它们输出 C，再由 GCC 编译出第二代和第三代。每一代重新编译相同源码，直接比对原始字节。脚本还会编译并运行独立样例，核对输出、退出码和错误路径。`--host-reference` 额外运行宿主的 AST 和 SSA 两条 C11 路径。

单独使用时，请把输出保存为 UTF-8。下例用 PowerShell 调用 Python 原样保存子进程的输出，避免旧版 PowerShell 把 C 文件重编码为 UTF-16。

```powershell
python -c "import pathlib,subprocess; pathlib.Path('hello.c').write_bytes(subprocess.check_output(['./front_ast.exe','examples/hello.lf','--emit-c']))"
gcc -std=c11 -O2 -Wall -Werror -Ibootstrap hello.c -o hello.exe
.\hello.exe
```

示例打印 42 并返回 42。生成的 C 依赖随项目提供的 [lf_boot.h](bootstrap/lf_boot.h)。编译器原生运行无需 Python。发射器将表达式降为单赋值临时量，可变绑定与分支汇合使用独立存储槽，控制流由结构化 C 表达。自编译覆盖单文件同步子集，包括 Int32、Bool、Text、Bytes、record、enum、数组、映射、Option、Result、模式匹配和文本文件读写。泛型函数、浮点、并发、外部接口和跨文件链接仍需宿主路径。运行时在进程退出时统一释放内存，较大的输入会增加峰值占用。

### 引用代码生成

`--emit-c` 支持局部变量、函数参数、记录字段、数组元素和已有映射键的共享借用与可变借用。下面的例子输出 10。

```text
fn inc(p: &mut Int32) -> Unit {
    *p = *p + 1
}

fn main() -> Int32 {
    var n = 9
    inc(&mut n)
    print(n)
    return 0
}
```

编译时先做类型和借用检查。自举运行时以稳定的存储单元保存被取址的绑定，字段引用按当前父记录写回，容器元素引用保留容器和下标或键。借用映射中不存在的键会触发运行时错误。映射扩容不会让已有引用指向旧桶。当前检查器按索引通配路径保守处理冲突，两个不同下标不保证可同时独占借用。生成的代码仍使用进程级内存池。

`python -m bootstrap.check_codegen --host-reference` 在每次验证时重新编译各代编译器，并执行 28 个程序。回归包括记录副本隔离、不同字段分别写入、通过函数修改数组元素、借用映射元素后通过别名扩容和引用返回。自举不要求运行 Python 宿主的借用检查器。

每个节点按宿主语法字段顺序编码，例如 `(BinaryExpr (NameExpr x) + (IntLiteral 1))`。列表和元组用圆括号，缺省值用 `~`。比较时忽略源码位置和推断出的参数类型，按值比较数字和转义字符。拒绝用例核对退出状态和错误行号格式。当前对非 ASCII 标识符按字节识别，超大语法树的文本拼接可能占用较多内存。

已验证的工具链包括 GCC `-std=c11 -Wall`（所测生成程序零警告）、Clang 23.1.7、Zig 0.14.0 与 Wasmtime 48.0.11。LLVM/WASM 验证覆盖相应测试用例，不能据此推断全部语言特性已在这些目标上可用。

## LLVM 运行时（Phase 16B）

原生 LLVM 的 Map 把槽位和连续的值区放在同一次分配中。扩容时按原顺序复制值并重建哈希索引。更新已有键不会触发扩容。文本键仍单独复制，值按字节浅拷贝。暂未增加对象生命周期结束时的通用回收机制。

阻塞式 `select` 在没有消息时订阅各通道。发送方仅通知该通道上的等待者，等待者在返回前解除全部订阅。选择分支和取出消息在同一把通道锁内完成，包括丢弃值的分支。带 `default` 的语句和返回 Option 的表达式只扫描一次。已关闭且已读空的通道没有可选消息。LLVM 的选择接口已改变，旧 LLVM IR 需要重新生成。

原生构建使用 `lanflow.compiler.build_llvm_native_source`，默认读取 Clang 宿主目标。Windows 使用条件变量，Linux 使用 pthread。可从项目目录运行以下自动化测试及独立 Map 基准。

```text
python -m unittest discover -s tests -p test_lanflow.py -k Phase16B -k Phase13LLVMMap -v
python -c "from benchmarks.run_benchmarks import measure_llvm_map; print(measure_llvm_map('gcc'))"
```

### WASI Preview 1 协作子集

需要 Zig 和 Wasmtime。以下示例将带有导出函数 main 的模块写入当前目录。

```python
from lanflow.compiler import build_llvm_wasi_source

build_llvm_wasi_source('''
fn main() -> Int32 effects {concurrency} {
    let q: Channel<Int32> = channel(1)
    spawn { send(q, 42) }
    return recv(q)
}
''', "example.wasm")
```

执行 `wasmtime --invoke main example.wasm` 应返回 42。该路径链接 WASI libc，与现有无运行时依赖的 freestanding WASM 路径分开。

WASI 使用单线程队列。在阻塞点或主函数结束时，调度器执行排队任务。支持能按这种顺序完成的 Map、通道、select、spawn、async/await、原子和互斥操作。没有抢占和并行工作线程。嵌套任务若必须等待已暂停的外层任务才能继续，或尝试进入外层任务持有的互斥区，运行时会报错终止。持续交替收发的生产者和消费者应使用原生后端。

## 记录数组与引用优化（Phase 16A）

SSA → C11 在优化级别 2 及以上分析局部 `Array<Record>` 字面量。只读且仅访问字段时，按实际读取的列生成数组。通过 `let row = data[i]` 和后续局部复制读取字段也可优化。保留原下标检查。元素写入、借用或整条记录传出时保留记录布局。

- 最多 256 个元素使用栈列。更大数组的热列放入同一块 Arena 内存，由 C 结构体布局确定各列对齐，函数退出时释放。
- 大数组未列化时直接初始化最终缓冲区，避免在调用栈建立等长的临时数组。已求值的 SSA 操作数按短周期重复时，用循环填充，仍按原顺序执行初始化表达式。
- 目前仅自动列化构造时已知长度的数组字面量。运行时传入的任意数组、逃逸对象以及 LLVM 后端仍使用原布局。

在项目目录中运行以下命令可单独复测 `W5_soa_large_100k_O3`。

```text
python -c "from benchmarks.run_benchmarks import measure_large_soa; print(measure_large_soa('gcc'))"
```

基准构造 100,000 条记录，每条有 16 个 Int32 字段，使用 16 个不同值循环填充。扫描 128 轮，每轮读取两列。两组都启用 SSA O2 和 GCC O3，仅切换列化，先预热再交替运行 9 次，逐次核对校验和 140800000。中位耗时包括进程启动、初始化和打印。结果仅适用于该工作负载。

LLVM 对借用检查通过且只直接解引用的标量和标量数组引用做保守标注。不可变引用可获 `readonly`。仅有一个非标量参数且没有可能引入别名的调用时，直接使用的可变引用可获 `noalias`。数组参数的属性作用于描述符指针，不扩展至所有元素缓冲区。

## 管线调度（Phase 15C）

SSA 无栈管线阶段遇到通道暂时满或空时，会先短暂重试，最多 64 次，再进入原有的挂起流程。这样可以减少相邻阶段频繁交替时的任务调度。重试会占用工作线程，耗时取决于通道容量、任务数和 CPU 负载。编译生成的 C 时可用 `-DLF_STAGE_RETRIES=0` 关闭重试。

### 纯计算阶段融合

SSA → C11 在任务生成前检查按边顺序声明的直线管线。固定范围的 Int32 映射阶段每轮读取一条消息、计算并发送一条消息。编译器优先把这些阶段合入同范围的归约循环，也可以合入同范围的纯生成器。两种路径都保留一条边、两个协程和原有的外部参数顺序。保留的边沿用其原接收端容量。单个阶段在多个管线中复用时，每条管线独立优化。

仅当编译器能证明收发次数、循环上下界和数据依赖匹配时才合并。允许整数常量、局部绑定、循环变量、加减乘和按位与或异或。存在分支拓扑、反馈边、循环内 I/O、额外收发或不匹配的循环时，相关阶段保持独立。归约结束后可发送或原子累加结果。关闭且已读空的 Int32 通道在解释器和 C11 的普通 `recv` 中都返回 0。

要求 SSA 优化级别至少为 2 且关闭调试信息。按生成 C 的宿主系统选择默认值，Windows 开启，其他系统关闭。Python 接口 `emit_c11_ssa_source` 和 `emit_c11_ssa_file` 可传 `fuse_stages=True` 或 `False`。通过该参数可以在同一优化级别做对照。跨平台生成时可按实际运行环境手动选择。

### W7 验证

在项目目录执行以下命令，需 Python 和 PATH 中的 GCC。

```text
python benchmarks/measure_pipeline.py --capacity 1 64 256 --messages 10000 --runs 15
python benchmarks/measure_pipeline.py --capacity 64 --messages 8000 --runs 3 --batch-sends
python benchmarks/measure_pipeline.py --capacity 64 --messages 8000 --runs 3 --batch-recvs
```

工具预热后交错运行 AST、关闭重试的 SSA 和默认 SSA。在可融合时，另测与宿主默认值相反的配置。报告中 `ssa_stages` 表示默认 SSA 阶段数，耗时中位数包含进程启动。独立计数版本各跑五次，每轮核对校验和、收发总量及挂起与重新入队次数。普通 W7 的每方向消息数为融合前 2N、融合后 N。批量接收变体每轮读取八条消息，保留三阶段。`trace_medians` 各列独立取中位数，列间加和可能有差异。

## TCP 与定时器（Phase 15B）

解释器与两个 C11 后端按需分配正整数 Socket 句柄，实际容量受操作系统和内存限制。句柄关闭后不会立即复用，编号达到 Int32 上限后回绕并跳过仍在用的编号。应用应保存返回的句柄，并在使用完毕后调用 `tcp_close`。

在 `--via-ssa` 的无栈协程中，`tcp_connect` 等待握手时会让出工作线程。地址解析仍为同步调用。Reactor 使用定时器小根堆，遇到更早的定时器或新 I/O 等待时会主动唤醒。详见 [Reactor 运行时说明](docs/PHASE12_REACTOR.md)。

## 二进制数据（Phase 15A）

用 `Bytes` 保存原始字节，用 `text_from_utf8` 检查能否转换为当前的 `Text`。

```lanflow
fn main() -> Int32 {
    let b: Bytes = bytes_from_text("é")
    let first: Bytes = bytes_slice(b, 0, 1)
    if bytes_at(first, 0) == 195 && !is_ok(text_from_utf8(first)) { return 0 }
    return 1
}
```

- `bytes_from_text(Text) -> Bytes` 取 UTF-8 字节。`bytes_len` 返回字节数，`bytes_at` 返回 0 到 255，越界返回 -1。
- `bytes_slice(b, start, end)` 按字节取左闭右开区间，边界限制在缓冲区内，反向区间返回空值。比较按无符号字节的字典序进行。
- `text_from_utf8(Bytes) -> Result<Text, Text>` 对非法或截断的 UTF-8 返回错误。当前原生文本以零结尾，所以含 NUL 的缓冲区也返回错误。旧 `text_slice` 仍允许按字节截断字符。
- `tcp_read_bytes(fd, limit) -> Result<Bytes, Text>` 和 `tcp_write_bytes(fd, b) -> Result<Int32, Text>` 需要 `io` 效果。一次调用可能只读写部分数据，写入返回实际字节数。读取上限必须大于零，成功读取空缓冲区表示 EOF。

解释器和两条 C11 路径支持以上接口。LLVM 和 WASM 支持从文本取字节、切片、长度、索引与比较，暂不支持 `text_from_utf8` 和二进制 TCP。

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

## 通过引用修改数组

```lanflow
fn swap(p: &mut Array<Int32>, i: Int32, j: Int32) -> Unit {
    let tmp: Int32 = p[i]
    (*p)[i] = p[j]
    p[j] = tmp
}

fn main() -> Int32 {
    var a: Array<Int32> = [1, 42]
    swap(&mut a, 0, 1)
    return a[0]
}
```

`p[i]` 与 `(*p)[i]` 都能读写可变数组引用。只读引用允许读取，写入会在类型检查阶段报错。LLVM 对需要检查的数组读写和元素借用执行下标检查，负数和达到数组长度的下标都会触发陷阱。已由 SSA 证明下标合法的操作沿用免检查路径。

## 缓冲区生命周期与复测

两条 C11 后端对直接发送到 `Channel<Text>` 和 `Channel<Bytes>` 的值保存独立副本。短字节值直接放入槽位。较长值由成功入队的生产者复制一次，出队时转移给接收方。关闭通道后仍能读取排队的数据。运行时会在主函数等待所有任务结束后释放普通通道及未读消息，管线内部通道仍随管线销毁。

通道还支持由标量、`Text` 和 `Bytes` 组成的记录、元组、枚举、`Option` 与 `Result` 相互嵌套。发送时只复制当前分支的有效字段，同一条消息的非内联缓冲区共用一次分配。含可变容器、引用或其他不支持字段的复合值沿用原有生命周期。

SSA 对可以确认安全的循环，在回到循环头之前回收本轮临时缓冲区。协程将回收位置保存在帧内，挂起期间保留数据。若循环传递堆值、间接写入或调用可能保留指针的函数，则保守地延长生命周期。

安装了 `psutil` 的 Python 环境可运行 `python benchmarks/measure_buffers.py`，单独测网络路径可加 `--case tcp`，测记录消息可加 `--case packet`。默认对两条 C11 后端分别运行 10 万和 100 万规模的切片、解码、跨任务收发和 TCP 读取。每次编译后启动独立进程，按退出码校验结果。TCP 场景使用本机回环，按每次最多 96 字节读取，允许短读。Windows 报告采样时操作系统记录的峰值工作集，其他平台报告采样 RSS。

下表是 2026-12-12 在本机 Windows、GCC `-O2` 下的单次观测，单位 MiB。改动前对应 `phase15a-bytes-v1`，改动后对应 `phase15a-buffers-v2`。每格按 10 万 → 100 万排列。

| 场景 | AST 改动前 | AST 改动后 | SSA 改动前 | SSA 改动后 |
| --- | ---: | ---: | ---: | ---: |
| 文本切片 | 4.76 → 4.63 | 4.63 → 4.50 | 14.77 → 105.51 | 4.63 → 4.63 |
| 任务内 UTF-8 解码 | 4.80 → 4.80 | 4.80 → 4.73 | 14.94 → 105.71 | 4.66 → 4.86 |
| 跨任务传递 Bytes | 15.73 → 112.11 | 4.86 → 4.91 | 15.73 → 112.11 | 4.78 → 4.93 |
| TCP 二进制读取 | 5.99 → 5.79 | 5.99 → 5.99 | 16.00 → 106.97 | 6.03 → 5.93 |

在相同环境下，`packet` 单独比较 `phase15a-buffers-v2` 与 `phase15a-messages-v3`。每条记录含一个文本字段及其字节视图，通道容量为 128。按 10 万 → 100 万条消息排列，AST 峰值工作集由 15.72 → 112.11 MiB 变为 4.77 → 4.93 MiB，SSA 由 15.72 → 112.11 MiB 变为 4.79 → 4.82 MiB。

这些数据仅反映所测程序的进程内存，不能证明所有工作负载无泄漏，也不代表吞吐量提升。

## 当前边界

C11 对不超过 16 字节的 `Bytes` 使用内联存储，较长切片共享底层数据。局部且不逃逸的接收、解码缓冲区可随函数或协程结束释放。无法归入局部作用域的通道消息会保留到主函数等待所有任务结束。含可变容器或引用的复合消息、其他逃逸堆对象及 LLVM 运行时仍缺少通用的逐次回收机制。完全自举的编译器仍需 Phase 15+ 工作。`--via-ssa` 复用 C11 的拓扑连接与收尾逻辑，支持挂起的 `stage` 进入无栈协程并使用 Reactor。无栈协程可以挂起并等待 `recv_cancel`，消息到达、取消或通道关闭时会恢复执行。无默认分支的 `select` 由发送事件唤醒。无栈协程会挂起，普通任务通过条件变量等待。管线程序遇到 SSA 尚不支持的语法时，会尝试 AST C11 兼容路径。路线与待办见 [`docs/ROADMAP_TO_BEST.md`](docs/ROADMAP_TO_BEST.md)。
