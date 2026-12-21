# 自举开发进度与交接

开发分支为 `v2-dev`。当前起点为 `0399d915b991791b3665afd7bcc97b6293d67253`，包含 Phase 43 代码基线 `a86892a` 及两份规划。以下均为本地验证，未推送。当前编译器仍属于自举子集。种子、默认后端、历史报告和发布标签保持原样。

**当前交接**　代码与打包工具固定在 `09425d833a38e0c4303af44fb9298d6b692e2e7c`。[本轮复验](#当前提交的定向复验)按改动范围取样，保留[所有权与 C 互操作](OWNERSHIP_ABI_FOLLOWUP.md)、[运行时第四批](RUNTIME_PHASE52.md)及[阶段边界](#阶段边界)。`1241ede` 的 741 项全量结果只适用于该旧版。历史预览包和原始结果均保留。

## Phase 44　双平台复验

构建入口为 `bootstrap/selfhost.cmake`。在仓库的 `lanflow/` 子目录中运行。Windows 使用独立 LLVM-MinGW 工具链，将下方编译器参数改为 `-DCC=clang -DLL_CLANG=clang`，可执行文件名加 `.exe`。Python 仅参与测试。Python 3.10 环境需安装项目声明的 tomli。

```sh
git status -sb
git rev-parse HEAD
cmake -DCC=gcc -DLL_CLANG="$(command -v clang)" -DDIRECT_LLVM=ON -DOUT=build/selfhost -P bootstrap/selfhost.cmake
sha256sum build/selfhost/stage2.ll build/selfhost/stage3.ll build/selfhost/reproduced.ll
python -m pytest -q tests/test_selfhost_semantics.py tests/test_phase43_selfhost.py tests/test_integer_divrem.py
python -m pytest -q tests/test_check_direct.py
python -m bootstrap.check_direct --compiler build/selfhost/stage3 --runtime build/selfhost/llvm_runtime.o --clang clang --opt 0 3 --jobs 2 --timeout 45 --output build/proof/direct.json
python -m pytest -q -ra
```

直接测试工具从 `bootstrap/codegen_cases.json` 和 `benchmarks/backend_matrix.py` 读取预期。仅运行可信代码。每例独立临时目录，示例保留相对导入。按实际内容识别直接 IR，提供 `--verifier /path/to/opt` 可显式运行 LLVM 验证器。缺失验证器标记为 `unavailable`。生成、验证、链接任一步失败时后续步骤标记为 `not_run`，不运行旧文件。每例的 stdout 仅统一 CRLF，严格比对末尾换行、退出码和空 stderr。原始结果留在本机构建目录，包含工具与临时路径，不随源码上传。

| 环境 | 基线实测 | 证据 |
| --- | --- | --- |
| Windows 10 x86-64，CMake 3.31.10，LLVM-MinGW Clang 23.1.8，GCC 8.1，Python 3.10.6 | 三份 IR 一致，原生 O0、O3 和专项 9 项通过。45 个生成用例和 14 个示例共 118 次通过。无独立 opt | `build/phase44/0399d91/windows-x86_64/` |
| Alpine Linux 3.22.8 x86-64，CMake 3.31.7，GCC 14.2，Clang 20.1.8，Python 3.12.16 | 独立 Hyper-V 客体，离线安装工具，在客体本地文件系统从 Git bundle 克隆。固定点、原生 O0/O3、专项 9 项、59 例 opt 验证和 118 次原生运行通过 | `build/phase44/0399d91/linux-x86_64/` |

Linux 的三份 IR 摘要均为 `e316463901ee0c9038a0cd368c4679119b522a50f96b6732e2fedd0d6607265d`。客体使用 3 个虚拟处理器和 3 GiB 固定内存。这里验证了 Linux 构建，未执行 Phase 61 递归启动实验。

Windows 三份 IR 的 SHA-256 均为 `3c81607cfc49e82fda4b3ad5edda0b542c70119db5d3f05dccb9d1408286a6fb`。本次故意把算术用例的预期改为错误文本，实际打印 34，工具退出 1。缩短生成超时后，工具退出 1，记录 timeout，未运行二进制。单独测试覆盖上述故障路径和非零期望退出码，6 项通过。

Windows 全量基线发现工具链测试无法读取项目清单。Python 3.10 没有内置 tomllib，已为该版本声明 tomli 并测试原失败用例。新工作流在合并检查中运行短测，在周期任务或手动执行时运行完整矩阵和全量测试。尚未在远端运行。

**原始故障和复验**　Windows 初次全量 374 通过、2 失败、4 跳过，Linux 371 通过、5 失败、4 跳过。Linux 有 4 项来自 Python 互操作测试缺少开发头，安装匹配的 python3-dev 后通过。两端旧的前端测试还暴露出大文件自解析超时，以及把含导入的文件复制成独立字符串导致模块无法解析。自举扫描器改用一次构造的字节视图，语义对照保留相邻模块并按文件加载。没有调高原有超时。复测两端各 382 通过、4 跳过。Windows 记录在 `pytest-updated.log`，Linux 在 `pytest-next.log`。对应提交为 `d07bbaf`、`2ef4704`、`bd7ec67`。

## Phase 45–46　七条路径和高风险组合

当前约定和用例索引见[语义说明](SEMANTICS_PHASE45.md)。以 `bd79271` 为里程碑复验点。两端 89 行 CSV 逐格一致，见[实测明细](matrix/phase46-bd79271.csv)。每项状态按实际测到的行为填入。比较程序保留非零返回码，防止包含拒绝的矩阵被误读成全部通过。

| 路径 | 通过 | 明确拒绝 | 错值、崩溃、超时或链接失败 |
| --- | ---: | ---: | ---: |
| 解释器 | 89 | 0 | 0 |
| 强制 FastVM | 39 | 50 | 0 |
| 宿主 C11 | 68 | 21 | 0 |
| 宿主 SSA→C11 | 68 | 21 | 0 |
| 宿主 SSA→LLVM | 68 | 21 | 0 |
| 自举 C11 | 72 | 17 | 0 |
| 自举直接 LLVM O0 | 89 | 0 | 0 |
| 自举直接 LLVM O3 | 89 | 0 | 0 |

Windows 三份 IR 的 SHA-256 为 `1de14bb2cf0de7fd52938b90fdbf913e62a797045c1e88ebb7b98f8eb9513e98`，Linux 为 `6baeca08d9f086b2fca4b247ef374d524c926679eed47ac77b355fce56941884`。每端分别通过 63 项专项和 26 个拒绝诊断。Linux 全量 430 通过、4 跳过。之前 `bdf5ca9` 两端全量均为 411 通过、4 跳过。跳过项依赖 Zig 或 Wasmtime。所有结果按对应提交记录。新源码不继承旧版本的通过数。

### 复现与修复

1. 原先的八组比较中，`cleanup_throws` 多打印 1，`outer_cleanup_on_return` 多打印 inner，`cleanup_replaces` 与 `nested_result` 缺少错误前缀。两个优化级别均可重现。详见 Windows 基线的 `comparison-before.txt` 和 `edges-before.txt`。后续还发现问号传播漏清理、同作用域多执行、嵌套清理相互覆盖。自举前端按作用域连接清理项，保存注册时的变量、处理器和循环目标。运行时按静态类型区分 err 与 none。提交 `55eb9ba`、`da518a3`、`5a541bd`。
2. 通道容量为零时解释器原先拒绝，原生轮询看不到待交付的值。现在发送者必须等待接收确认。两个发送者各发 32 个值，允许任意交错。程序分别报告超时、重复、乱序、计数错、关闭错和取消错。通过记录含 30 次解释器、30 次直接 O0、30 次直接 O3。Windows 记录在 `build/phase46/windows-x86_64/verified/rendezvous.json`，Linux 在 `build/phase46/linux-x86_64/m1/m1-stress.json`。提交 `ef3bc2e`、`bd79271`。
3. 宿主的 UInt32 有符号运算、移位、打印和 SSA 常量替换，Map 借用跨扩容失效，嵌套字段、文本分割拼接以及带载荷枚举比较均补了原生编译回归。解释器浮点输出与原生 %g 对齐。提交 `26d2525`、`10d98cd`、`f82a075`、`20bae9b`、`f26ee98`。
4. 失败的消费者曾让上游永久阻塞，上游错误也可能被后续成功任务覆盖。现在在出错时关闭内部边，等待任务后保留原始错误。自举 C11 对尚未实现的管道调用明确拒绝，避免产生引用未声明符号的 C。另修复了 FastVM 在已关闭 Int32 通道返回空值、宿主 LLVM 借用 Text 时错误解引用、宿主通道取消和零容量发送。提交 `8357e8c`、`a9a5372`、`bd79271`。
5. 共享引用被局部闭包捕获后，借用持续到闭包最后一次使用。五个原先被错误接受的写入、闭包逃逸及跨线程捕获用例现在有明确诊断。提交 `15f1d9b`、`5221e64`、`bdf5ca9`。仍需完善可重借用、嵌套模式绑定和跨线程生命周期。

在上述构建目录运行，Windows 为编译器文件名补上 `.exe`。不指定 `--modes` 将运行全部路径。新增阶段会增加默认输入数量，历史数字须在对应提交复验。

```sh
python -m bootstrap.check_rejections --compiler build/selfhost/stage3 --output build/proof/negative.json
python -m bootstrap.check_rendezvous --build build/selfhost --runs 30 --output build/proof/stress.json
python -m bootstrap.semantic_matrix --compiler build/selfhost/stage3 --runtime build/selfhost/llvm_runtime.o --jobs 3 --timeout 40 --output build/proof/semantics
python -m bootstrap.semantic_matrix --compiler build/selfhost/stage3 --runtime build/selfhost/llvm_runtime.o --edges-only --modes interpreter direct --jobs 3 --output build/proof/edges
```

完整日志保留在 `build/phase46/{windows-x86_64,linux-x86_64}/`。其中 `verified` 对应 `bdf5ca9`，`m1` 对应 `bd79271`。Linux 文件通过离线虚拟机串口取回并校验 SHA-256。表格只含用例和结果，不含机器路径。

## Phase 47　整数与数据布局

提交 `205f751`、`fef250b`、`663d591` 和 `c815432` 依次增加测试、窄整数和完整 UInt64。以同一组工具链在双平台干净克隆实测。Windows 三份 IR 的 SHA-256 均为 `0afa9b7eb8550c595c2bbc7f690a4a0e91c9642c59271911dd368483b7301404`，Linux 为 `28a4e0bdb96b22a9d3f29e624d0c6eea1b35ee984930a778b393a56ab7a4990f`，后者另通过 opt 验证。

- [新增用例](../bootstrap/width_cases.py)覆盖四种无符号宽度。每个宽度五种程序覆盖动态赋值、回绕、最高位和超宽移位、函数泛型、容器键、跨模块导入。每个平台的 20 行在 8 列全部通过。UInt64 键 1 和 4294967297 必须共存。比较完整十进制输出，避免进程状态截断。
- [109 行矩阵](matrix/phase47-c815432.csv)按 CSV 单元格验证两端相同。解释器与直接 O0、O3 各通过 109。强制 FastVM 通过 59、明确拒绝 50。宿主三条原生路径各通过 88、明确拒绝 21。自举 C11 通过 93、明确拒绝 16。完整命令因拒绝项返回 1，无错值、崩溃、超时或链接失败。
- 每端分别通过 91 项专项、42 个精确诊断、118 次基础运行、58 次边界运行、90 次通道压力，以及 16 次直接后端除零或取余陷阱。最后一项只验证 x86-64 上的实际非法指令退出。未验证其他端序、架构或第三方 C 的布局兼容性。
- 两端全量初测各 457 通过、1 失败、4 跳过。`bootstrap/check_codegen.py` 仍期待合法 UInt64 被拒绝。提交 `c279aec` 增加最大值及回绕的 C11 实际运行，将反例改成超过最大值的字面量。重新克隆构建后两端摘要与上面相同，各 **458 通过、4 跳过**。跳过项需要 Zig 或 Wasmtime。原始记录在 `build/phase47/{windows-x86_64,linux-x86_64}/{c815432,c279aec}/`。

在 Phase 44 构建之后追加执行。完整矩阵、压力、反例和全量重跑命令见上节。

```sh
python -m bootstrap.semantic_matrix --compiler build/selfhost/stage3 --runtime build/selfhost/llvm_runtime.o --widths-only --jobs 2 --output build/proof/widths
python -m bootstrap.check_integer_traps --compiler build/selfhost/stage3 --runtime build/selfhost/llvm_runtime.o --output build/proof/traps.json
```

## Phase 48　泛型、接口、闭包和异步方法

先后在 `9a6a0bb` 和 `04b590a` 提交回归用例。实现和修复在 `55c0563`、`c5a7063`。双端干净检出 `c5a7063`，三份 IR 分别在本机一致。Windows 的 SHA-256 为 `c7da7325660a95204d1ceaead30994e110526eab57ddb21f1de6cdc7bd883635`，Linux 为 `b32f12d122e9e95bd81cdd4d5a6c75860a598b3cff2d738b82e706f1eaca2c7b`。Linux 额外运行 opt。每端 506 项通过、4 项因缺少 Zig 或 Wasmtime 跳过。专项 139 项、50 个拒绝诊断、16 个陷阱、118 次基础运行、76 次边界运行以及 90 次通道压力均通过。

[118 行矩阵](matrix/phase48-c5a7063.csv)两端一致。解释器及直接 LLVM O0、O3 各 118 通过。强制 FastVM 通过 61、拒绝 57。三条宿主原生路径各通过 96、拒绝 22。自举 C11 通过 98、拒绝 20。未见其他失败类别。自举 C11 对具名异步函数仍拒绝，宿主原生路径对 try 内等待失败的任务仍拒绝。原始日志保存在 `build/phase48/{windows-x86_64,linux-x86_64}/c5a7063/`。Windows 的 `dev/` 有修复前的小矩阵。

1. 旧宿主把类型名直接用下划线拼接作缓存键，导致 `(A_B,C)` 和 `(A,B_C)` 串用。现在以函数和结构化类型元组为键，分配不重名的符号。工作队列先登记再生成，递归复用现有实例。连续创建超过 32 层新实例会给出诊断。宿主按文件绝对路径去重，菱形导入只加载一次。不同文件导出同名函数在当前平坦命名空间内拒绝。模块可见性还需 Phase 51 专项。
2. 接口与实现须同时声明 async 或同时同步。接收者先于显式实参求值一次。原先宿主 SSA 实测先打印 2 再打印 1，已按规则校正。直接 LLVM 把接收者放在任务参数的第一格。解释器在创建闭包或启动任务时复制值和记录，通道等句柄指向同一对象。两个任务等待同一 Future 的并发场景另列入 Phase 49。
3. `?` 遇到错误时将 Result 交付给等待者。修复了宿主 C 任务在 void 函数里返回值、宿主 LLVM 拒绝异步 Result 传播的问题。直接传局部引用、引用参数或持有局部借用的闭包给异步调用均拒绝。容器深处的间接引用和任意外部句柄仍需查验。

复现时执行 Phase 44、46、47 的命令，并加入 `python -m pytest -q tests/test_specialization.py tests/test_host_matrix.py tests/test_check_rejections.py`。每个阶段的原始测试结果以该提交为准。

## Phase 49　所有权、任务和资源

回归与修复为 `9821be7`、`eecee4e`、`ee25525`、`c64cfd8`、`5f76b5f` 和 `b2e47f3`。从 `b2e47f3` 干净检出。三份 IR 的本机摘要分别为 Windows `ef7ff727bd9bb475880cc794f78ad6a2712d6e5069b193d0e398114e5bc2f28b` 和 Linux `66e69934ad0dfd21816de0f1e19850a1e2354037f32eb2144a407e35153202dc`。每端 520 通过、4 跳过，专项 153 通过、66 个精确诊断、118 次基础运行、100 次边界运行、16 个陷阱、90 次通道压力通过。跳过项仍需 Zig 或 Wasmtime。

[130 行对照](matrix/phase49-b2e47f3.csv)两端逐格相同。解释器、直接 O0 和 O3 均 130 通过。FastVM 65 通过、65 拒绝。宿主 C11 与 SSA→C11 各 108 通过、22 拒绝，宿主 LLVM 106 通过、24 拒绝，自举 C11 110 通过、20 拒绝。宿主 LLVM 在这个版本拒绝 TCP，过去会输出错误的 IR。原始记录位于 `build/phase49/{windows-x86_64,linux-x86_64}/b2e47f3/`。

- 分支内必须保留外部后续使用的借用。if 两侧都替换引用时释放原目标。循环体要计入下一次迭代，defer 内的使用要延续到清理。送入通道的记录字段移动后，兄弟字段仍可读，整个记录需补回缺失字段后才能复制。重借用期间限制父引用，最后一次使用后允许恢复。按值参数的地址不能从函数返回。见[合法程序](../tests/test_ownership_flow.py)和[拒绝用例](../bootstrap/semantic_rejections.json)。
- 文件函数在调用内打开并关闭。创建者负责关闭通道、结束套接字、成对加锁和解锁。取消令牌只能唤醒支持取消的等待。套接字采用递增句柄，关闭后立即失效，在途操作保留描述符。进程清理时运行时回收剩余套接字。首次等待者回收线程，其余等待者取得同一结果或错误。未被等待的任务在程序退出时统一等待。通道、互斥对象、结果和错误的存储仍由本次调用的内存池拥有。

### 资源探针

运行 `python -m bootstrap.check_resources --cc clang --output build/proof/resources.json`。该程序单独编译 [C 探针](../bootstrap/runtime_resources.c)，直接调用自举运行时，使用临时目录和本机回环地址。预热 4 轮，再执行 256 轮，额外保留一个 Future，交替检查成功与失败、重复等待、文件、监听器、取消和互斥操作。对照为 `ee25525`，Windows 日志在 `dev/resources-before.json`，Linux 在 `b2e47f3/pre49.json`。下表取 O3 第 256 轮尚未执行退出清理时的实测值，箭头指向修复后。两端 O0 也通过相同检查。

| 环境 | 仍登记的任务 | 句柄或文件描述符 | 内存池块 | 驻留字节 |
| --- | ---: | ---: | ---: | ---: |
| Windows | 257 → 0 | 313 → 56 | 263 → 3 | 21209088 → 4091904 |
| Linux | 257 → 0 | 3 → 3 | 263 → 3 | 4558848 → 765952 |

线程退出时只移交尚未分配的块尾。修复后两端第 256 轮实际已分配 87488 字节，最终显式释放后剩余 0 块。驻留量为单次快照，描述符数不反映 pthread 内部存储。尚未证明长期内存有界。任意深度的字段移动、循环内改绑的固定点、并发关闭阻塞 accept 和跨容器借用仍需专项验证。上述限制继续阻止完整所有权验收。

## Phase 50　外部接口及标准库

复验点为 `500d6d8d72dc3bad70505f6c2f65fb6feec6e37d`。原始记录在 `build/phase50/{windows-x86_64,linux-x86_64}/500d6d8/`。两端分别从干净克隆经过种子构建，stage2、stage3 和 reproduced 的 IR 在各自平台逐字节相同。Windows 的 SHA-256 为 `89ee031203f8bdc9c1d2f6f77241cd1bdaaefc26a2cd1c0184fd29431979fd67`，Linux 为 `90c120cdba7688a207eef624bb0b05ec24b8cd5dca5ee7bcffcd29d1947869d8`。Linux 额外执行 opt 验证，Windows 无独立 opt。

各平台全量 pytest 574 项通过、4 项跳过，缺少 Zig 或 Wasmtime。207 项专项、66 个精确诊断、16 个除法陷阱、90 次通道交接、两档资源探针均通过。59 个原始用例和 57 个边界用例分别在 O0 和 O3 实际链接运行。[137 行矩阵](matrix/phase50-500d6d8.csv)两端逐格一致，包含额外位宽用例。

| 路径 | 通过 | 明确拒绝 |
| --- | ---: | ---: |
| 解释器、直接 LLVM O0、直接 LLVM O3 各自 | 137 | 0 |
| 强制 FastVM | 72 | 65 |
| 宿主 C、宿主 SSA 转 C、宿主 LLVM 各自 | 115 | 22 |
| 自举 C | 117 | 20 |

完整矩阵保留退出码 1。拒绝项没有回退，无错值、超时、崩溃或链接失败。复验直接 C 接口时，以下命令从项目的 `lanflow/` 子目录运行，Windows 加上可执行文件后缀。

```sh
python -m bootstrap.check_ffi --compiler build/selfhost/stage3 --runtime build/selfhost/llvm_runtime.o --cc gcc --clang clang --output build/proof/ffi.json
```

- [独立 C 翻译单元](../bootstrap/ffi_probe.c)与 [标量](../bootstrap/ffi_scalars.lf)、[文本](../bootstrap/ffi_text.lf)分别编译后再链接。最初 4 次运行全失败，5 个负例仅 2 个命中。现在 Windows Clang 和 GCC、Linux GCC 三组分别通过 4 次运行与 5 个诊断。直接后端支持固定签名的 Int32、UInt8/16/32/64、Float64、Bool、Unit 返回和 Text。Text 入参是调用期内只读借用的 NUL 结尾 UTF-8。返回指针由 C 方拥有，须在复制完成前保持有效。返回空指针与非法编码进入 catch。重用静态缓冲区不改变先前的返回值。
- 自举直接后端仍拒绝按值记录、数组、Char、PyValue 和冲突的 C 符号。尚无跨平台结构体 ABI、原始 Bytes 缓冲区协议、回调导出或非 x86-64 验证。CMake 核心命令没有引入 Python 头文件或动态库。可选互操作的独立发布包及无 Python 环境的完整构建还待验收。
- [宿主 LLVM 适配](../lanflow/llvm_io.py)使用标量和输出指针跨 C 边界，在 IR 内构造 Result、Option 和 Bytes。Windows 使用独占监听，已占用的端口会返回失败。测试覆盖失效句柄、短读、EOF、空写、无效编码、文件能力、环境变量缺失与单调时钟。文件检查发现 Python 异常、换行翻译、C 路径接受损坏文本和 LLVM 缺少 text_byte_at，已分别修复。二进制样本带前缀以避开 Windows 的 NUL 设备名。输入包括代理项编码、嵌入零字节和 CRLF。尚未强制触发内核部分写入。宿主 LLVM 输入缓冲区暂保留到进程退出。

## Phase 51　模块与诊断

[模块专项](../bootstrap/check_modules.py)最初 9 项中 8 项通过，错误只报告类型。加入 `--locations` 后验证了入口、依赖、相邻模块和重复函数的错误位置。保留无开关时的诊断和 AST。Windows 的 12 项检查通过，两个不同目录和两种定位设置产生相同 IR。相对导入以当前文件所在目录为根，完成的模块只合并一次，循环依赖报错。只看得到已导入的传递依赖，声明仍在平坦命名空间内，尚无模块私有性或别名隔离。

### 编译器源码导航与引导

[命令入口](../bootstrap/lanflow_front.lf)导入九个模块。按以下顺序每次移动一个模块，每次在 Windows 进行种子冷构建、三代固定点、O0/O3 示例、12 项模块测试，并由拆分前的 `5db6492` 编译器生成新源码的 IR。每一步升级路径与冷构建结果逐字节一致。具体日志在 `build/phase51/windows-x86_64/dev/<模块名>/`。调整声明顺序会改变函数编号，不同源码版本之间没有要求相同的摘要。

| 源码 | 拆分提交 | 职责 |
| --- | --- | --- |
| [lexer](../bootstrap/frontend/lexer.lf) | `72681c7` | 字节扫描和词法状态 |
| [parser](../bootstrap/frontend/parser.lf) | `14de8fa` | 表达式、语句、声明与源位置 |
| [checker](../bootstrap/frontend/checker.lf) | `19ed563` | 类型、作用域、移动、效果与调用关系 |
| [borrow](../bootstrap/frontend/borrow.lf) | `3487fba` | 访问冲突、借用与逃逸 |
| [specialize](../bootstrap/frontend/specialize.lf) | `27a3493` | 实例队列和类型替换 |
| [c_backend](../bootstrap/frontend/c_backend.lf) | `2f0bf22` | 引导和兼容 C 路径 |
| [modules](../bootstrap/frontend/modules.lf) | `14d6489` | 相对路径、传递导入与位置映射 |
| [ssa](../bootstrap/frontend/ssa.lf) | `11af68c` | 控制流、变量定义与 phi 补全 |
| [llvm](../bootstrap/frontend/llvm.lf) | `9055430` | 直接 LLVM 生成与接口 |

[旧种子](../bootstrap/seed.c)只支持单个输入文件。[CMake](../bootstrap/selfhost.cmake)仅为 stage0 按入口导入顺序生成 `stage0-input.lf`，拒绝重复或无法确定顺序的依赖。后续编译器直接从实际模块构建。种子和校验摘要未变。此处只复验了本批源码的引导兼容性。Phase 54 仍需独立演练和复核候选种子。

### 独立 SSA 检查器

[verify_ssa.lf](../bootstrap/verify_ssa.lf)由 stage1 生成，stage3 复验。检查直接后端输出的函数签名、控制流、终结指令、定义先后、支配关系、phi 前驱、操作数和调用类型。phi 操作数按前驱末尾的使用点处理。首次全矩阵误拒绝了两个 UInt64 十六进制常量，补充合法和非法常量、谓词及转换检查。检查器限于当前直接后端产生的指令形式，对手写的 private LLVM 函数只检查接口。它不负责通用 LLVM 语法验证。SSA 错误目前定位到 IR 行，`--locations` 则保留源程序的部分类型、借用和生成错误位置。

```sh
python -m bootstrap.check_modules --compiler build/selfhost/stage3 --runtime build/selfhost/llvm_runtime.o --output build/proof/modules.json
python -m bootstrap.check_ssa --verifier build/selfhost/verify-ssa --output build/proof/verify.json
python -m bootstrap.semantic_matrix --compiler build/selfhost/stage3 --runtime build/selfhost/llvm_runtime.o --ssa-verifier build/selfhost/verify-ssa --jobs 2 --timeout 45 --output build/proof/semantics
```

复验点 `1b66e2c`。Windows 与 Linux 各 575 项通过、4 项跳过，缺少 Zig 或 Wasmtime。208 项专项、12 项模块、33 项 SSA、66 个精确拒绝、16 个除法陷阱、90 次通道交接、资源和 C 接口探针均通过。[137 行矩阵](matrix/phase51-1b66e2c.csv)与上一阶段逐项状态相同，包含显式拒绝，整体退出码为 1。两端直接路径的 137 份 IR 均通过新检查器，Linux 还通过独立 opt。日志位于 `build/phase51/{windows-x86_64,linux-x86_64}/1b66e2c/`。

### 低内存复验

Linux 首次并发运行构建和全量 pytest 时，临时检出占用了内存文件系统。内核终止 stage2，见 `oom51.log` 和 `failed51.log`。清理已归档的临时副本并顺序运行后通过。进一步检查发现解析器把导入文件单独解析后，又将所有源码拼接并再次解析。`eac2b89` 改为单次解析，在首次访问时分配互不重叠的行号范围，按依赖顺序合并声明。新加载器在两端完成自举和 12 项模块验证。Windows 额外通过 9 份模块 AST、391 项类型和 314 项借用对照。

以下为新旧 stage3 分别编译同一个干净检出 `1b66e2c` 的三次测量。各平台六次生成 IR 均与原始固定点相同。Windows 读取进程峰值工作集，Linux 使用 `/usr/bin/time -v`。两者不作跨系统绝对值比较。Windows 输出在 `dev/rss-before-merge.log` 和 `dev/rss-merged3.log`，Linux 见 `m51.log`。

| 环境和单位 | 原加载器 | 单次解析 |
| --- | --- | --- |
| Windows，字节 | 1138896896、1138896896、1138896896 | 668053504、668057600、668057600 |
| Linux，KiB | 1156224、1156124、1156772 | 692012、691912、691892 |

## Phase 52　标准库和运行时

三批复验点依次为 `aeeefb7`、`5fdbf78` 和 `06d4c37`。见[运行时依赖、替换测试和复跑步骤](RUNTIME_PHASE52.md)及[最终矩阵](matrix/phase52-06d4c37.csv)。11 个 LanFlow 函数参与 70 个 ABI 入口中的 20 个，C 回退仅供引导及对照。每批两端各 575 项通过、4 项跳过。第三批两端各完成 234 次原生程序运行、90 次通道交接、66 个拒绝诊断、16 个整数陷阱、33 个 SSA 用例、12 个模块用例和 C 接口测试。运行时、验证器和编译器已在各自配置中复现。

## Phase 53　自举驱动

最初的 Windows 回归 `69e637c` 为 12/13。混合语言路径下打开源码失败，命令行参数也出现问号。改用宽字符 API 后，`823a47d` 复验 13/13。驱动用例先提交于 `a10c767`。首次联调 7/14，独立验证器链接了旧运行时，重建后 14/14。首批驱动 `198fa6c` 支持 check、emit-llvm、build、run 和单程序 test。编译器、验证器和链接器按参数向量启动，构建成功后才替换目标。项目及缓存回归见 `edb4a00`，后续实现和验证见下文。

两端在 `198fa6c` 和 `e21ec4b` 分别从干净检出复验，各 575 通过、4 跳过。后者完成 28 项工程测试和 16 项独立工程检查。配置、复验命令及已知限制见[原生驱动](NATIVE_DRIVER.md)。缓存为入口程序粒度，锁文件与宿主版本 1 兼容。两个后端层次的测试状态见[工程版矩阵](matrix/phase53-e21ec4b.csv)。

## Phase 54　源码种子、升级和回退

`23f9b5c` 双端完成仓库种子冷启动、从 Phase 43 直接 LLVM 编译器升级和独立候选种子重建，均通过外部工程及错误摘要负例。原始产物及复跑入口见[引导链文档](BOOTSTRAP_REPRODUCTION.md)。双平台各核对 119 份构建产物，10 份[关键文件摘要](matrix/bootstrap-23f9b5c.csv)在 LF 换行下相同。独立评审尚未完成，不更换仓库种子。

## Phase 55　驱动连续重建与关闭回归

首轮 `305eeb1` 扩充到两次连续的驱动重建。后续并发关闭压力测试在 Windows 上复现阻塞，见 `48a1702`。原始超时记录在 `build/phase56/windows-x86_64/dev/close-before.json` 及两个带步骤的调试记录中。修复 `98718f4` 后 Windows 读取、监听各 32 次通过，直接程序 O0、O3 各输出 42。复验包括三条引导路径、两代原生驱动及完整回归。

首轮的[摘要](matrix/bootstrap-305eeb1.csv)、[矩阵](matrix/phase55-305eeb1.csv)与[运行时清单](matrix/runtime-305eeb1.csv)保留作对照。修复后两端各 575 通过、4 跳过，专项各 208 通过。两代驱动、五份 IR、外部项目、错误诊断和缺失工具负例均通过，见[引导复验](BOOTSTRAP_REPRODUCTION.md)。对照[修复后矩阵](matrix/phase55-98718f4.csv)，解释器及直接 LLVM 两档各通过 138 行。FastVM 拒绝 66 行，宿主 C、SSA→C、LLVM 各拒绝 23 行，自举 C 拒绝 20 行，故整表仍返回 1。[70 项运行时清单](matrix/runtime-98718f4.csv)在两端逐字节相同。

## Phase 56　分配区、退出与稳定性

`36c3f0c` 记录大块分配浪费，`d2568e8` 保留小块余量。两端文本阶段预留量降至 16,844,800 字节，32 次同进程检查每次均回收所有分配块。Linux 三项检测通过，Windows 地址与未定义行为检测通过，线程检测不可用。见[逐轮记录与限制](STABILITY_PHASE56.md)。

## Phase 57　并行回归与测量

`4fa0f18` 增加独立校验与顺序基线。`fa4c5f1` 复现并行体内失败逃过外层 catch，`5852078` 在等待工作线程后检查错误。双端全量各 575 通过、4 跳过。`dfc2c14` 的六种调度配置完成验证和测量，原始样本、结果与失败重跑记录见[并发报告](PARALLEL_PHASE57.md)。实验策略保留为可选项。

## Phase 58　直接 LLVM 与光追

1. `ce06015` 固定记录字面量第一字段在下一行的错误，`5e66460` 修复两套解析器。光追输入固定在 `a2c6eca`，详见 [LanFlow 场景](../benchmarks/rays/scene.lf)。两端各 576 通过、4 跳过、专项 209 通过。冷启动和两次原生驱动重建均成功。[139 行矩阵](matrix/phase58-a2c6eca.csv)与[运行时清单](matrix/runtime-a2c6eca.csv)已核对。
2. `fb13a10` 与 `f2be121` 引入快照回归和类型明确的数组读取。标量即时读取，复合值保留值描述符。`8dae394` 仅允许函数顶层、不可变、只用来读取字段的记录描述符进入栈。闭包、地址、返回、可变绑定和循环保留原存储方式。单程序试跑通过后，完整冷启动在 errors.ll 失败，原因是精简错误消息库没有声明 lf_at。保留 `build/phase58/windows-x86_64/8dae394/bootstrap.log`。`95dc66d` 调整辅助函数生成范围。两端各 576 通过、4 跳过，专项 209、独立 SSA 36、数组专项 6 组各两档优化通过。[矩阵](matrix/phase58-95dc66d.csv)与[清单](matrix/runtime-95dc66d.csv)已核对。两版直接 O0、O3 均通过全部 139 行。
3. `079ecfd` 对固定长度的不可变数组字面量证明十进制常量下标安全。动态下标、负数、上界和改绑保留原诊断。Windows 的 [LLVM 探针](../benchmarks/rays/passes.py)用两个编译器各生成三版 IR，实际运行均输出 42。单独保留原始 IR 与优化后 IR。光追固定为 160 列、100 行、每像素四次采样、八个球体、15 个 BVH 节点。用 [Python 顺序实现](../benchmarks/rays/reference.py)预先确定 PGM 文件摘要 `a267e3d7fc1a6aa208e232fa30c27477f9d964dfe61e5d845b7318c33032600b`。Windows 已完成 37 种配置试跑，正式测量独立存放。

4. `079ecfd` 在 Windows 与 Linux 各 576 通过、4 个 WebAssembly 用例因工具缺失跳过。对照 [139 行语义矩阵](matrix/phase58-079ecfd.csv)与[运行时清单](matrix/runtime-079ecfd.csv)，两端相同。矩阵中解释器和自举直接 LLVM 两档均无差异，其他路径存在拒绝行，保留非零退出码。各轮的构建日志在 `build/phase58/{windows-x86_64,linux-x86_64}/<短提交>/`。

### 回查 Phase 49

`e664f67`、`d888168` 固定 18 条负例和 4 条合法对照。首次检查有 15 个程序同时被宿主和自举放行。`4ef8792` 追踪数组、映射、元组、记录和包装返回值中的借用，限制跨线程传递，合并循环回边和初始借用。开发机 84 项拒绝诊断一致，4 个合法程序在 O0、O3 共运行 8 次。双平台干净复验各 580 通过、4 个 WebAssembly 用例跳过。两端各通过 213 项专项和 84 项拒绝诊断。Windows 另用临时 Zig 0.14.0 和 Wasmtime 48.0.11 复跑 `tests/test_lanflow.py -k "wasi or wasm"`，6 通过，含 4 个原跳过项。Linux 保持 4 跳过。两端的[143 行矩阵](matrix/phase58-4ef8792.csv)和[70 项运行时清单](matrix/runtime-4ef8792.csv)一致。矩阵中解释器与直接 LLVM 的 O0、O3 全过，FastVM 拒绝 70 项、宿主三条路径各拒绝 23 项、自举 C 拒绝 20 项。任意深度的移动、通过可变别名写入容器、用户自定义枚举和更复杂的跨过程引用关系仍需独立检查。

### 开发期光追

双端各 296 帧和 40 次独立构建执行均通过，详见[优化验证、样本和图表](OPTIMIZATION_PHASE58.md)。Linux 用 `49ea824` 的峰值测量修正重跑全组。保留两个版本的程序和工具摘要。Phase 61 仍需使用最终候选复跑。

## Phase 59　大型输入与工程复验

`8aae245` 增加进程资源限制和 11 组回归。`27acefe` 将长序列分块、平衡合并，单次构造词元状态，按兄弟节点遍历聚合元素，只对已验证重复的整数字面量或无地址的固定绑定生成循环复制。原 4096 项用例在 768 MiB 限制下退出 70，修复后 O0、O3 均输出 42。开发版实测 20 万项排序发射阶段的 Windows 作业峰值仍有 2,813,734,912 字节。三份历史输入的原始复现和限额测试保存在 `build/phase59/windows-x86_64/dev/`，不在开发机无上限复跑旧编译器。用 `python -m bootstrap.check_sequences --build build/native --output build/sequence-proof` 验证。后续已在两端复验，见下节。

### 交付验证的进展

`00ea312`、`0396307` 和 `75e839e` 修正编辑器位置与版本、导入格式化、带模块的源码片段测试。首轮全量发现同一个导入片段在字符串模式和落盘模式解析环境不同，保留了该失败用例并修正两套对照器。见[小工程与工具流程](WORKFLOW_PHASE59.md)。`35191c9` 对生命游戏、扫描和排序按 LanFlow、C、C++、Rust、Python 各运行一份，Windows、Linux 的[30 组输出](matrix/replay-35191c9.csv)通过。只验证输出，未得出跨语言速度结论。

`32d430a` 加入 CPU 微型探针。初测和 `a2e6871` 各自在两端运行相同的 12 组输入，解释器、直接 O0 和 O3 的[状态文件](matrix/cpu-32d430a.json)完全一致。未实现完整设备与 Linux 引导。上游版本、内核资产、光追场景与限制见[资产登记](PHASE59_ASSETS.md)。

## Phase 60　本地预览与 Phase 49 回查

`fe9befa` 建立预览包和离线试装。首轮修正测试语料后，`75e839e` 在 Windows 通过 616 项，Linux 通过 612 项、跳过 4 项。追加对照发现只含一个引用的容器写入被误拒，多元素容器的更新未延长新引用的生命周期。修复这些问题后，又发现引用字段替换和 LLVM 指针改绑两个后端错误。

`a2e6871` 加入 17 条精确拒绝和 5 条合法运行对照。两端各通过 238 项专项、101 项拒绝、118 次基础运行、136 次边界运行和 16 个除法陷阱。两代驱动和包内源码重建均通过，各平台[7 份 IR](matrix/bootstrap-a2e6871.csv)与原始构建一致。[148 行矩阵](matrix/phase60-a2e6871.csv)和[70 项运行时清单](matrix/runtime-a2e6871.csv)在两端逐项一致。试装、升级、回退、破坏副本后的拒绝与全量、补测记录详见[预览复验](PHASE60_PREVIEW.md)。

## 预览后补验　所有权

基于 `095d695` 继续开发。这里以及后续记录中的改动尚未包含在 `a2e6871` 的旧包中。

- `f9a9779` 首轮 16 个移动负例中 15 个被错误接受。`b05e53b` 使用完整字段路径，写入父字段时只恢复对应子树，并保留无 else 分支和可执行零次的循环入口。
- `1875156` 增加循环体、条件、continue 和 break 的移动对照。`2a990a0` 记录各出口的状态，用带新移动的入口再检查循环体，恢复每轮局部绑定。11 个合法程序在 O0 和 O3 下共 22 次通过，124 个负例诊断全部匹配。
- `126bef8` 增加 13 个引用负例和 6 个合法程序。旧版放行全部 13 个非法程序并拒绝 4 个合法程序。`8912d07` 追踪枚举引用载荷，合并 match、select 和 catch 的分支来源，记录 try 中途可能进入处理器的引用。Windows 从仓库种子冷启动，三代前端 IR 摘要 `a30b7343d28f4f6c19388c88fae51a85616a9978112ed611f9884e446001de2f`，两代驱动、独立工程和 255 项专项均通过。原始对照保存在 `build/m2/dev/` 和 `build/m2/windows-x86_64/8912d07/`。

- `8912d07` 在 Linux 无 Python 核心环境重建前端、验证器、驱动和标准库，重建后外部项目通过。两端各通过 255 项专项，137 条诊断，118 次基础和 170 次边界运行。Linux 的编译器运行时补齐后，地址、未定义行为和线程检测复跑通过。原始数据在 `build/m2/linux-x86_64/8912d07/`。
- `0bb48ce` 和 `5467da8` 修复小型整数记录、Bytes 参数与返回、宿主 LLVM 类型别名。Windows 41 项宿主检查、直接路径 10 次运行和 8 条精确诊断通过。`3b74387` 把通道与缓冲区判断移到标准库。Windows 全量发现一处错误，`004209c` 已修复不完整 match 掩盖原始诊断的问题。
- `32ba6a8` 处理跨函数写回和已有独占引用的调用。Windows 无 Python 搜索路径中，三份前端 IR 的 SHA-256 同为 `726346835a9ce53b12c3e8c1aec4f8bd493ecf01874477c4a7a6ba551a69ee92`。两代驱动各自重建五个 IR 模块，分别联编小记录和 Bytes 探针，外部项目通过。Windows 全量和 Linux 复验曾被手动中止，中断日志不计为通过。

## 预览后补验　控制流、容器与受限复跑

`32ba6a8` 的 Windows 全量重跑通过 708 项。再对照 21 个异常与提前退出程序，修复 10 个误拒和 7 个漏拒。又用 18 个起始空值程序定位到分支合并会丢失新引用，修复 11 个漏拒。见[控制流和容器复验](OWNERSHIP_ABI_FOLLOWUP.md)。

`0f63f2a` 在 Windows 无 Python 搜索路径下通过仓库种子、从 Phase 43 升级和独立候选种子三条路径。每条路径的三代前端 IR 均为 `3ec5ab5a5ce941f12e1c153323ffca68808ce63ba4f79e512bb97ea7796a0ea7`，三路的七个 IR 模块一致。核对 128 份构建产物、61 条源文件记录。错误摘要被拒绝。两代驱动均联编独立 C 探针，外部工程通过。未安装候选种子。

该版本 Windows 的 59 个基础程序和 115 个边界程序在 O0、O3 下合计 348 次通过，172 条精确拒绝、16 个整数陷阱、90 次零容量通道交接通过。13 项模块检查、36 项 SSA 检查、18 项驱动和 28 项工程检查通过。Clang 23 与 GCC 8 各通过 10 次 C 互操作运行和 8 条诊断。运行时 71 项声明和导出签名一致。256 轮资源探针显式清理后，分配块、分配区使用量和登记任务均为零。Windows 地址和未定义行为检测通过，当前目标不支持线程检测。

原始目录为 `build/m2/windows-x86_64/0f63f2a/`，引导链清单在 `repro/manifest.txt`，驱动命令和输出在 `driver/transcript.log`。第一次归档在子目录执行而得到空的基线目录，验证在读取基线时终止。改在仓库根目录归档后才运行成功。以 `repro/` 的完整清单为准。

复验期间每次只启动一个测试进程树。Windows 将该进程树合计限制为 1536 MiB、CPU 12%，并设为低于正常优先级。上述引导和两代驱动的峰值提交内存为 887 MiB。这个值来自 Windows 作业对象，不能当作基准程序的峰值 RSS。矩阵可指定 `--jobs 1 --progress`，输出目录中逐行保存 `progress.jsonl`。没有结束记录的文件只用于定位中断位置。对外报告仍须核对完整的 `matrix.json` 和 `matrix.csv`。

## 预览后补验　多层转借与双平台重建

首轮编译器版本为 `1241ede2c1281871f3f800c6e389fbb41dd5dc31`。上一轮预览包仍对应 `a2e6871`。本次首轮原始证据位于 `build/m2/windows-x86_64/1241ede/`，不随源码入库。

| 范围 | 为什么重开 | 如何判断 |
| --- | --- | --- |
| Phase 49 | 部分移动、异常合流、空容器装入引用、多层转借均有旧版误判 | 对照[三批修复前后的判定](matrix/ownership-1241ede.csv)，正例实际运行，负例同时检查原因与无残留 IR |
| Phase 50 | 小整数记录的传值布局、Bytes 返回缓冲区及宿主 LLVM 的类型别名需要修正 | 以独立 C 编译器检查字段偏移、往返值和错误返回，详见[支持范围](OWNERSHIP_ABI_FOLLOWUP.md) |
| Phase 51 | 检查器与诊断已更改，模块和 SSA 验证器需保持可用 | 复查跨模块依赖、错误位置、控制流和类型，验证实际发出的 IR |
| Phase 52 | 增加 5 个用 LanFlow 编写的通道与缓冲区策略函数 | 对照迁移前后输出、导入和导出符号及清理后的资源数 |
| Phase 53–55 | 编译器本身和它链接的运行时已改变，旧版重建记录不能覆盖新产物 | 重跑冷启动、升级、候选种子，再由驱动连续重建两代，验证仓库外工程 |

Windows 在单工作进程模式下全量通过 741 项，无跳过，耗时 373.75 秒。引导与驱动重建、专项和全量测试各自的作业峰值依次为 891、121、608 MiB。核心构建从 PATH 排除 Python，系统仍安装 Python。测试阶段另外启用 Python、Zig 0.14.0 和 Wasmtime 48.0.11。Windows 无独立 LLVM opt，未把 SSA 检查计作 opt 验证。

三条引导路线和两代驱动均重建成功。59 个基础程序和 127 个边界程序的 O0、O3 合计运行 372 次，183 项拒绝通过。随后另跑跨后端矩阵才发现 5 个程序有 6 格为 `link`。同一批的解释器、自举直接 LLVM 的 O0、O3 各通过 207 项。全量 pytest 没有覆盖这些程序的每一种宿主生成路径。

### 宿主后端回归

修复提交为 `c1397ff73f01b0dd45c79580a6045a162239c2d6`。保留失败记录 `1241ede/semantics/matrix.json`，其中 `link` 包含 Clang 在读入 IR 或编译 C 时报告的错误。

| 原程序 | 具体失败 | 修复及新增检查 |
| --- | --- | --- |
| `flow_match_released`、`flow_enum_unwrap` | 穷尽 match 的最后一臂仍有一条直接到达合流块的假分支。LLVM phi 因此少一个输入 | 已验证穷尽的最后一臂直接进入分支体。对有枚举载荷和无载荷的例子都重新生成原生程序 |
| `call_store_map_read`、`chain_map_ok` | 宿主 LLVM 对映射引用使用了数组的长度和数据布局。两条 C 路径则明确拒绝写入 | 将映射引用的下标规范成解引用后的下标。SSA 转 C 和 LLVM 针对借出的元素从槽中读取真实容器。另测显式写回、共享读取和取元素引用 |
| `chain_rebind_clears` | 两条 C 路径在转借变量上写入 `none()` 时默认使用 Int32，丢失 Option 中的引用类型 | 以解引用目标的类型检查并细化赋值右侧。运行后检查旧借用可释放 |

新增 `map_ref_entry` 时，LLVM 把用户变量 `entry` 与入口块放在同一名字下。现在为冲突的块加独立前缀，同时更新跳转和 phi 前驱。共享映射的显式和隐式写入均须拒绝。用修复前检出的宿主加载首批新回归，34 项中 24 项失败。修复后同组 34 项通过。扩充后，宿主和解释器专项 63 项通过，另一次所有权与诊断专项 91 项通过。两组有重叠。原始日志见 `build/m2/dev/host-1241ede-before.log`、`host-z-map.log`、`host-z-map-final.log` 和 `host-z-parity.log`。

### c1397ff 复验范围

`c1397ff` 的 Windows 冷启动、旧版升级和候选种子重建均通过，两代驱动重新编译的工具可构建并运行仓库外工程。三份前端 IR 的 SHA-256 均以 `5e29f36f` 开头。重建用时约 6 分钟，Windows 作业对象记录的进程树峰值提交内存为 895 MiB。已保留[完整摘要和复跑入口](BOOTSTRAP_REPRODUCTION.md#预览后重新引导)。

事后核对 61 条源码记录和 128 个构建产物。用新生成的 stage3、verify-ssa 和运行时对象编译上述 5 个程序以及 `map_ref_write`、`map_ref_read`、`map_ref_entry`，直接 LLVM 的 O0、O3 共 16 次运行全过。宿主和自举检查器对 `map_ref_shared_write`、`map_ref_shared_deref_write`、`call_store_map` 均精确拒绝，自举无残留 IR。记录位于 `build/m2/windows-x86_64/c1397ff/focused/` 下的 `cases.json`、`direct.json` 和 `negative.json`。本次定向复验的作业内存上限为 160 MiB，实测峰值 34 MiB。

本轮按变更范围收尾。792 项为新版本 pytest 的收集数，210 为新矩阵的程序数，两者均未全量运行。未启动新版本的 Linux 虚拟机。若要做跨平台验收，应先在 Linux 复查本次改动，再按发布要求补齐相应证据。不能沿用旧版本的全量或跨平台成绩。

## 当前提交的定向复验

`09425d8` 同步修改宿主与自举借用检查器。原来只知道某个函数能保存借用，现按来源、写入目标、返回值和转发参数分别处理。新增 5 个合法程序及 10 个非法程序。原始问题、修复前后结果及尚未覆盖的组合见[分参数追踪](OWNERSHIP_ABI_FOLLOWUP.md#区分写入和返回的引用来源)。

Windows 从新检出以 `0399d915` 为升级基线，冷启动、旧版升级、候选种子三条路线一致。错误摘要被拒绝。两代驱动每代重建 5 个 IR 模块，执行 C 联编、文件、数值、并发及外部工程用例。打包工具重新生成并核对前端、驱动、标准库、错误模块及 SSA 验证器。以 `a2e6871` 为上一个安装版本，试装、升级、回退和损坏包拒绝均通过。

Windows 进程树在低优先级下串行运行，CPU 上限 12%。普通测试限 512 MiB。初次自编译在 512 MiB 上限退出，未沿用中断产物。将自编译和打包限制为 1 GiB 后，三路重建、打包、定向对照的作业对象峰值依次为 900、692、105 MiB。该指标为进程树提交的内存，未用作性能成绩。

Linux 使用单核、固定 1,408 MiB 内存、无网络的 Alpine x86-64 客体，核心重建在排除 Python 的 chroot 内执行。宿主低内存时保存并暂停过一次，恢复后完成三路引导、两代驱动和外部工程。LLVM opt 核对了三份前端 IR 和所选程序。Windows 没有独立 opt。Linux 归档校验后已关机并移除临时虚拟机。本轮构建包含暂停时间，不用于性能比较。

| 验收项 | Windows x86-64 | Linux x86-64 musl |
| --- | --- | --- |
| 每端编译器自举固定点 | 三份 IR 相同 | 三份 IR 相同 |
| [引导链复核](matrix/bootstrap-09425d8.csv) | 61 条源码记录、128 份产物 | 61 条源码记录、128 份产物 |
| [定向对照](matrix/phase60-09425d8.csv) | 13 个程序，78 项通过 | 13 个程序，78 项通过 |
| 精确拒绝诊断 | 195 条通过，首轮增量构建 | 195 条通过，干净重建 |
| 从历史预览升级 | 安装、升级、回退和篡改拒绝通过 | 安装、升级、回退和篡改拒绝通过 |
| 本地未签名包 SHA-256 | `818f78de13facf5dad59f48216a83729be75fa4ddee2e470e448c4effd14cbd4` | `9de34f892709b9327df74e2a8af853d78a92354cdfe3f846a807d5d2c9807ca2` |

两端的 10 份关键产物统一为 LF 换行后逐份相同。候选种子源码的规范化 SHA-256 为 `071fbe6bed067c5e0c058f4ff3c5716da0eddb1bf798a2d5aaa2941450b55154`。原始 IR 的平台差异保留在表内。仓库未替换种子或默认后端。

定向集包括 5 个旧版生成失败的程序、3 个映射引用程序及 5 个新增的跨函数借用正例。每个程序分别由解释器、宿主 AST 转 C、宿主 SSA 转 C、宿主 LLVM、自举直接 LLVM 的 O0 和 O3 执行，均返回 42。未重跑完整矩阵、全量 pytest 或历史性能组。早期用例仅验证过单个来源写回，缺少多参数选择和各宿主后端组合的执行证据，故早期阶段通过记录仅适用于当时的测试范围。

两端材料分别在 `build/m2/windows-x86_64/09425d8/` 与 `build/m2/linux-x86_64/09425d8/`。包和摘要在 `preview/`，引导记录在 `repro/`，相同的定向测试脚本在 `quick.py`。Windows 查看 `quick.json`、`driver/transcript.log` 和 `install/results.txt`，Linux 查看 `pq-quick.json`、`driverq/transcript.log` 和 `results.txt`。跨平台复核入口为 `python -m bootstrap.audit_reproduction`。以 [Phase 61 预跑记录](PHASE61_RATTLE_EVALUATION.md#五语言正确性预跑)衔接后续实验。

## 阶段边界

当前仍是自举子集。M2 已实测八层转借和字段投影，以及多个借入参数中只保存一个的调用。动态下标、可变别名、闭包捕获和复杂循环合流仍有保守限制。C 记录按值传递仅覆盖已列明的两种 x86-64 目标及小整数布局。大记录、嵌套记录、浮点字段和通用回调均不在本次支持范围。M3 的核心重建仍依赖 C 源码种子、运行时对象和平台接口。维持现有默认路径。

开发者自动演练已完成。Phase 59 仍需未参与实现的搭档按[双包工程](../examples/log_summary/README.md)独立改错并留存输出。Phase 60 仍需两人复核候选、再分发许可和剩余风险。Phase 61 等开发完成并冻结候选后，按[正式实验规划](PHASE61_RATTLE_EVALUATION.md)重新调研、采样和复核。没有发布、打标签或推送。
