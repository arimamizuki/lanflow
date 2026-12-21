# Phase 56　内存与退出路径复验

固定输入、采样阶段、资源计数见[逐轮原始数据](matrix/stability-d2568e8.csv)。Windows 与 Linux 各 288 行。使用与 Phase 55 相同的两套工具链，分别从干净检出构建。原始目录为 `build/phase56/{windows-x86_64,linux-x86_64}/d2568e8/`，Windows 优化前的输入在相邻的 `dev/original-{0,3}.jsonl`。可从 lanflow 目录复跑。

```sh
cmake -DCC=clang -DLL_CLANG=clang -DDIRECT_LLVM=ON -DOUT=build/stable -P bootstrap/selfhost.cmake
python -m bootstrap.check_stability --build build/stable --output build/stability.json
```

## 大块分配

在 `36c3f0c` 与 `d2568e8` 分别编译 [runtime_lifetime.c](../bootstrap/runtime_lifetime.c)，使用 C11、O0 和 O3。Windows 链接 psapi，Linux 用 pthread。程序重复 8 轮，每轮交替生成 128 个 128 KiB 切片和小字符串，插入并核对 8192 个键值，逐个启动并等待 128 个任务，接着检查首个切片与任务结果，再释放。异常退出探针另开进程，检查退出码 70 和标准错误。

两个平台的 O3 文本阶段申请量均为 16,780,178 字节。旧分配器把每个恰好占满新块的对象设成当前分配块，导致小块剩余空间长时间闲置。保留未用完的小块后，8 轮末尾的预留空间由 25,167,872 至 25,233,408 字节降为 16,844,800 字节，块数由 256 至 257 降为 129。清理后两端每轮块数均为零。计数不包含块头和系统分配器元数据。RSS 受系统页提交影响，不能当作分配总量。

## 同进程连续检查

[编译器探针](../bootstrap/compiler_batch.c)只重命名测试用 IR 副本的入口并接管初始化，每轮传入驱动源码、类型错误、多模块、缺失导入，交替执行八遍。检查 32 次结果与错误位置。调用间清理分配区，检查存活块、句柄、释放前后驻留量与峰值。

|环境|累计申请字节|进程峰值字节|释放后驻留字节范围|句柄或描述符|残留块|
|---|---:|---:|---:|---:|---:|
|Windows|419124144|58421248|5103616–5427200|66|0|
|Linux 客体|419117208|59166720|1040384|3|0|

在这 32 次检查内，同一输入的申请量未增长。未清理的单次长服务仍会保留已申请的对象。256 轮网络与任务探针、关闭期间的读和监听、失败退出均另测。长时间常驻服务、外部库内部内存、机器断电和内存不足尚无覆盖。

## 检测范围

[脚本](../bootstrap/check_stability.py)先验证空程序能编译、运行，再测试并发关闭、分配与任务、会合通道、关闭、语言特性、清理及运行时值。此轮 6 个 LanFlow 程序。对 ASan 和 TSan 使用插桩的 IR 副本，UBSan 覆盖 C 层。Windows 的 ASan、UBSan 通过，Clang 不支持 Windows GNU 目标上的 TSan。Linux 三项通过。没有对编译器全程、每个用户库和任意调度做检测。

双端分别通过 575 项、跳过 4 项 Zig 或 Wasmtime 相关测试。各通过 208 项专项、234 次直接运行、90 次通道压力运行和 16 个整数异常用例。另有[138 行对照](matrix/phase56-d2568e8.csv)及[运行时清单](matrix/runtime-d2568e8.csv)。直接 LLVM 的 O0、O3 均通过，其他后端的拒绝项仍在表中。
