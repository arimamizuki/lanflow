# LanFlow 自举交接 · Phase 43

本页记录 v2-dev 在 7e79b53 之后的工作。HANDOVER.md 保留早期项目背景，旧提交号和功能列表只反映当时状态。以下命令在仓库的 lanflow 子目录运行。

## 当前状态

自举编译器源码在 bootstrap/lanflow_front.lf。seed.c 先构建第一代，后续使用 LanFlow 实现的 SSA → LLVM 后端生成自身的 IR。Clang 负责编译和链接。bootstrap/llvm_runtime.c 与 lf_boot.h 仍提供对象、内存、并发、网络等支持。部分纯标量程序可独立链接。自举固定点不能证明全语言语义一致。

这次保留了现有的 UInt32、嵌套赋值、select、取消、TCP 等实现及相关测试。另修复审查发现的四类差异。

| 场景 | 约定与复测 |
| --- | --- |
| 枚举相等 | 直接后端比较标签和载荷。覆盖相同及不同整数、不同文本。复杂句柄及循环容器未验证。 |
| 异常退出 | 错误传播到最近 catch 或函数出口时，按逆序执行退出范围内的 defer。清理期间暂存原错误。覆盖本地和跨函数传播。 |
| UInt32 | 算术结果按 2 的 32 次方取模，移位次数只取低 5 位。解释器两条执行路径遵循该规则。 |
| Float64 转 Int32 | 向零截断，越界饱和到有符号 32 位边界，NaN 取 0。直接 LLVM 使用 llvm.fptosi.sat.i32.f64。 |

## 复验

```sh
cmake -DDIRECT_LLVM=ON -P bootstrap/selfhost.cmake
python -m pytest -q tests/test_selfhost_semantics.py tests/test_phase43_selfhost.py tests/test_integer_divrem.py
```

Windows 可以用 -DCC 和 -DLL_CLANG 指向 LLVM-MinGW 的 clang.exe。CMake 会比较 stage2.ll、stage3.ll 和 reproduced.ll，并执行 O0 和 O3 测试。新增的 bootstrap/direct_regressions.lf 应打印 42 并返回 0。解释器测试共用这份源文件。

本次 Windows 验证包含三代 IR 一致性、9 个专项测试、45 个代码生成样例和 14 个仓库示例。后两组单独用 stage3 --emit-llvm 生成 IR，Clang -O2 链接 llvm_runtime.o，再对比退出码和输出。输入及预期分别见 bootstrap/codegen_cases.json 和 benchmarks/backend_matrix.py 的 EXAMPLES。它们不包含在上述两条命令中。

## 交接后优先事项

1. 在 Linux 重做直接自举和原生测试，补跑全量测试。检查清理代码再次抛错、嵌套处理器、复杂枚举载荷和无缓冲通道竞争。
2. 继续核对宿主其他后端与自举 C11 路径的边界行为。不要从直接 LLVM 的测试结果推断所有后端都一致。
3. 对照 bootstrap/README.md 处理其他整数宽度、外部调用等缺口，区分必要的平台接口和可迁入 LanFlow 的运行时逻辑。

报告与演示材料沿用本地已有版本，未根据本轮修复重新生成。历史基准结果未重跑。
