# 引导链、脱离宿主和回退

## Phase 54　独立复验

[复验脚本](../bootstrap/reproduce.cmake)使用旧版源码、当前源码和新的输出目录。先从 Git 取出 `0399d91` 的 bootstrap 子树。以下命令从仓库根目录执行。BASELINE 指向旧版 bootstrap 本身，REVISION 使用当前干净检出的完整提交。脚本校验旧编译器、种子、运行时和构建脚本的固定摘要。

```sh
set -eu
root="$(mktemp -d)"
mkdir "$root/base"
git archive 0399d915b991791b3665afd7bcc97b6293d67253:lanflow/bootstrap | tar -xf - -C "$root/base"
rev="$(git rev-parse HEAD)"
cd lanflow
cmake -DCC=gcc "-DLL_CLANG=$(command -v clang)" "-DBASELINE=$root/base" "-DREVISION=$rev" "-DOUT=$root/chain" -P bootstrap/reproduce.cmake
```

Windows 在仓库根目录用 PowerShell 执行。将 LLVM-MinGW 放在 PATH 前部。使用干净目录避免复用上一次输出。

```powershell
$root = Join-Path $env:TEMP ("lf-trial-" + [Guid]::NewGuid().ToString("N"))
New-Item -ItemType Directory -Path "$root/base" | Out-Null
git archive --output="$root/base.tar" 0399d915b991791b3665afd7bcc97b6293d67253:lanflow/bootstrap
tar -xf "$root/base.tar" -C "$root/base"
$rev = git rev-parse HEAD
$cc = (Get-Command clang.exe).Source
Set-Location lanflow
cmake "-DCC=$cc" "-DLL_CLANG=$cc" "-DBASELINE=$root/base" "-DREVISION=$rev" "-DOUT=$root/chain" -P bootstrap/reproduce.cmake
```

| 构建目录 | 起点和验证 |
| --- | --- |
| previous | 基线自带的 C 源码种子。重新生成旧版编译器和旧运行时。 |
| cold | 当前仓库固定的 C 源码种子。仅 stage0 使用合并后的单文件。 |
| upgrade | previous 目录内的编译器直接生成新版第一代 LLVM IR，链接旧运行时。新版编译器开始使用实际模块，并重新生成标准库和平台运行时。 |
| trial | 从 cold 和 upgrade 的第三代各生成一份候选 C 源码。逐字节相同才继续，先验证错误摘要会被拒绝，再用候选源码独立重建。 |

后三条路径分别构建并执行仓库外工程。每条路径对比第二代、第三代和再次重建的 IR，再在路径之间逐文件比较三份编译器 IR、两份标准库、验证器和驱动。实际命令在各路径的 .log 文件中，`manifest.txt` 记录工具版本、来源提交、源码和二进制摘要。机器码的时间戳、调试路径及平台格式都可能不同。

复验点 `23f9b5c`。双端各 44 个源文件和 119 个构建产物通过[事后核对](../bootstrap/audit_reproduction.py)。[摘要表](matrix/bootstrap-23f9b5c.csv)同时保留原始值及 LF 规范化后的对比。Windows 在构建进程的 PATH 中排除 Python，主机仍安装了 Python。Linux 用无网络的 Alpine 测试虚拟机，在单独的 chroot 中提供 CMake 3.31.7、GCC 14.2.0、Clang 20.1.8 和依赖库，排除 Python 解释器、头文件和运行库。Windows 使用 CMake 3.31.10 和 LLVM-MinGW Clang 23.1.8。Phase 54 原始文件位于 `build/phase54/{windows-x86_64,linux-x86_64}/23f9b5c/chain/`。Linux 的完整归档和摘要也在其父目录。

## Phase 55　用驱动重建下一代

```sh
cmake "-DBUILD=$root/chain/cold" "-DWORK=$root/driver-proof" "-DLL_CLANG=$(command -v clang)" -P bootstrap/check_native.cmake
```

[脚本](../bootstrap/check_native.cmake)从首个可用驱动出发，连续两次在新目录生成标准库、验证器、编译器和驱动。每次都编译新的平台层，并通过 `--runtime` 明确指定新对象。驱动自身的系统调用接口通过 `--c-src` 链接。对比每代五个模块与首次构建的 IR，然后用第二代运行并发、数值、文件、异常、网络和仓库外项目，检查无效程序的位置及原因，模拟缺失 Clang，检查失败路径没有留下 IR 或可执行文件。可添加 `-DREQUIRE_PURE_PATH=ON` 检查本次进程的工具搜索路径。

首轮 `305eeb1` 之后，通过主动阻塞读取和监听发现 Windows 跨线程关闭可能使任务永久等待。该轮仅作为故障前记录。修复 `98718f4` 给已登记的 Windows 套接字启用非阻塞模式，用有界等待和受锁保护的关闭标记中断等待。正在使用的原生句柄仍由最后一个持有者释放。底层探针确认引用计数上升后再关闭，直接后端另用异步用例验证。

修复后两端各审计了 47 份源码与 122 份产物，跨平台对照的 [10 份文件](matrix/bootstrap-98718f4.csv)均在 LF 换行下相同。每端外部工程的冷、热构建通过。原始记录在 `build/phase55/{windows-x86_64,linux-x86_64}/98718f4/`。Windows 的 `chain`、`driver` 对应 Linux 的 `chain55b`、`driver55b`。清单和驱动日志列出构建命令，未采集全机进程跟踪。环境隔离沿用 Phase 54，Windows 没有验证整机卸载 Python 的情况。

固定点和程序输出已覆盖本次矩阵，未验证的语言组合仍见[进度记录](SELFHOST_PROGRESS.md)。保留原默认编译器和仓库种子。独立复核请同时检查阻塞关闭回归、升级路径和候选种子的来源。

## 预览后重新引导

改动自举检查器后，以 `c1397ff73f01b0dd45c79580a6045a162239c2d6` 重跑上述流程。Windows 只在核心构建进程的 PATH 中提供 LLVM-MinGW 23.1.8、CMake 3.31.10 和 System32。引导和驱动脚本均在独立检出执行，宿主上的 Python 只用于测试和外层资源限制。

Windows 的三条路径分别产出了相同的 7 个 IR 文件。每一条路径的 stage2、stage3、reproduced 均为 `5e29f36ffe355645d2ccf46493f95171e48b2aafc118ee6851a746335c6dd570`。候选 C 源码将换行统一成 LF 后的 SHA-256 为 `ace417c9bda9361ca3c8ef99a671bd6369edfdcaa2880c61b7740265147bc68c`，注入错误摘要会收到 `Unexpected trial seed`。校验后未安装候选。

两代驱动分别重建 5 个模块，链接独立 C 探针并执行整数记录和 Bytes 两组 O0、O3 调用。外部工程冷、热构建一致。可在 `build/m2/windows-x86_64/c1397ff/` 查阅 `tools.log`、`repro/manifest.txt`、`repro/reject.log`、`offline.log` 和 `driver/transcript.log`。第一次尝试在构建旧版本时因系统可用内存低而中断，保留为 `c1397ff-stop1/`，没有复用它的产物。

## 评审和恢复

- 脚本只在本地生成候选。生成的一致性不能替代独立评审。下一位维护者应在另一干净检出重跑、逐条复查清单和错误摘要负例，再核对编译器实际输出。不可通过更换校验值来放行意外的来源。
- 回退时新建输出目录，使用 [selfhost.cmake](../bootstrap/selfhost.cmake) 的原始入口，省略 PREVIOUS_BUILD、TRIAL_SEED 和 TRIAL_SHA256。需要旧版本时使用经校验的 previous 源码独立构建，避免混用不同版本的运行时对象。
- 原有 Python 宿主和 C11 引导命令保持可用，日常驱动单独命名为 lanflow-native。默认入口、种子和发布标签不变。平台源码、Clang 和系统链接器仍是必需依赖。完整语言、长期运行和正式发布分别验收。
