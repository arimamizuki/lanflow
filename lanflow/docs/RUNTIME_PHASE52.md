# Phase 52　直接 LLVM 运行时依赖与替换记录

## 预览后第四批

`3b74387` 增加五个不分配内存的 LanFlow 函数。[通道策略](../bootstrap/stdlib/control.lf)决定队列能否接收发送、零容量交接是否已确认、关闭时保留多少条消息。已确认的交接优先于之后的关闭。关闭零容量通道时撤回尚未确认的消息，缓冲通道则允许排空。[文本与字节策略](../bootstrap/stdlib/text.lf)限制切片端点，并检查 C 返回的长度和空指针组合。

[Windows 实测清单](matrix/runtime-3b74387-windows.csv)包含 71 个外部入口，其中 25 个能沿静态调用关系到达 LanFlow 标准库。前一版为 70 个入口中的 20 个。新增入口是复制外部缓冲区的 `lf_external_bytes`。O0、O3 各验证 15 个基础导出、零个未解析依赖，分别完成 [93,799 次策略对照](../bootstrap/runtime_policy_compare.c)。分配错误消息的模块单独验证。原始记录在 `build/m2/windows-x86_64/3b74387/stdlib.json` 和 `inventory.json`。

C 仍持有通道锁、条件变量和队列槽，执行等待、唤醒和实际数据复制。文件、时钟、套接字、线程和内存分配仍需平台层。旧种子及对照探针保留未启用 `LF_STDLIB` 的实现。历史三批结果见下文。新接口的缓冲区生命周期见[所有权与 C 互操作复验](OWNERSHIP_ABI_FOLLOWUP.md)。

## 从用户程序追到平台

[基线清单](matrix/runtime-1b66e2c.csv)记录了 70 个 `lf_*` 接口。逐项的组别、声明、实际导出、C 签名、辅助函数、LanFlow 依赖和调用模块见各批 CSV。检查器从编译器、验证器和样例的实际 LLVM 调用取并集，用 Clang 未优化 IR 追踪 C 辅助函数的直接调用，并与 `nm` 的外部符号核对。间接调用和运行时分支未计入静态调用图。另有运行测试。能看到调用者只能证明代码里存在调用点。

[运行时](../bootstrap/llvm_runtime.c)断言 x86-64 上 BV 为 16 字节。偏移 0 是类型，4 是长度或模式，8 是整数、浮点数或指针的联合体。BD 的 count 偏移为 4。直接生成的 LLVM 在程序内完成装箱、投影及部分构造操作。调用者不能单独释放 BV。下表按 CSV 的 group 给出共同约束。

| 分组 | 所有权、同步及保留的系统依赖 | 实际替代测试 |
| --- | --- | --- |
| process | 分配器按线程取块，块链表加锁。正常退出前等待任务，退出回调收回套接字和块。致命错误走快速退出。 | 三代自举、runtime_resources.c、runtime_text_compare.c |
| text | Text 借用常量或引用本次运行的存储。外部 C 字符串返回后立即校验并复制。Bytes 带长度。分配和批量复制仍在 C。 | runtime_text_compare.c、ffi_text.lf |
| containers | 数组和字典共享底层存储，引用通过父对象和索引重新定位。并发写由上层同步。C 仍负责分配、探测和扩容搬迁。 | runtime_policy_compare.c、direct_runtime_values.lf |
| errors | 成功值保留原载荷。错误槽在线程本地，捕获时清空。任务结束时保留错误供等待方处理。异常退出由 C 执行。 | runtime_error_compare.c、semantic_edges.json |
| tasks | 闭包捕获和任务结果随运行期存活。线程登记、等待和句柄回收依赖 Win32 或 pthread。并行范围按分块边界分派。 | direct_tasks.lf、runtime_resources.c、runtime_policy_compare.c |
| channels | 同一临界区内决定操作并更新环形队列。优先排空队列，关闭或取消时唤醒等待者。底层锁和条件变量留在平台层。 | direct_rendezvous.lf、check_rendezvous.py、runtime_policy_compare.c |
| synchronization | 原子值、互斥量和受保护数据由运行期持有。读改写和锁等待受运行时锁保护。 | direct_features.lf、direct_language.lf、并发边界矩阵 |
| platform | 文件操作在返回前关闭流，环境变量复制后交给调用者，计时使用系统单调时钟，休眠使用系统调用。 | direct_runtime_values.lf、direct_features.lf、文件与环境边界矩阵 |
| sockets | 整数 ID 对应登记的系统句柄。操作持有临时引用，关闭时撤销登记，释放最后一个引用后关闭系统资源。 | check_resources.py、TCP 文本和二进制回环用例 |

## 迁移批次

| 版本 | LanFlow 实现 | 直接或间接使用它的运行时入口 | 语义矩阵 |
| --- | --- | --- | --- |
| `1b66e2c` | C 对照 | 0 | [137 行](matrix/phase51-1b66e2c.csv) |
| `aeeefb7` | [子串查找和 UTF-8 校验](../bootstrap/stdlib/text.lf) | [3 项](matrix/runtime-aeeefb7.csv) | [137 行](matrix/phase52-aeeefb7.csv) |
| `5fdbf78` | 增加[字典键和扩容](../bootstrap/stdlib/containers.lf)、[区间分块、队列和选择策略](../bootstrap/stdlib/control.lf) | [18 项](matrix/runtime-5fdbf78.csv) | [137 行](matrix/phase52-5fdbf78.csv) |
| `06d4c37` | 增加 [Result 错误消息](../bootstrap/stdlib/errors.lf) | [20 项](matrix/runtime-06d4c37.csv) | [138 行](matrix/phase52-06d4c37.csv) |

`--emit-stdlib` 只接受指定的函数集合和类型。最底层 10 个函数用标量和只读字节访问，在 O0 和 O3 下均无未解析符号。格式化错误消息会分配内存，单独发射和验证。stage1 生成标准库，stage2 和 stage3 重建并逐字节比较。Clang 将标准库和平台层合成一个 `llvm_runtime.o`，继续使用原有链接命令。未定义迁移开关时仍可独立构建 C 对照和旧种子。未删除原有外部入口。

## 复验与原始数据

在 `lanflow/` 下按[复验入口](SELFHOST_PROGRESS.md)先生成 `build/selfhost`，随后运行以下命令。Windows 需将可执行文件参数加上 `.exe`。Linux 另用 `opt -passes=verify -disable-output` 分别校验生成的各份 IR。

```sh
python -m bootstrap.runtime_inventory --build build/selfhost --output build/proof/inventory.json
python -m bootstrap.check_stdlib --build build/selfhost --output build/proof/stdlib.json
python -m bootstrap.check_resources --runtime build/selfhost/llvm_runtime.o --cc clang --output build/proof/resources.json
python -m bootstrap.check_ffi --compiler build/selfhost/stage3 --ssa-verifier build/selfhost/verify-ssa --runtime build/selfhost/llvm_runtime.o --output build/proof/ffi.json
```

三批均从各自干净检出复验。每批 Windows 与 Linux 各 575 项通过，4 项因 Zig 或 Wasmtime 缺失而跳过。每批的 70 项签名和导出匹配，两端的分组 CSV 逐字节相同。Windows 运行时对象依赖 34 个外部符号，Linux 为 46 个。完整名单与对象摘要在各自的 inventory.json 中。两端各批矩阵逐项相同。解释器和自举直接 O0、O3 均全通过。前两批 FastVM、三列宿主原生、自举 C 分别拒绝 65、各 22、20 项。第三批新增整数极值错误载荷，拒绝数分别变为 66、各 23、20 项。三批矩阵整体均返回 1。

每个优化级别对照 75,833 次解码和 74,899 次查找。新旧文本探针的合计分配块都从 84 降为 0。第二批增加每级 87,301 项策略对照。资源探针完成 256 轮后，两端的未回收任务、释放后块数和已用字节均为 0。Windows 进程保留 56 个句柄，Linux 保留 3 个文件描述符。资源探针只覆盖相应负载，长时间运行和异常退出在 Phase 56 单独验证。

第三批对照 `d6541d9` 中的独立 C 参考，每个优化级别分别检查 3,083 个错误载荷、捕获清理及紧随其后的 3,083 个成功值。单独编译的消息模块只依赖分配、拼接、切片和编译器可能生成的 memcpy。10 个非法标准库声明或递归依赖全部拒绝。额外的文件往返程序在两个优化级别均写出 ten 并返回 42。格式化数字的中间文本保留至进程退出，后续需测量错误密集场景。容器的全部存储管理、任务调度器及通用文本操作仍有 C 实现。

原始文件留在本地 `build/phase52/{windows-x86_64,linux-x86_64}/<短提交>/`，包括构建日志、运行时清单、标准库对照、资源样本、专项结果、全量测试和完整语义输出。Linux 三批文件前缀依次为 `p52-`、`p52b-`、`p52c-`。CSV 是可随源码交接的摘要。
