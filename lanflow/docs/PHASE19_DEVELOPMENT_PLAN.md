# LanFlow Phase 19 编译路径一致性与后续计划

## 第一轮结果

在 Windows x86-64 上使用 Python 3.13.5、LLVM-MinGW Clang 23.1.7。比较本轮修改前后的本地工程快照。每种配置分别核对 14 个可执行示例和 20 个独立用例的退出码及标准输出。math.lf 是导入模块。pipeline 示例仅验证声明与入口，未验证流水线吞吐。

|路径|修改前|修改后|
|---|---:|---:|
|解释器|33/34|34/34|
|AST → C11|33/34|33/34|
|SSA → C11|33/34|33/34|
|SSA → LLVM|21/34|33/34|
|SSA → LLVM + LTO|21/34|33/34|

LLVM 两组各修复 5 个生成错误、5 个构建错误与 2 个输出错误。唯一剩余示例 option_result.lf 依赖 try/catch，四个原生配置均在生成原生代码时报告不支持。LTO 是同一后端的另一组构建参数。通过率只覆盖这批用例。

写回工程后，仓库 pytest 共 293 项全部通过，用时 356.64 秒。独立矩阵不计入该总数。另用整数错误类型验证循环中的问号传播，O0 和 O2 均返回预期值 42。

## 实现与边界

- LLVM 生成前复用泛型单态化。Result 用成功标记、成功值和错误值表示。问号在失败时保留错误并按外层函数的返回类型重新组装，在成功时继续执行。块拆分后重定向 phi 的前驱。异步任务内的问号暂未支持。
- 增加 none、is_ok、文本拼接、按内容比较和 text_len。与原生 C11 一样按字节计算文本长度。当前拼接缓冲区保留到进程退出，后续需做长时间循环的内存测试。
- LLVM 对小整数执行可变参数提升，Char 使用字符格式。解释器布尔打印由 True/False 改成与 C11 一致的 1/0。types_and_index 允许 3 与 3.0 两种等值浮点格式。
- tree、render、queue、short、core、init、arithmetic、codec 的 Linux x86-64 目标 O2 LLVM IR 与上轮保存文本一致。运行时 C 文件有改动，仍需重新链接和测量才能判断性能。

## 复测

在工程根目录执行，若 clang 已在 PATH 中可省略第一行。

~~~powershell
$env:CLANG = 'D:\tools\llvm-mingw\bin\clang.exe'
python -B benchmarks/backend_matrix.py --jobs 6 --output matrix.csv
python -B benchmarks/backend_matrix.py --modes llvm lto --cases result_branch result_change result_error text_compare char_print --strict
python -B -m pytest -p no:cacheprovider -q tests --tb=short
~~~

完整矩阵加 --strict 后，任何未通过项都会返回非零退出码。SSA → C11 如退回 AST 会单独标记 fallback。CSV 中的时间包含并发调度及进程启动开销，只用于定位超时。只运行受信任的本地程序。

## 后续顺序

1. 先明确 try/catch 的捕获边界、跨函数传播与资源释放规则。加入正常路径、嵌套捕获、函数调用、未捕获错误测试，保持不支持时明确报错。
2. 补充 Unicode、空文本、长循环分配、错误载荷、闭包与并发组合测试。将完整矩阵作为回归检查，单独跟踪已知失败。
3. 用同一份光追源码、场景和输出校验比较 SSA → LLVM、LTO、C11、C++、Rust、Python。分离编译和运行，固定线程数，多次测中位耗时与峰值内存。
4. 依据测量结果分别评估 SSA 循环优化、临时分配和线程调度。每项独立开关并复测正确性。后续推进内存管理、标准库和自举。
