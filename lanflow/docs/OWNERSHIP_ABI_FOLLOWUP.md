# 预览后的所有权与 C 互操作复验

本轮以 `095d695` 的工作树为起点。Phase 60 旧预览包未更换。编译器和测试改动截至 `32ba6a8`。提交均在本机 `v2-dev`。

## 移动与借用

| 用例 | 修改前 | 修改后的规则 |
| --- | --- | --- |
| `move_*`、`move_cycle_*` | 首组 16 个非法程序放行 15 个。第二组 7 个循环负例均放行。 | 用完整字段路径记录移动，父字段写回只恢复其子树。分支保留隐式路径，循环保留零次入口，区分 break 和 continue，重查条件及下一轮读取。 |
| `flow_*` | 13 个负例均被放行，6 个合法程序中 4 个被拒绝。 | 追踪枚举载荷中的引用。合并 match、select、try 和 catch 的可达来源，异常可能在两次写入之间发生。 |
| `call_*` | 写入调用方的记录、数组或映射后，两个检查器都可能提前释放原值。向函数传入已有的可变引用又可能被误判为自身冲突。 | 对可能写入或转发可变容器的调用，保留借入实参的来源，直到调用方最后一次使用该存储。传入同一个独占引用两次仍会冲突。 |

合法程序见[边界集](../bootstrap/semantic_edges.json)，逐条检查输出和进程退出值。非法程序见[拒绝集](../bootstrap/semantic_rejections.json)，检查诊断及无残余 IR。宿主和自举逻辑分别在 [borrowck.py](../lanflow/borrowck.py) 和 [borrow.lf](../bootstrap/frontend/borrow.lf)。移动状态另见 [typesys.py](../lanflow/typesys.py) 和 [checker.lf](../bootstrap/frontend/checker.lf)。

`32ba6a8` 新增的 11 个合法跨函数程序在 Windows 直接 LLVM 的 O0 和 O3 下通过 22 次运行，152 条拒绝全部匹配。当前按函数体是否可能保存引用保守判断。不会证明某个分支一定写入，也不会根据动态下标删除其他可能来源。多个借入实参只保存其中之一、经多重别名间接写回、跨闭包的精确来源与任意循环的固定点仍需单独验证。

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
python -m bootstrap.check_direct --compiler build/selfhost/stage3 --runtime build/selfhost/llvm_runtime.o --ssa-verifier build/selfhost/verify-ssa --suite codegen --cases bootstrap/semantic_edges.json --opt 0 3 --output build/edges.json
```

前两条不依赖 Python。若在已移除 Python 的 PATH 下复验两代驱动，可增加 `-DREQUIRE_PURE_PATH=ON`。之后再恢复测试工具环境。详见[自举与阶段边界](SELFHOST_PROGRESS.md)和[运行时清单](RUNTIME_PHASE52.md)。
