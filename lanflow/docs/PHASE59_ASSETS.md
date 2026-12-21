# Phase 59　实验资产登记与迁移边界

这里只登记开发期间找到的输入、测试工具和复现条件。最终提交冻结后按[实验规划](PHASE61_RATTLE_EVALUATION.md)复查上游版本、原始资料和许可，重新测量。下表的原始参考固定在 [anthropics/rattle 3237c149](https://github.com/anthropics/rattle/tree/3237c1496bb7566637d2bacf51c67d8c984d4e56)，提交日期为 2026 年 12 月 17 日。没有把上游自报时间或分数计入本项目成绩。

## 上游材料

| 资产与证据 | 复现条件和判断 | 本地状态 |
| --- | --- | --- |
| [x86 模型的单层启动](https://github.com/anthropics/rattle/blob/3237c1496bb7566637d2bacf51c67d8c984d4e56/x86-model/x86-examples/linux/run.sh) · [构建脚本](https://github.com/anthropics/rattle/blob/3237c1496bb7566637d2bacf51c67d8c984d4e56/x86-model/x86-examples/linux/build.sh) | 这是以 Lean 执行的 x86 模型。按脚本构建 Linux 7.0、initrd 和 BusyBox。标准组 4 个处理器、64 MiB，Ubuntu 内核组 256 MiB。保存未过滤串口、内核版本、CPU 数、shell 回应、退出码与脚本核对结果。 | 当前仅做[指令和端口探针](../benchmarks/cpu/step.lf)。单层启动未测。用于编译器跨平台验证的 Hyper-V 客体不计成绩。 |
| [KVM 演示说明](https://github.com/anthropics/rattle/blob/3237c1496bb7566637d2bacf51c67d8c984d4e56/x86-model/x86-examples/kvm/README.md) · [运行入口](https://github.com/anthropics/rattle/blob/3237c1496bb7566637d2bacf51c67d8c984d4e56/x86-model/x86-examples/kvm/run.sh) · [预期输出](https://github.com/anthropics/rattle/blob/3237c1496bb7566637d2bacf51c67d8c984d4e56/x86-model/x86-examples/kvm/expected) | 在模型的第一层 Linux 内由首进程通过 KVM 启动第二个 Linux，两层各一个处理器。检查第二层内核、KVM 识别、用户态校验结果、复位和上层收到复位。脚本关闭更深层嵌套。 | 受阻。需要实现或接入有来源的完整处理器、分页、中断、虚拟化扩展及设备模型。原组只验证两层。更深尝试需另列，提供父子日志关联、设备限制与停止原因。 |
| [光追说明与实验方法](https://github.com/anthropics/rattle/blob/3237c1496bb7566637d2bacf51c67d8c984d4e56/rattle/examples/ray_tracer/README.md) · [演示](https://github.com/anthropics/rattle/tree/3237c1496bb7566637d2bacf51c67d8c984d4e56/rattle/examples/ray_tracer/demo) · [场景](https://github.com/anthropics/rattle/tree/3237c1496bb7566637d2bacf51c67d8c984d4e56/rattle/examples/ray_tracer/scenes) | 源码有普通版和优化版，覆盖球体、盒体、多线程 BVH 和光线遍历。性能小节描述 5 个场景、1280 列 720 行、每像素 256 次采样，计时包括 BVH 构建。对照使用单独调优的 C++ 与 Embree 4.4。原作者说明早期性能基准未随仓库提供。 | 可迁移公开演示与场景。与原性能组的等价性待查。Phase 58 是本项目追加的小型深度图对照。下一步先核对相机、材质、随机序列和像素误差，再扩大场景。 |
| [其他 x86 演示](https://github.com/anthropics/rattle/blob/3237c1496bb7566637d2bacf51c67d8c984d4e56/x86-model/x86-examples/README.md) · [Rattle 样例目录](https://github.com/anthropics/rattle/tree/3237c1496bb7566637d2bacf51c67d8c984d4e56/rattle/examples) | 包括编译器、解释器、压缩、服务和交互演示。需逐组核对依赖授权、工作量、退出状态和校验文件。 | 纸牌在已查的两个样例目录中没有定位到对应入口。来源待核，不能归为原作者测试。未运行未核实的外部程序。 |

上游仓库[许可文本](https://github.com/anthropics/rattle/blob/3237c1496bb7566637d2bacf51c67d8c984d4e56/LICENSE)标明 Apache 2.0。[内核与 BusyBox 依赖清单](https://github.com/anthropics/rattle/blob/3237c1496bb7566637d2bacf51c67d8c984d4e56/x86-model/x86-examples/linux/packages)含独立软件包的下载相对路径和摘要，需分别复核授权。此次只读取公开资料与源码清单，未把上游代码、系统镜像或演示媒体写入项目。清单原始文件的 SHA-256 为 `4809c6e358a37679d3e28c42d14eb196f13abd381667dfc28d48e0d28ed6ea8a`，KVM 预期输出文件为 `9d65bdd0dfc235bd1d83e56e0d3cf19cdb6567a9ab6b5a5c6d6ff73e3fbc6480`。

## 本地 CPU 探针

[指令参考](https://cdrdv2-public.intel.com/671110/325383-sdm-vol-2abcd.pdf)与[汇编输入](../benchmarks/cpu/device.s)。仅实现 MOV、ADD、CMP 的 EAX 立即数形式，短 JNE 与 JMP、AL 的立即数端口 IN 与 OUT，以及 HLT。只观察零标志。端口 16 返回当前指令计数低字节，端口 17 记录最后一字节和写次数。每条完成的指令占一个逻辑时钟。此处时间和端口是测试约定，不对应物理时钟或外设。没有固件、真实特权级、页表、设备总线、KVM 或内核。

```sh
python benchmarks/cpu/probe.py --build build/native --output build/cpu-probe
```

[运行工具](../benchmarks/cpu/probe.py)先调用 Clang 汇编，以 objcopy 抽取 22 字节输入并核对编码，原始对象只作为数据。12 组期望状态在运行前固定，覆盖循环、预算、回绕、正负位移、取指越界、操作数截断、未知设备、未支持指令及连续端口写。解释器、直接 LLVM O0 和 O3 均检查退出原因、PC、EAX、零标志、逻辑时钟、最后写值和写次数。命令与输出保存在 commands.jsonl，逐项状态保存在 states.json。首次测试使用 Phase 60 试装包里的源码重建编译器。参见[双端一致的 12 组逐项状态](matrix/cpu-32d430a.json)。在 `a2e6871` 上再次核对三条路径。两端独立运行的命令日志保存在各自的本地证据目录。

## 项目原有测试

[历史脚本](../benchmarks/run_rattle_eval.py)的负例、审计延迟、生命游戏、数据扫描和排序是 LanFlow 项目自有测试。它们没有对应的 Rattle 实测分数。旧 JSON 保持不变。先按[工程复验说明](WORKFLOW_PHASE59.md)单独校验。最终候选仍需另建结果目录，按统一算法和输入口径重新测量。
