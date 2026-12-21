# LanFlow 自举交接 · Phase 43

**最新本地代码 `c1397ff`**　Windows 已通过三条引导路线、两代驱动重建和仓库外工程。已修复跨后端对照发现的 5 个程序的生成错误，并补入定向测试。先看[本轮结果与未验证项](docs/SELFHOST_PROGRESS.md#当前复验范围)和[借用误判的逐例记录](docs/matrix/ownership-1241ede.csv)。未推送，未更换默认后端或种子。本版尚无 Linux 复验和完整矩阵结论。

**后续进度**　请从[双平台复验与当前交接](docs/SELFHOST_PROGRESS.md)查看最新实测、未通过的检查和下一步。已记录[运行时迁移](docs/RUNTIME_PHASE52.md)、[原生驱动](docs/NATIVE_DRIVER.md)和[引导链复验](docs/BOOTSTRAP_REPRODUCTION.md)。Phase 55 已完成双端自动复验。另见[稳定性](docs/STABILITY_PHASE56.md)和[并发报告](docs/PARALLEL_PHASE57.md)。[Phase 58](docs/OPTIMIZATION_PHASE58.md) 已复核双端光追。[Phase 59 工程验证](docs/WORKFLOW_PHASE59.md)和[实验资产登记](docs/PHASE59_ASSETS.md)已更新。[Phase 60 双端本地预览](docs/PHASE60_PREVIEW.md)仍对应 `a2e6871`。预览后的本地进展见[所有权与 C 互操作复验](docs/OWNERSHIP_ABI_FOLLOWUP.md)及[当前交接](docs/SELFHOST_PROGRESS.md)。完整语言覆盖、独立搭档复验、双人审查及最终对照实验仍待完成。下文保留 Phase 43 原始基线。

[完整开发规划 · Phase 44–61](docs/DEVELOPMENT_PLAN_PHASE44_60.md) · [首批任务与分工](docs/DEVELOPMENT_PLAN_PHASE44_60.md#首批任务)

**最终验收**　[Phase 61 · 开发完成后的 Rattle 对照实验](docs/PHASE61_RATTLE_EVALUATION.md)。全部开发完成后须用最终候选实测，提交原始数据与报告。

**代码基线** [a86892a](https://github.com/arimamizuki/lanflow/commit/a86892a9eb2f9f68f012ef7f6c7e265fe4249246) · **开发分支** `v2-dev` · **主线** LanFlow → SSA → LLVM → 原生程序

## 目标和验收标准

让 LanFlow 编写的编译器能持续编译自己，并逐步覆盖宿主编译器支持的语言特性。保留可复现的种子和必要的平台接口，逐项减少对 Python 宿主与 C 运行时的依赖。每次迁移都要同时检查三代 IR 一致性、真实程序的输出和退出码、非法输入能否得到明确诊断。发现语义差异时先留下最小复现，再修复并添加回归测试。

## 在自己的 Codex 中接手

### 1. 获取代码并确认版本

首次接手，在准备存放项目的父目录执行以下命令。已有仓库可直接跳至下一段。

```sh
git clone --branch v2-dev https://github.com/arimamizuki/lanflow.git LanFlowCourseProject
cd LanFlowCourseProject
```

已有仓库时，先在仓库根目录运行 `git status -sb` 和 `git fetch origin`。如果本地有改动、分支分叉或不想切换当前版本，可用 `git worktree add -b handoff/phase43 ../LanFlow-Phase43 origin/v2-dev` 创建独立工作目录，后续打开这个新目录。不要用硬重置或清理未跟踪文件的方式同步。若工作区干净且希望更新已有分支，可执行 `git switch v2-dev` 和 `git pull --ff-only origin v2-dev`。

在要交给 Codex 的目录中核对以下信息。最后一条命令退出码为 0 表示当前版本包含本次代码基线，文档提交或后续开发会使 HEAD 更新。

```sh
git status -sb
git log -1 --oneline
git merge-base --is-ancestor a86892a9eb2f9f68f012ef7f6c7e265fe4249246 HEAD
```

### 2. 在 Codex 新建本地会话

在 Codex 中选择打开本地项目，选中包含 `lanflow/` 和 `reports/` 的仓库根目录。新建会话，把下面一段直接发给 Codex。接手不依赖原作者的会话、盘符或本机生成的二进制文件。

> 请接手 LanFlow 自举项目。先读 lanflow/HANDOVER_PHASE43.md 和 lanflow/bootstrap/README.md，检查当前分支、工作区和基线 a86892a。保留已有改动，不修改报告和 v1.0.0 标签。先核对工具链，按文档复验基线，区分环境问题与编译器错误。第一项任务是补验 Linux 直接自举，并对比解释器和直接 LLVM O0、O3 下嵌套 try/catch 与 defer 的行为。若没有 Linux 环境，先做本机差异测试并标明缺项。发现差异时写最小回归并修复，不放宽断言，不回退到 C 或 Python。最后汇报变更文件、实际测试结果和仍有风险的情形，未经我确认先不推送。

### 3. 准备工具链

从仓库根目录进入 `lanflow` 子目录，以下构建与测试命令均在这里执行。不要再进入同名的 Python 包目录。

```sh
cd lanflow
git --version
cmake --version
clang --version
gcc --version
python --version
python -m pytest --version
```

- 直接自举需要 CMake 3.20 以上、C11 编译器及支持不透明指针的 Clang。Windows 推荐 LLVM-MinGW，Linux 可使用 GCC 和 Clang 20。若只有 `clang-20`，在下文显式指定路径。
- Python 专项测试需要 Python 3.10 以上、pytest 和可通过 PATH 找到的 GCC。若缺少 pytest，可在自己的 Python 虚拟环境中运行 `python -m pip install pytest`。自举构建本身不需要 Python。
- 构建会运行本机 TCP 环回测试。若失败，请保留失败步骤、返回码和系统信息，区分网络限制、工具链缺失和程序错误。

## 代码导航

| 从哪里看 | 用途 |
| --- | --- |
| [bootstrap/README.md](bootstrap/README.md) | 自举路线、受支持的特性和限制 |
| [bootstrap/lanflow_front.lf](bootstrap/lanflow_front.lf) | 自举前端、类型与借用检查、直接 SSA 和 LLVM 生成 |
| [bootstrap/selfhost.cmake](bootstrap/selfhost.cmake) | 种子校验、逐代构建、IR 比较、原生测试 |
| [bootstrap/lf_boot.h](bootstrap/lf_boot.h) 和 [llvm_runtime.c](bootstrap/llvm_runtime.c) | 值表示、错误传递、线程和平台接口 |
| [lanflow/interpreter.py](lanflow/interpreter.py) 和 [fastvm.py](lanflow/fastvm.py) | 宿主解释器和快速执行路径 |
| [direct_regressions.lf](bootstrap/direct_regressions.lf) 和 [专项测试](tests/test_selfhost_semantics.py) | 四项修复的回归入口 |
| [历史交接](HANDOVER.md) | 早期设计与实验背景，旧进度和本机路径仅供参考 |


## 当前状态

自举编译器源码在 bootstrap/lanflow_front.lf。seed.c 先构建第一代，后续使用 LanFlow 实现的 SSA → LLVM 后端生成自身的 IR。Clang 负责编译和链接。bootstrap/llvm_runtime.c 与 lf_boot.h 仍提供对象、内存、并发、网络等支持。部分纯标量程序可独立链接。自举固定点不能证明全语言语义一致。

这次保留了现有的 UInt32、嵌套赋值、select、取消、TCP 等实现及相关测试。另修复审查发现的四类差异。

| 场景 | 约定与复测 |
| --- | --- |
| 枚举相等 | 直接后端比较标签和载荷。覆盖相同及不同整数、不同文本。复杂句柄及循环容器未验证。 |
| 异常退出 | 错误传播到最近 catch 或函数出口时，按逆序执行退出范围内的 defer。清理期间暂存原错误。覆盖本地和跨函数传播。 |
| UInt32 | 算术结果按 2 的 32 次方取模，移位次数只取低 5 位。解释器两条执行路径遵循该规则。 |
| Float64 转 Int32 | 向零截断，越界饱和到有符号 32 位边界，NaN 取 0。直接 LLVM 使用 llvm.fptosi.sat.i32.f64。 |

## 复验与预期结果

Windows PowerShell 下先将 LLVM-MinGW 的 bin 目录加入当前终端 PATH，然后运行以下命令。若装有多个 Clang，先确认 `$cc` 是要使用的 LLVM-MinGW 编译器。

```powershell
$cc = (Get-Command clang -CommandType Application).Source
cmake "-DCC=$cc" "-DLL_CLANG=$cc" -DDIRECT_LLVM=ON -P bootstrap/selfhost.cmake
Get-FileHash build/selfhost/stage2.ll,build/selfhost/stage3.ll,build/selfhost/reproduced.ll
```

Linux 下可按以下步骤复验。若仅安装了带版本号的 Clang，将 `command -v clang` 换为 `command -v clang-20`。

```sh
cmake -DCC=gcc -DLL_CLANG="$(command -v clang)" -DDIRECT_LLVM=ON -P bootstrap/selfhost.cmake
sha256sum build/selfhost/stage2.ll build/selfhost/stage3.ll build/selfhost/reproduced.ll
```

两个系统均运行以下专项测试。

```sh
python -m pytest -q tests/test_selfhost_semantics.py tests/test_phase43_selfhost.py tests/test_integer_divrem.py
```

构建成功时应看到 `Fixed point (ll)`、`LanFlow direct SSA to LLVM verified at O0 and O3` 和 `Verified compiler`。产物为 `build/selfhost/lanflow-front`，Windows 下带 `.exe`。比较同一轮构建的三份哈希，不要求不同系统或不同提交的哈希相同。若构建失败，先看首个错误，不要用旧产物作为本轮通过的证据。

| 验证项 | Windows 结果 | 验证范围 |
| --- | --- | --- |
| 三代 IR 与原生执行 | 三份 SHA-256 一致，O0、O3 通过 | 在基线的干净本地克隆复验，含回归程序打印 42、退出码 0 |
| Python 专项测试 | 9/9 通过 | 干净本地克隆复验，涵盖语义、嵌套写入和整数除余 |
| 代码生成用例 | 45/45 通过 | 前次 Windows 验证，输入见 [codegen_cases.json](bootstrap/codegen_cases.json) |
| 仓库示例 | 14/14 通过 | 前次 Windows 验证，预期见 [backend_matrix.py](benchmarks/backend_matrix.py) 中的 EXAMPLES |

后两组单独用 stage3 对每份源码执行 `--emit-llvm`，再用 Clang -O2 链接 `build/selfhost/llvm_runtime.o`，分别核对退出码和标准输出。上面的 CMake 和 pytest 命令不会自动重跑这两组。部分示例预期返回非零值。

## 已知限制、未验证事项与下一步

自举直接后端尚未完整覆盖 UInt8、UInt16、UInt64、外部 C 调用、Python 互操作和异步接口方法。当前构建用 UInt64 检查不支持的输入能否明确报错。后续实现该类型时需同步替换负例，保留拒绝非法输入的检查。


1. 在 Linux 重做直接自举和原生测试，补跑全量测试。检查清理代码再次抛错、嵌套处理器、复杂枚举载荷和无缓冲通道竞争。
2. 继续核对宿主其他后端与自举 C11 路径的边界行为。不要从直接 LLVM 的测试结果推断所有后端都一致。
3. 对照 bootstrap/README.md 处理其他整数宽度、外部调用等缺口，区分必要的平台接口和可迁入 LanFlow 的运行时逻辑。

报告与演示材料沿用本地已有版本，未根据本轮修复重新生成。历史基准结果未重跑。
