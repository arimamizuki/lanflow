# Phase 60　双平台本地预览与复核

最新一轮复验使用 `09425d833a38e0c4303af44fb9298d6b692e2e7c`。[最新交接](SELFHOST_PROGRESS.md#当前提交的定向复验)单列改动、证据与待签收项。以下保留 `a2e68714761dd71030f3668fc6dcd1a8bc48249c` 的历史预览资料。测试对象是自举子集，生成的包未签名，仅供本地复核。仓库未确认项目整体再分发许可。保留现有 C 源码种子、默认后端和发布记录。此处的“升级”指在独立目录试装新旧预览包。

## 搭档从这里开始

1. 先核对完整提交或接收本机已生成的对应包。此轮只在本地提交，远端分支未同步。按[离线试装](PREVIEW_INSTALL.md)检查包摘要、逐文件清单与依赖。工具链需预装，Windows 使用 LLVM-MinGW，Linux 为 Alpine x86-64 musl。没有验证 glibc 版原生包。
2. 在新的目录按[双包日志工程](../examples/log_summary/README.md)手工安装、运行、改坏依赖、读出诊断位置、修复并重测。记录系统、工具版本、包摘要、命令、输出、失败及修正过程。脚本会自动复验同一流程。独立搭档需要自行完成并留存记录。
3. 两人复核种子、包来源、许可证、支持矩阵、工具依赖、负例及回退日志。将发现的问题关联到可单独复现的程序。不能用开发者的自动测试替代独立复核。不得从本页推断已获发布授权。

### 离线接手本地源码

本轮没有推送。可在已有完整基线的仓库中导入本地增量包，并检出到单独的工作目录。先把增量包放在仓库的上级目录，核对随附的摘要。以下命令从含有 `.git` 的仓库根目录运行，目标目录应尚未创建。

```sh
git cat-file -e 0399d915b991791b3665afd7bcc97b6293d67253
git bundle verify ../lanflow-phase60.bundle
git fetch --no-tags ../lanflow-phase60.bundle refs/heads/v2-dev
git worktree add --detach ../lanflow-review FETCH_HEAD
git -C ../lanflow-review log -2 --oneline
git -C ../lanflow-review status --short
```

增量包包含代码、测试与本文档。二进制包和大日志单独保存。复现表中编译器和打包工具时，在独立工作目录选择 `a2e68714761dd71030f3668fc6dcd1a8bc48249c`，从其 `lanflow/` 目录执行构建。后续文档提交不参与该版打包。外部工具版本、环境或路径变化时，先按目标平台核对 IR 和程序输出。

## 核验来源

仓库基线是 `0399d915`，引导链见[复验说明](BOOTSTRAP_REPRODUCTION.md)。种子 `bootstrap/seed.c` 按 LF 规范化后的 SHA-256 为 `846116bb21e2ea4ba1dcd76700fa331ebf1b292a56ef42e53f0d43efffeab21c`。Windows 的核心构建路径限制为 Clang、CMake 和系统工具，Linux 核心构建在不含 Python 的 chroot 中运行。Python 和 Git 用于宿主对照、打包和收集证据。每个平台只在本机相同工具链和目标配置内比较 IR。

| 平台 | 三代前端 IR 的 SHA-256 | 压缩包 SHA-256 |
| --- | --- | --- |
| Windows x86-64 | `67dc27a5de0260ec75723592a617f6215a58585167a896fe06080d6b3b9b4873` | `ef5134317ff2007d1d95a07239e8e83ce4de6050dcf181b4246fed880c0f71b3` |
| Linux x86-64 musl | `96bd5d9b9c0632c29b1e00f4361f3d08c907780f8cebf43a519e7a46a533b941` | `ef071b185c40e74780072761821b67e7503bd1b715f59c971433d1408ef91348` |

两端各独立打包两次，在本次构建目录和工具链内结果一致。归档包括编译器、运行时对象、源码引导链、示例、说明和清单。旧包使用 `4ef87921a743676f3cd020211624b97c59ed6980`，新包使用上表提交。新目录安装、并排升级、切回旧版及篡改副本后拒绝安装均通过。没有修改系统路径。包摘要没有提供发布签名或来源认证。

## 本轮实测

| 检查 | Windows 10 x86-64 | Linux Alpine 3.22.8 x86-64 |
| --- | --- | --- |
| 构建工具 | Clang 23.1.8、CMake 3.31.10、Python 3.10.6 | GCC 14、Clang 20.1.8、CMake 3.31.7、Python 3.12.16 |
| 全量 pytest | 639 通过，无跳过 | 635 通过、4 跳过。补测 6 通过，覆盖 4 个跳过项 |
| 专项 pytest | 238 通过 | 238 通过 |
| 三代前端、两代驱动、包内源码重建 | 通过，7 份 IR 对齐 | 通过，7 份 IR 对齐。另用 opt 校验 |
| 直接 LLVM 基础及边界程序 | 118 次及 136 次通过 | 118 次及 136 次通过 |
| 精确拒绝、除法陷阱、SSA 验证 | 101、16、36 通过 | 101、16、36 通过 |
| C 接口 | Clang、GCC 各 4 次运行、6 个拒绝通过 | GCC 4 次运行、6 个拒绝通过 |
| 并发通道交接 | 解释器、直接 O0、直接 O3 各 30 次通过 | 同左 |
| 离线安装、升级、回退、损坏检测 | 全部通过 | 全部通过 |

[逐项语义矩阵](matrix/phase60-a2e6871.csv)双端 148 行完全相同。解释器、直接 O0 与 O3 各通过 148 项。FastVM 通过 73 项、拒绝 75 项。宿主 C、SSA→C 与 LLVM 各通过 125 项、拒绝 23 项。自举 C 通过 128 项、拒绝 20 项。没有错值、超时或链接失败。全模式命令把所有非通过项计入退出码，因此两端均返回 1。另见[运行时符号核对](matrix/runtime-a2e6871.csv)和[包内源码重建摘要](matrix/bootstrap-a2e6871.csv)。

WASI 使用 Zig 0.14.0 和 Wasmtime 48.0.11。Linux 的初始 PATH 缺少两项工具，补测命令为 `python3 -m pytest -v -ra tests/test_lanflow.py -k "wasm or wasi"`。测试专用路径使用独立的 Debian 12 动态加载器及依赖运行 Wasmtime，未更改 Alpine 的系统库。下载内容按工具发行摘要和经签名验证的 Debian 索引校验。此过程仅验证功能。补测组包含原已通过的两项，不能在全量上再加六项。

本地证据位于 `build/phase60/windows-x86_64/a2e6871/` 与 `build/phase60/linux-x86_64/a2e6871/`。Windows 查看 `pytest-full.log`、`semantics/matrix.json`、`试装 3/results.txt` 和 `from-archive/repeat.txt`。Linux 查看 `proof60c.log`、`pytest-p60c.log`、`wasm60.log`、`sem-p60c.json`、`preview60c/试装 3/results.txt` 和 `recold60c.log`。压缩包和独立摘要在 `build/phase60/previews/a2e6871/`。这些构建产物不纳入 Git。

## 复跑

按[引导说明](BOOTSTRAP_REPRODUCTION.md)构建好 `build/native` 后，在该提交的干净检出下执行。旧包也要从其源码对应的构建目录生成。所有输出目录都要使用新路径。

```sh
python -m bootstrap.package_preview --build build/native --revision a2e68714761dd71030f3668fc6dcd1a8bc48249c --output build/new-preview
cmake -DOLD=build/old-preview -DNEXT=build/new-preview -DWORK=build/trial -P bootstrap/rehearse_preview.cmake
python -m bootstrap.check_rejections --compiler build/native/stage3 --output build/rejections.json
python -m bootstrap.check_direct --compiler build/native/stage3 --runtime build/native/llvm_runtime.o --ssa-verifier build/native/verify-ssa --suite codegen --cases bootstrap/semantic_edges.json --opt 0 3 --output build/edges.json
python -m pytest -q -ra
```

Windows 的可执行文件加 `.exe`。旧包与新包的安装目录彼此独立。压缩包内还有从源码冷启动的命令。回退后再次验证旧包清单，重新运行日志工程。将结果与原始 `results.txt` 对照。移除试装时只清理独立创建的试装目录。

## 变更和限制

- **正确性**　`a2e6871` 在[宿主](../lanflow/borrowck.py)和[自举](../bootstrap/frontend/borrow.lf)同步追踪写入数组、映射、记录及可变引用目标的借用。修正直接 LLVM 和自举 C 对引用字段的替换，以及宿主 LLVM 对已改绑指针的读取。首次实测记录字段在 O0 和 O3 均报不可变引用，宿主 LLVM 改绑程序曾错误返回 1。修复后均返回 42。
- **覆盖**　[负例](../bootstrap/borrow_cases.json)增加 17 组，含别名、重复投影、兄弟元素、分支、逃逸和无法确定存储位置的写入。[运行用例](../bootstrap/semantic_edges.json)增加 5 组。容器局部更新保守保留可能仍存在的旧来源，这可能延长旧引用的限制。整体改绑与局部更新分别处理。复杂多级别名、跨过程生命周期和任意深度部分移动仍需验证。
- **资源与性能**　[稳定性检查](STABILITY_PHASE56.md)、[调度实验](PARALLEL_PHASE57.md)、[光追测试](OPTIMIZATION_PHASE58.md)与[大型工程回放](WORKFLOW_PHASE59.md)记录了各自版本与环境。大字面量发射仍有高内存峰值，运行历史程序需保留资源上限。这些结果不可作为本次预览包的最终性能成绩。
- **兼容性**　C 互操作只覆盖已验证的固定签名。记录按值 ABI、原始缓冲区和回调仍有缺口。Python 工具、WebAssembly 和自举原生路径分别测试。未更改默认编译器。
- **后续**　完成语言与运行时剩余项、搭档独立复现、双人审查和候选冻结后，再按[实验规划](PHASE61_RATTLE_EVALUATION.md)重查上游并采样。当前没有在 LanFlow 虚拟 CPU 上执行 Linux 内核或嵌套启动。
