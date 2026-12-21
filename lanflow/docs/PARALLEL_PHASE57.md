# Phase 57　并行负载与调度

## 结论

保留当前默认运行时。反复调用很短的并行循环适合复用线程。独立任务的耗时差异大时，分块和工作窃取能减少等待。每次迭代只争用同一个计数器时，争抢分块会进一步拖慢程序。此时使用专用的 32 位原子单元更有效。实验中的动态调度不能保证相互阻塞的迭代同时开始，仅供独立循环试验。

## 验证顺序

1. 首次基线在 Windows 的 `5852078/before`，编译器为 `d2568e8`。新增的[嵌套用例](../bootstrap/direct_nested.lf)发现了错误传播缺陷。工作线程触发 unwrap 错误后，调用者跳过了外层 catch，以 70 退出。见 `dev/nested-failure.json`。修复 `5852078` 在 join 后发出检查。O0、O3 均输出 42，退出码 0。与调度变化分开复验。
2. 修复后两端分别完成三代固定点、两次驱动重建、208 项专项、575 项全量通过和 4 项因缺少 Zig 或 Wasmtime 跳过。[138 行矩阵](matrix/phase57-5852078.csv)和[运行时清单](matrix/runtime-5852078.csv)跨平台一致。直接 O0、O3 各通过全部 138 行。矩阵其他路径仍有明确拒绝。
3. 调度对照统一用 `dfc2c14` 冷启动。Linux 虚拟机同时运行前一轮测试、矩阵和新一轮驱动重建时出现 OOM，第二代前端生成以 137 退出。保留 `failed-57b.log` 与 `oom-57b.log`。清理已归档的临时文件，等前一轮测试结束，在相同 3 GiB 限制下使用新目录重新构建两代成功，见 `retry57b.log`。未验证多路自举并发时有界内存。
4. [运行时检查](../bootstrap/check_schedulers.py)分别构建六种配置。两端各自的 control 对象与默认对象 SHA-256 相同。每种配置逐索引检查 56 组区间，线程数先升至 32 再缩至 1。O0、O3 运行六种程序，嵌套、等待、取消、捕获、关闭及边界检查通过。两端原生、ASan、UBSan 均通过，Linux TSan 通过，Windows TSan 不可用。额外插桩程序只覆盖 partitions、nested 和 tasks。原始 checks.json 中原生行的 probe 键被编译命令占用，可用 coverage 字段识别，后续脚本已分开记录。

## 同输入计时

[LanFlow 负载](../benchmarks/parallel/workload.lf)只改工人数，顺序对照另移除 parallel。每组固定使用直接 LLVM 的同一份 IR，分别链接 O2 运行时和 O3 应用，独立 [C 校验程序](../benchmarks/parallel/reference.c)只用于验证。均匀组每个分片迭代 8192 次，偏斜组将相同总工作量集中在前 256 个分片。原子组每轮 65536 次累加。调度组测从发起到各迭代开始的延迟及整体返回耗时。通道组一个发送者和一个异步接收者，容量 32，逐条测量 8192 条消息从调用发送前到接收后的时间，包含发送阻塞。

每台机器三轮，固定种子 5721 轮换顺序。每组每进程去掉第 1 个样本，保留后续 7 个，调度组保留 100 个。每端 129 组、11079 个计时样本，全部通过校验。延迟分位数采用向上取整的顺序统计量。CSV 中 speedup 与 efficiency 使用同一配置单工人的中位数，vs_serial 使用普通顺序循环。内存为 Windows 峰值工作集或 Linux getrusage 的进程高水位，同时保留当前驻留量，未扣运行库和进程启动开销。未锁频、未绑核，临时工具下载可能带来背景负载。两端依次跑，虚拟机时延不能视为物理 Linux 成绩。

|负载与平台|默认线程|固定线程池|分块|工作窃取|专用原子|线程池加专用原子|
|---|---:|---:|---:|---:|---:|---:|
|Windows 8 线程均匀，毫秒|4.0763|3.8102|3.4957|3.5253|4.0732|3.9653|
|Windows 8 线程偏斜，毫秒|24.1377|23.7255|3.5098|3.7246|24.2657|23.8982|
|Windows 8 线程原子，毫秒|2.0490|2.0173|2.8619|2.6965|1.1506|1.0643|
|Windows 8 线程调度，微秒|436.5|50.3|48.6|49.4|454.8|45.1|
|Linux 3 线程均匀，毫秒|10.0780|9.8753|9.2088|9.4768|9.7732|9.5117|
|Linux 3 线程偏斜，毫秒|25.9224|25.8981|9.7007|9.8060|25.9950|25.4401|
|Linux 3 线程原子，毫秒|3.5961|3.2488|4.2938|3.9644|2.4090|2.3695|
|Linux 3 线程调度，微秒|145.7|101.3|97.4|102.3|153.2|96.3|

Windows 8 线程分块偏斜组相对单工人加速 7.58 倍。12 线程为 9.72 倍。默认通道组每秒约 254 万条，P99 为 27.3 微秒。Linux 客体默认通道组每秒约 90 万条，P99 为 65.2 微秒。Linux 的 4 和 8 线程均超过 3 个虚拟处理器。8 线程窃取方案的原子组退化到 10.10 毫秒。

[Windows 汇总](matrix/parallel-dfc2c14/windows/summary.csv) · [逐次记录](matrix/parallel-dfc2c14/windows/samples.jsonl.gz)

![Windows 并发运行时](matrix/parallel-dfc2c14/windows/parallel.svg)

[Linux 汇总](matrix/parallel-dfc2c14/linux/summary.csv) · [逐次记录](matrix/parallel-dfc2c14/linux/samples.jsonl.gz)

![Linux 客体并发运行时](matrix/parallel-dfc2c14/linux/parallel.svg)

## 复跑

从 lanflow 目录运行，输出目录必须是新的。Windows 最后一档为 12，Linux 使用 1、2、3、4、8。只在检查通过后计时。对象标识 pool、chunks、steal、word、poolword 分别对应上表后五列。块大小为 8，循环长度不足工人数的 32 倍时仍用静态划分。嵌套或并发团队使用原线程方案，异步和管道任务始终有自己的工作线程。

```sh
cmake -DCC=clang -DLL_CLANG=clang -DOUT=build/p57 -DDIRECT_LLVM=ON -P bootstrap/selfhost.cmake
python -m bootstrap.check_schedulers --build build/p57 --output build/variants --sanitizers address undefined thread
python benchmarks/parallel/run.py --build build/p57 --output build/runs --threads 1 2 4 8 12 --runtime pool=build/variants/pool.o --runtime chunks=build/variants/chunks.o --runtime steal=build/variants/steal.o --runtime word=build/variants/word.o --runtime poolword=build/variants/poolword.o
python benchmarks/parallel/report.py build/runs build/plots --platform Windows
```

原始目录为 `build/phase57/{windows-x86_64,linux-x86_64}/dfc2c14/`，Windows 见 `timings`、`variants`，Linux 见 `timings57b`、`p57b-variants`。manifest.json 保留完整命令、可执行文件摘要和顺序。仅保留不含本机路径的汇总和压缩样本在版本库。此处为开发期测量，最终 Rattle 对照须重新执行。
