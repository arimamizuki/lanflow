# LanFlow 自举构建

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

自举路径通过 C11 连接本机工具链。`LLVM=ON` 使用 Clang 生成 IR。Python 宿主的直接 SSA → LLVM 后端、完整包管理、Python 互操作、具名 async 函数、select、并行循环和管道调度等仍未全部迁移。只声明 stage 和 pipeline 的程序不验证调度。浮点打印使用 C 的 %g 格式。自举成功只证明编译器可重复生成自身。

开发时可额外运行 `python -m bootstrap.check_codegen --host-reference` 对照两条宿主 C11 路径。它不参与上述独立构建。

## 直接生成 LLVM IR

执行 `cmake -DDIRECT_LLVM=ON -P bootstrap/selfhost.cmake`。完成 C11 自举后，第三代编译器直接将 direct.lf 生成为 direct.ll。脚本检查整数与布尔 phi 节点，再用 Clang 在 O0 和 O3 编译 IR，核对输出和退出码，并测试不支持的程序是否明确报错。

```sh
build/selfhost/lanflow-front examples/hello.lf --emit-llvm > build/selfhost/hello.ll
clang -x ir -O3 build/selfhost/hello.ll -o build/selfhost/hello
```

后端由 lanflow_front.lf 中的 llProgram 及其辅助函数实现。每个基本块记录当前变量定义，控制流图完成后补齐 phi 的前驱操作数。当前支持 Int32、Bool、Unit 返回值、标量函数与递归、条件表达式、短路、范围循环、while、do…while、break、continue 和标量打印。整数除余先扩展到 i64，零除触发 trap。输出使用本机目标，打印依赖 libc。

此选项与 LLVM=ON 独立。编译器本身用到的 Text、Map、记录等仍需 C11 自举后端。直接后端尚不能编译编译器自身，也不会自动回退到 C。
