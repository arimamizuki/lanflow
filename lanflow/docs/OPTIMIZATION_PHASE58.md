# Phase 58　自举直接 LLVM 的优化验证

固定编译器基线 `a2c6eca` 和优化版 `4ef8792`。两版均编译同一份 [LanFlow 源码](../benchmarks/rays/scene.lf)。这是开发期的深度图测试。最终候选需要按 [Phase 61](PHASE61_RATTLE_EVALUATION.md) 重新测量，此处没有 Rattle 的实测成绩。

## 测试内容

- [C11 与 C++17](../benchmarks/rays/scene.c)、[Rust](../benchmarks/rays/scene.rs)、[Python](../benchmarks/rays/reference.py) 和 LanFlow 使用相同的八个球体、15 个节点的固定 BVH、从左到右遍历、双精度交点计算、按像素编号加 271829 初始化的 xorshift32 和每像素四次采样。160 列、100 行，每帧 64,000 条主射线。没有多次反射、材质或大场景构建。
- [公共桥接](../benchmarks/rays/support.c) 负责计时、像素缓冲、平方根与文件写入。逐轮删除旧图，检查未写像素和完整 PGM 的 SHA-256。Python 顺序参考值为 `a267e3d7fc1a6aa208e232fa30c27477f9d964dfe61e5d845b7318c33032600b`。各平台 37 种配置各 1 次预热、7 次实测，296 帧全部匹配，另有 40 次独立构建和执行检查。轮内按种子 58271 打乱顺序。
- 程序顺序路径记为 workers 0。并行路径用 1、2、4、8 个工作线程或进程。加速比的基准是该实现的单工作者并行路径。渲染包含分配工作、启动与等待工作者，文件输出单列。启动包括参数处理和 Python 导入。总耗时包括进程回收。计时使用单调时钟。峰值为程序内部取样时的高水位，Windows 读取工作集，Linux 读取本程序的 VmHWM。Python 多进程另列父进程峰值与实际返回结果的每个子进程所报最高值之和，共享页可能重复计入，各峰值可能发生在不同时刻。没有测第三方 Python 原生加速库。
- Windows 10 19045，Ryzen 5 5600H，12 个逻辑处理器，16 GiB，LLVM-MinGW 23.1.8、Rust 1.100.1、Python 3.10.6。Linux 为同机隔离的 Alpine 3.22.8 客体，3 个虚拟处理器、3 GiB，Clang 20.1.8、Rust 1.87.0、Python 3.12.16。Linux 的 4 与 8 工作者均超配。两端分别计时，停止本项目其他重型构建后运行，未锁频或固定 CPU 亲和性。
- 自举驱动实际调用 `emit-llvm` 和独立验证器。Clang 在 O3 下链接各版匹配的运行时，浮点收缩关闭，Rust 使用 opt-level 3。另测 O0、关闭循环与 SLP 向量化、ThinLTO。ThinLTO 同时重编运行时，公共桥接仍用普通对象。解释器、FastVM、宿主 C、宿主 SSA→C、宿主 LLVM 和自举 C 均未用于生成这组 LanFlow 成绩。它们的正确性覆盖见[语义矩阵](matrix/phase58-4ef8792.csv)。

## 结果

表内为顺序渲染中位数及最小至最大值，单位毫秒。保留四位小数方便对照原始样本，精度受计时器和系统噪声影响。

| 配置 | Windows | Linux 客体 |
| --- | --- | --- |
| LanFlow 基线 O3 | 15.9337（15.3675–17.2759） | 19.8486（19.1209–23.0483） |
| LanFlow 优化后 O3 | 2.4330（2.3625–3.3391） | 2.4788（2.2579–2.8759） |
| LanFlow ThinLTO | 2.3195（2.2063–2.6692） | 2.4268（2.1894–2.8394） |
| LanFlow 关闭向量化 | 2.4621（2.2425–2.7663） | 2.4324（2.2628–2.7055） |
| LanFlow O0 | 19.1476（17.6106–21.5861） | 19.2758（17.9895–22.1039） |
| C11 | 1.6913（1.5180–1.7671） | 3.0189（2.8095–3.5796） |
| C++17 | 1.6770（1.5759–1.8262） | 3.0532（2.7588–3.5301） |
| Rust | 1.8773（1.5954–2.5046） | 3.0805（2.7744–3.9069） |
| Python 顺序 | 475.1551（431.6591–505.8604） | 810.1458（715.7674–895.9886） |

Windows 的顺序渲染速度提高约 6.55 倍，Linux 客体约 8.01 倍。端到端中位数分别从 32.76 降至 17.14 毫秒、从 22.35 降至 3.55 毫秒。顺序程序峰值中位数分别从 16.82 降至 5.04 MiB、从 13.34 降至 0.70 MiB。Windows 上优化后仍慢于三个原生对照。Linux 小场景排名变化，不能据此推断大型光追或任意机器上的排序。

[探针源码](../benchmarks/rays/passes.lf)配合[检查脚本](../benchmarks/rays/passes.py)在两个版本上各检查三种 IR 并运行，六次都输出 42。O3 中可见常量折叠、死计算消除、循环不变量移到 phi 之前和向量指令。关闭向量化后探针不含对应向量。优化版对固定字面量内的常量下标使用已证明安全的槽位，对动态下标在 IR 中检查，去掉索引装箱，限制记录快照栈化的生存期。语义回归覆盖越界、改绑、闭包逃逸和读取后修改。多个改动合并计时，不能分别归因。ThinLTO、向量化组的范围有重叠，不据此切换默认配置。

Windows 的八工作者加速比在优化后为 2.17，Linux 客体为 1.66。Python 线程两端均约 0.96，进程池约 1.38 和 2.35。小帧的工作者启动成本占比高。热工具链下清空目标目录后，编译和链接中位数为 Windows 297.44 毫秒、Linux 233.67 毫秒。两者都使用已建好的运行时和桥接对象。编译时间与场景组装分别保存在 build-summary.csv 和 summary.csv。

## 证据与重跑

| 平台 | 原始记录和汇总 | 其他证据 |
| --- | --- | --- |
| Windows | [计时](matrix/rays-4ef8792/windows/samples.jsonl) · [汇总](matrix/rays-4ef8792/windows/summary.csv) · [编译](matrix/rays-4ef8792/windows/build-samples.jsonl) · [编译汇总](matrix/rays-4ef8792/windows/build-summary.csv) | [环境](matrix/rays-4ef8792/windows/environment.json) · [探针](matrix/rays-4ef8792/windows/passes.json) · [图表](matrix/rays-4ef8792/windows/rays.svg) |
| Linux | [计时](matrix/rays-4ef8792/linux/samples.jsonl) · [汇总](matrix/rays-4ef8792/linux/summary.csv) · [编译](matrix/rays-4ef8792/linux/build-samples.jsonl) · [编译汇总](matrix/rays-4ef8792/linux/build-summary.csv) | [环境](matrix/rays-4ef8792/linux/environment.json) · [探针](matrix/rays-4ef8792/linux/passes.json) · [图表](matrix/rays-4ef8792/linux/rays.svg) |

在两份独立源码目录按[原生构建说明](NATIVE_DRIVER.md)编译两个版本，保留各自完整构建目录。工具脚本使用 `6e252b4` 及 `49ea824` 的内存测量和导出修正。Windows 的实际测量早于 Linux 修正，Windows 计量分支未改。命令在含新版测量脚本的 lanflow 目录执行。报告中的 revision 是运行脚本所在检出的 HEAD，另据编译产物摘要核对两版编译器。仅对自己生成、可信的 manifest 执行构建计时。

```sh
python benchmarks/rays/passes.py --baseline "$OLD" --build "$NEW" --output "$OUT/passes"
python benchmarks/rays/run.py --baseline "$OLD" --build "$NEW" --output "$OUT/timings" --runs 7
python benchmarks/rays/build_times.py "$OUT/timings" "$OUT/compilation"
python benchmarks/rays/report.py "$OUT/timings" "$OUT/portable" --platform Linux --passes "$OUT/passes" --compilation "$OUT/compilation"
```

Windows 最后一条选择 Windows。每次必须使用新的结果目录。Linux 初次统计发现不同二进制的 ru_maxrss 中位数都为 18,460,672 字节，存在继承启动器峰值的问题。首次数据保留于 `build/phase58/linux-x86_64/4ef8792-rays/`，整组重跑后采用 `4ef8792-rays-b/` 下的 timings58b、compilation58b 和 passes58b。Windows 采用 `build/phase58/windows-x86_64/4ef8792/`。完整命令、工具绝对路径和 IR 留在本地各目录的 manifest.json、commands.json 和探针目录中。
