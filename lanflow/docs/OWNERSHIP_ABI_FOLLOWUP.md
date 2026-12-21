# 预览后的所有权与 C 互操作复验

本轮以 `095d695` 的工作树为起点。借用判定的前三批逐例对照截至 `1241ede`，随后 `c1397ff` 修复了宿主生成问题和映射解引用。`09425d8` 增加了按参数追踪写入和返回值的规则。提交均在本机 `v2-dev`。

## 移动与借用

| 用例 | 修改前 | 修改后的规则 |
| --- | --- | --- |
| `move_*`、`move_cycle_*` | 首组 16 个非法程序放行 15 个。第二组 7 个循环负例均放行。 | 用完整字段路径记录移动，父字段写回只恢复其子树。分支保留隐式路径，循环保留零次入口，区分 break 和 continue，重查条件及下一轮读取。 |
| `flow_*` | 13 个负例均被放行，6 个合法程序中 4 个被拒绝。 | 追踪枚举载荷中的引用。合并 match、select、try 和 catch 的可达来源，异常可能在两次写入之间发生。 |
| `call_*` | 写入调用方的记录、数组或映射后，两个检查器都可能提前释放原值。向函数传入已有的可变引用又可能被误判为自身冲突。 | 对可能写入或转发可变容器的调用，保留借入实参的来源，直到调用方最后一次使用该存储。传入同一个独占引用两次仍会冲突。 |
| `exit_*`、`edge_*`、`unwind_*` | 在 `32ba6a8` 上，两套检查器对 21 个用例误拒绝 10 个、漏拒绝 7 个。 | `a981aab` 区分正常后继、返回、循环退出和继续迭代。异常处理器保留可能已移出的字段，后面的恢复不能消除先前异常分支的移动。 |
| `empty_*` | 进入分支时尚未装入引用的枚举、Option 和含 Option 的记录会在合流后丢掉新引用。18 个程序中 11 个非法写入被放行。 | `0f63f2a` 单独记录可保存引用的绑定。空值不制造实际借用，分支、异常和循环能保留后来写入的来源。 |
| `chain_*` | `0f63f2a` 对 23 个用例中的 11 个给出错误结果。通过转借写入的来源可能停在中间引用上，读出时又可能误用该引用的独占权限。 | `1241ede` 区分借用变量本身及转借变量指向的存储。优先保留父引用的存活期，对读操作收集可达来源，写回时要求唯一可变路径。 |

合法程序见[边界集](../bootstrap/semantic_edges.json)，逐条检查输出和进程退出值。非法程序见[拒绝集](../bootstrap/semantic_rejections.json)，检查诊断及无残余 IR。宿主和自举逻辑分别在 [borrowck.py](../lanflow/borrowck.py) 和 [borrow.lf](../bootstrap/frontend/borrow.lf)。移动状态另见 [typesys.py](../lanflow/typesys.py) 和 [checker.lf](../bootstrap/frontend/checker.lf)。

`32ba6a8` 新增的 11 个合法跨函数程序在 Windows 直接 LLVM 的 O0 和 O3 下通过 22 次运行，152 条拒绝全部匹配。受限重跑的 Windows 全量为 708 项通过。`a981aab` 追加 13 个合法程序，26 次运行通过，160 条拒绝全部匹配。`0f63f2a` 追加 6 个合法程序，12 次运行通过，172 条拒绝全部匹配。分批前后对照见本地 `build/m2/dev/flow-before.json`、`flow-after.json`、`holder-before.log` 和 `holder-after.log`。

`0f63f2a` 的 Windows 全量通过 729 项。针对 `chain_*` 的新增复验覆盖直接写、读出再绑定、跨函数写回、数组、映射、整体改绑、清空 Option 和保留相邻字段。最深的正反例包含 8 层转借和 8 层记录字段投影。对照位于 `build/m2/dev/chain-before.json` 和 `chain-after.json`。修复后 23 个用例均满足预期，12 个合法程序通过 24 次原生运行，183 条总拒绝诊断全部匹配。

### 三批修复的逐例对照

[62 个程序的原始判定对照](matrix/ownership-1241ede.csv)按各批次的修复前后版本分别统计。同一程序在宿主和自举检查器中的结果一致，只计一次。表中 `pass` 表示通过静态检查。诊断比对去掉宿主行列号和自举的 `err` 前缀。合法程序的运行结果另见语义矩阵。

| 修复前 | 修复后 | 程序数 | 漏拒绝 | 误拒绝 | 拒绝原因不对 | 修复后符合预期 |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| `32ba6a8` | `a981aab` | 21 | 7 | 10 | 0 | 21 |
| `a981aab` | `0f63f2a` | 18 | 11 | 0 | 0 | 18 |
| `0f63f2a` | `1241ede` | 23 | 5 | 4 | 2 | 23 |

以 `chain_record` 为例，经两次转借将记录字段改为指向 `y` 后，若在读该字段前写 `y`，旧检查器会放行。配对的 `chain_record_ok` 先读出字段，再改写 `y`，应能编译并返回 42。`chain_read` 和 `chain_whole` 原先都拒绝了程序，却分别归因于 `a` 和 `x`，现均定位到仍被借用的 `y`。

### 区分写入和返回的引用来源

`c1397ff` 只记录函数是否可能保存引用，未区分来源参数和写入目标。初测 12 项中，两套检查器都误拒绝 5 个合法程序，另有 1 个程序的错误原因不符。例如 `source_read_only` 把 `src` 存入 `dst.p`，另一个引用仅用于读取。调用后允许修改只读参数的来源，直到读完 `dst.p` 才允许修改已保存的来源。

`09425d8` 按函数、写入目标和来源参数记录可能的流向。返回值单列。两套检查器均追踪不可变别名、转发时的实参顺序、独立写入目标和条件分支。对重新赋值的局部别名、未解析调用和分析中的递归调用保留可能来源。新增的 15 个程序中 5 个须成功执行并返回 42，10 个须拒绝。后面 3 个反例专门检查别名改绑、作用域和递归。

Windows 定向实测通过 90 项所有权测试和 195 项拒绝诊断。5 个新正例与 2 个原有跨函数程序在直接 LLVM O0 和 O3 下共运行 14 次，输出与退出值均符合预期。原始数据在 `build/m2/finish/` 的 `source-before.json`、`source-after.json`、`source-extra.json`、`source1-reject.json` 和 `source1-run.json`。

### 仍需验证的边界

不会证明某个分支一定写入，也不会根据动态下标删除其他可能来源。写入目标存在多条可能路径、跨闭包的精确来源与任意循环的固定点仍需单独验证。异常路径对保护块中间状态取并集，尚未逐条证明哪些操作不会抛错。

## C 调用约定

[独立 C 探针](../bootstrap/ffi_probe.c)通过静态断言检查大小和偏移，并逐字段核对传入值。LanFlow 侧分别验证[记录](../bootstrap/ffi_records.lf)、[字节](../bootstrap/ffi_bytes.lf)和[错误返回](../bootstrap/ffi_bytes_errors.lf)。探针独立编译，不能把内部 BV 或 LFBytes 当作公开的 C 结构。

### 记录按值传递

在小端 x86-64 Windows 和 Linux 上，允许非空、非泛型记录，字段限 `Int32`、`UInt8`、`UInt16`、`UInt32` 和 `UInt64`。按声明顺序自然对齐，补齐末尾后大小限 1、2、4 或 8 字节。例如 `Frame` 的三个字段偏移为 0、2、4，总大小为 8 字节。两个 LLVM 后端逐字段装入同宽整数，传出时填充位清零，返回时忽略填充位。宿主 C 后端使用目标 C 编译器的自然布局。

12 字节探针在两个目标上生成了不同的参数和返回约定。当前明确拒绝此类大记录、三字节记录、嵌套记录、浮点字段及引用字段。不能据此推断其他架构、打包布局、位域、可变参数或任意函数指针兼容。

### 字节参数和返回值

```c
int32_t bridge_check(int32_t prefix, const uint8_t *a, int32_t na,
                     const uint8_t *b, int32_t nb);
const uint8_t *bridge_echo(const uint8_t *src, int32_t n, int32_t *out_length);
```

每个 `Bytes` 参数就地展开成只读指针和有符号 32 位长度。C 端只能在本次调用期间读取，不能保留、修改或释放。长度为零时不解引用。允许内嵌零字节和非 UTF-8 内容。

返回 `Bytes` 时，最后附加一个长度输出指针，调用前写入负数哨兵。C 端必须写入非负长度，非空结果须有可读数据。返回存储的所有权留给 C，调用者立即复制，之后 C 可以复用原存储。C 仍需保证指针在复制完成之前有效，声明的长度与可读区域一致。无法自动验证悬空指针或虚报长度。

直接 LLVM 通过运行时报告长度缺失、负长度和非空长度配空指针，能由 try/catch 捕获。宿主 AST 转 C、SSA 转 C 和 LLVM 的三条原生路径在无处理器时以 70 退出并报告 `invalid Bytes from C`。C 路径使用内联小缓冲和已有分配区策略。宿主 LLVM 将外部字节的副本保留到进程清理阶段。高频长期调用的内存上限仍需测量。

## 复验入口

在 `lanflow/` 内运行。Windows 可执行文件加 `.exe`，将 gcc 和 clang 参数换成本机绝对路径。原生重建输出目录须独立。

```sh
cmake -DCC=gcc -DLL_CLANG="$(command -v clang)" -DDIRECT_LLVM=ON -DOUT=build/selfhost -P bootstrap/selfhost.cmake
cmake -DBUILD=build/selfhost -DLL_CLANG="$(command -v clang)" -DWORK=build/two-generations -P bootstrap/check_native.cmake
python -m pytest -q tests/test_c_abi.py tests/test_ownership_flow.py tests/test_check_rejections.py
python -m bootstrap.check_ffi --compiler build/selfhost/stage3 --runtime build/selfhost/llvm_runtime.o --ssa-verifier build/selfhost/verify-ssa --cc gcc --output build/ffi.json
python -m bootstrap.check_rejections --compiler build/selfhost/stage3 --output build/rejections.json
python -m bootstrap.check_direct --compiler build/selfhost/stage3 --runtime build/selfhost/llvm_runtime.o --ssa-verifier build/selfhost/verify-ssa --suite codegen --cases bootstrap/semantic_edges.json --opt 0 3 --jobs 1 --output build/edges.json
python -m bootstrap.semantic_matrix --compiler build/selfhost/stage3 --runtime build/selfhost/llvm_runtime.o --ssa-verifier build/selfhost/verify-ssa --jobs 1 --progress --output build/matrix-fresh
```

前两条不依赖 Python。若在已移除 Python 的 PATH 下复验两代驱动，可增加 `-DREQUIRE_PURE_PATH=ON`。之后再恢复测试工具环境。最后一条使用新的输出目录，任何一列出现拒绝也会返回非零。先核对 `progress.jsonl` 的结束记录和总行数，再检查 `matrix.json` 中各路径的状态与进程输出。详见[矩阵读法](SEMANTICS_PHASE45.md)、[自举与阶段边界](SELFHOST_PROGRESS.md)和[运行时清单](RUNTIME_PHASE52.md)。
