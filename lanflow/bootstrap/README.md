# LanFlow 自举构建

后续直接后端入口见[原生驱动](../docs/NATIVE_DRIVER.md)、[运行时边界](../docs/RUNTIME_PHASE52.md)和[多路径重建与回退](../docs/BOOTSTRAP_REPRODUCTION.md)。各阶段实际测试和开放项见[当前交接](../docs/SELFHOST_PROGRESS.md)。

在 `lanflow/` 目录执行下列命令。需要 CMake 3.20 或更新版本，以及支持 C11 的 GCC 或 Clang。Windows 推荐 LLVM-MinGW。没有 Python 的机器也能构建。

```sh
cmake -DCC=gcc -P bootstrap/selfhost.cmake
```

也可以让 Clang 保留各代的 LLVM IR，再从 IR 生成可执行文件。

```sh
cmake -DCC=clang -DLLVM=ON -DOUT=build/selfhost-llvm -P bootstrap/selfhost.cmake
```

脚本从第 37 阶段的 C 源码种子 `seed.c` 和运行时 `lf_boot.h` 构建初始编译器。种子来自 `bootstrap/check_codegen.py --install-dir` 产出的第三代 C 文件。脚本按 LF 换行检查种子摘要。后续每代都编译同一份 `lanflow_front.lf`。第 2 代、第 3 代和第 3 代重新生成的 C 文件必须逐字节相同。脚本还会编译并运行跨文件程序，并确认循环依赖会被拒绝。成功后输出 `lanflow-front`，在 Windows 上文件名以 `.exe` 结尾。

## 使用

在 POSIX shell 或 Windows 的 Git Bash 中执行。Windows PowerShell 5.1 的文本重定向可能写入 UTF-16，建议使用 Git Bash 或 PowerShell 7.4 及以上。

```sh
build/selfhost/lanflow-front examples/module_main.lf --borrow
build/selfhost/lanflow-front examples/module_main.lf --emit-c > build/selfhost/app.c
gcc -std=c11 -O2 -pthread build/selfhost/app.c -o build/selfhost/app
build/selfhost/app
echo $?
```

此例退出码为 42。运行时头文件需与生成的 C 文件位于同一目录，或通过 `-I` 指定。Windows 运行时直接使用系统线程 API，可省略 `-pthread`。编译不受信任的代码前应先隔离文件和进程权限。

## 范围

自举编译器以 LanFlow 编写，采用带类型标签的值和进程级内存管理。它支持本地模块、泛型函数实例化、接口方法、元组、浮点运算、闭包、基本异常处理、线程任务和通道。局部模块从导入文件所在目录解析，深度上限为 128。任务通过原生线程运行，主程序退出前等待任务结束。

默认自举路径通过 C11 连接本机工具链。`LLVM=ON` 使用 Clang 生成 IR。在这条 C11 路径上，Python 宿主的完整包管理、Python 互操作、select 和管道调度等仍未全部迁移。只声明 stage 和 pipeline 的程序不验证调度。浮点打印使用 C 的 %g 格式。自举成功只证明编译器可重复生成自身。

开发时可额外运行 `python -m bootstrap.check_codegen --host-reference` 对照两条宿主 C11 路径。它不参与上述独立构建。

## 直接 SSA → LLVM 自举

在 lanflow 目录执行以下命令。需要 CMake、C11 编译器和支持不透明指针的 Clang，已验证 Clang 20 和 LLVM-MinGW。Windows 可通过 -DCC 和 -DLL_CLANG 指定编译器路径。

```sh
cmake -DDIRECT_LLVM=ON -DOUT=build/direct -P bootstrap/selfhost.cmake
```

种子先通过 C11 构建 stage1。从 stage1 开始，编译器直接读取 lanflow_front.lf，构造基本块、SSA 定义和 phi 节点，写出 stage2.ll。Clang 将 IR 编译为机器码，并链接一次构建的 llvm_runtime.o。stage2 和 stage3 继续执行同一过程，脚本逐字节比较 stage2.ll、stage3.ll、reproduced.ll。此过程无需 Python，第二、三代不会把编译器源码翻译为 C。运行时的 C 接口复用 lf_boot.h 的数据表示、内存管理和文件操作。

可单独用第三代重建编译器。在 POSIX shell 或 Git Bash 运行以下命令，Windows 可省略 -pthread。

```sh
build/direct/lanflow-front bootstrap/lanflow_front.lf --emit-llvm > build/direct/again.ll
cmp build/direct/stage3.ll build/direct/again.ll
clang -O2 -pthread build/direct/again.ll build/direct/llvm_runtime.o -o build/direct/again
build/direct/again bootstrap/direct_values.lf --emit-llvm > build/direct/values.ll
clang -O2 -pthread build/direct/values.ll build/direct/llvm_runtime.o -o build/direct/values
build/direct/values
```

预期输出为 澜!42。llvm_runtime.o 与目标平台相关，跨平台时请重新编译。默认构建仍验证 C11 路径。LLVM=ON 控制由 Clang 将 C 转为 IR 的间接路径。

### 直接后端的范围

Int32、UInt32、Bool 和 Float64 直接使用原生寄存器；纯标量与浮点程序（如 `direct.lf`、`direct_scalar_float.lf`）无需链接 `llvm_runtime.o`，仅调用标准 C 的 `printf`/`puts`。Text、Bytes、Array、Map、记录、CancelToken 和 Option/Result 通过 16 字节带标签指针传递，其中的装箱/拆箱、记录与数组构造/更新、字段与字节索引、`len`/`text_len`/`bytes_len`/`bytes_slice`/`is_ok`/`is_some` 及基本引用投影已直接由 `lanflow_front.lf` 生成内联 LLVM IR，减少对 `llvm_runtime.c` 的依赖；`llvm_runtime.c` 仅保留 arena 分配、哈希 Map、字符串切分/替换/拼接、线程/通道/select/取消令牌、锁同步、错误状态以及文件/时钟/环境变量/TCP 等系统原语。

直接后端已覆盖 Int32/UInt32（含十六进制字面量、无符号除余与比较、逻辑/算术移位）、Float64 运算、Char、元组、枚举匹配与比较、Bytes 比较、接口方法调用、Option 和 Result 的常用操作、问号传播、unwrap、try/catch、defer、cast（Int32/Float64）、comptime、任意嵌套记录字段与容器下标写入（保留记录写时复制和拆字段借用语义）、阻塞与非阻塞 `select` 语句及 `select(...)` 轮询、`CancelToken`/`recv_cancel`、`lock`/`unlock`、`text_split`/`text_replace`/`text_join`、`now_ms`/`sleep_ms`/`env_get` 以及 TCP 环回读写。

Phase 47 增加了 UInt8、UInt16、UInt64。C11 和直接后端均以超出 UInt64 范围的字面量检查拒绝路径，确保没有输出部分代码。直接后端不会回退到 C。`extern "C"`、Python 互操作等的边界和最新实测结果见[自举进度与交接](../docs/SELFHOST_PROGRESS.md)。

取过地址的局部绑定使用稳定的存储单元，其他局部变量继续使用 SSA。字段引用通过父引用读写，数组和 Map 元素引用保存容器和索引，以便容器扩容后仍能找到元素。

### 泛型、闭包与并发

直接后端复用类型检查器记录的实参类型，为直接调用的泛型函数生成具体实例。递归调用复用已登记的实例。闭包转换为独立函数和捕获环境，在创建时保存捕获值，通道和同步对象共享句柄。

支持 spawn、async 块、具名 async 函数、await、channel/send/recv/recv_cancel/select/close、CancelToken、atomic 的 load/store/add、mutex 的 lock/unlock/get/set，以及整数范围 parallel for。并行循环在调用者处按顺序计算上下界，按连续区间分配工作，返回前等待各分区结束。默认 8 个工作线程，显式线程数为 1 到 32。

构建时 `direct_tasks.lf`、`direct_language.lf`、`direct_scalar_float.lf` 和 `direct_features.lf` 会在 O0 和 O3 下运行，均验证预期输出。运行时使用原生线程，每个任务创建一个线程，线程句柄在主程序结束前统一回收。Windows TCP 支持在首次调用时动态加载 `ws2_32.dll`，因此链接 `llvm_runtime.o` 无需额外 `-lws2_32` 参数。

直接后端为 pipeline 的每条边按目标阶段的容量创建通道。阶段参数按输入通道、输出通道、外部实参排列。所有阶段启动后再等待各阶段完成，阶段结束时关闭该阶段的输出边。direct_language.lf 用容量为 1 的通道传送两个整数，同时检查字段借用、接口调用、枚举匹配、浮点运算和异常捕获。O0 和 O3 均应打印 42。
