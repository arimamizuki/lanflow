# 从源码构建本机驱动

在 `lanflow/` 中运行。选择直接后端需要 CMake、C11 编译器、支持 opaque pointer 的 Clang 和本机链接器。下例用于 Linux。Windows 选用 LLVM-MinGW，在 PowerShell 中可用 `-DCC=clang -DLL_CLANG=clang`，可执行文件有 `.exe` 后缀。

```sh
cmake -DCC=gcc -DLL_CLANG="$(command -v clang)" -DDIRECT_LLVM=ON -DOUT=build/native -P bootstrap/selfhost.cmake
build/native/lanflow-native examples/module_main.lf check
build/native/lanflow-native examples/module_main.lf emit-llvm -o build/module.ll
build/native/lanflow-native examples/module_main.lf build --opt 3 -o build/program --verbose
build/native/lanflow-native examples/module_main.lf run
```

本例最后一条命令和生成的程序都应返回 42。驱动会原样传回程序退出码。把 `lanflow-native`、`lanflow-front`、`verify-ssa` 和 `llvm_runtime.o` 放在同一目录。构建时生成的 `clang-path.txt` 与 `cmake-path.txt` 各包含一个工具名或绝对路径，不含换行。迁移时可重新生成这两份文件。缺省查找 clang 和 cmake。CMake 负责计算包与缓存输入的 SHA-256。

## 日常命令

| 用法 | 实际行为 |
| --- | --- |
| `check` | 解析、类型及借用检查。省略命令时执行这一项。 |
| `emit-llvm` | 直接生成原始 SSA → LLVM IR，验证通过后写入 stdout 或 `-o` 文件。 |
| `build` | 调用 Clang 链接。缺省优化级别为 2，支持 `--opt 0` 到 `--opt 3` 和 `--release`。默认文件名沿用宿主的 .exe 后缀。 |
| `run`、`test` | 编译并运行一个入口。用 `--` 分隔用户程序参数。test 将非零退出交给调用者。尚未提供自动搜集测试函数。 |
| `pkg lock DIR`、`pkg check DIR` | 解析本地包的完整依赖图。lock 生成 lanflow.lock。check 显示依赖顺序。加 `--locked` 检查现有锁。 |
| `emit-stdlib` | 仅适用于标准库规定的模块及签名，生成独立验证的 IR。 |

文件和命令可互换顺序。可传 `--clang` 指定工具，`--verbose` 在 stderr 记录实际后端和参数。仅有自举直接 LLVM 路径。链接失败不会重试其他后端。给定目标的构建先在目标目录内暂存，成功后才替换原有文件。命令不通过 shell 拼接。只运行可信源码和缓存目录中的程序。

## 本地项目与锁

```toml
[package]
name = "app"
version = "0.1.0"
entry = "src/main.lf"

[dependencies]
helper = { path = "../helper", version = "^1.0.0" }
```

```sh
build/native/lanflow-native pkg lock ../app
build/native/lanflow-native pkg check ../app --locked
build/native/lanflow-native ../app run --locked --offline --cache --verbose
```

[解析模块](../bootstrap/driver/manifest.lf)支持上面的 TOML 子集、单行字符串、注释和依赖内联表。包名限定 ASCII 字母、数字、下划线和连字符。未知配置明确拒绝。版本支持精确值、星号、同主版本下限和最低版本，按仓库 [pkg.py](../lanflow/pkg.py) 的约定检查。无显式路径时依次在 packages 子目录和相邻目录查找。仅从本地取依赖，`--offline` 表明这一意图。导入先查当前模块的同级路径，再查依赖优先排列的入口目录和包目录。

[锁生成](../bootstrap/driver/packages.lf)按宿主版本 1 格式写入清单、全部 .lf 文件的摘要和绝对根路径。原生检查会比较规范输出，除换行外对格式变化也敏感。移动包后应重新生成锁并复核。拒绝带链接的目录树。暂不支持任意 TOML、网络注册表、依赖别名或跨机器可移植锁。

## 缓存与外部接口

[缓存](../bootstrap/driver/cache.lf)以完整入口程序为单位。每次用前端的 `--deps` 重新解析实际导入图。键包含驱动、编译器、验证器、运行时及 ABI 版本、Clang 路径和文件摘要、版本、目标、优化参数、包快照和传递源文件。命中时检查复制后的二进制摘要。程序链接前后各检查一次构建键。修改包内未导入的 .lf 文件也可能使包缓存失效。当前尚无单函数或单模块目标文件的增量链接。

`--cache-dir` 指定目录并启用缓存。默认路径为工作目录下的 `.lanflow-cache`。仅支持本机 build、run、test。允许 `--runtime` 指定另一个运行时对象。可重复指定 `--c-src` 传入 .c、.o、.obj、.a，或用 `-l` 传本机库名。额外链接输入的传递头文件和系统库尚未建立完整指纹，此组合显式拒绝缓存。环境中的系统链接器及 SDK 发生变化时，应使用新缓存目录。

## 验证记录

初版 `198fa6c` 和工程版 `e21ec4b` 双平台各通过 575 项测试，4 项受 Zig 或 Wasmtime 缺失影响。两版各 138 行的[初版矩阵](matrix/phase53-198fa6c.csv)和[工程版矩阵](matrix/phase53-e21ec4b.csv)状态相同。直接 O0、O3 和解释器全通过。其他强制路径的拒绝见 CSV。对应运行时清单为[初版](matrix/runtime-198fa6c.csv)和[工程版](matrix/runtime-e21ec4b.csv)。底层 70 个入口签名一致。

`e21ec4b` 在 Windows 和 Linux 上均通过 14 项驱动、28 项工程、13 项模块检查。Windows 发现并修复了短路径导致的锁文件差异。工程测试覆盖宿主与原生驱动相互读取锁、版本和环依赖、缓存损坏、工具缺失、依赖签名修改、错误恢复和无关文件变更。执行以下脚本时 WORK 指向仓库外尚不存在的目录。16 个独立检查覆盖冷构建、缓存产物摘要、旧输出保留、重建和运行。初次清理断言误报了 CMake 递归枚举返回的正常目录，改为仅筛选临时目录名。原始记录在 `build/phase53/{windows-x86_64,linux-x86_64}/<短提交>/`。

```sh
cmake -DBUILD=build/native "-DWORK=/tmp/lanflow independent" -P bootstrap/check_offline.cmake
python -m bootstrap.check_driver --build build/native --output build/proof/driver.json
python -m bootstrap.check_projects --build build/native --output build/proof/projects.json
```

前一条只依赖本机工具。末两条用 Python 作对照测试。后续双代重建另见[引导链和复验](BOOTSTRAP_REPRODUCTION.md)。

Optional: [cross-module optimization with runtime bitcode (--lto)](NATIVE_RUNTIME_LTO.md).

### Explicit pipeline plan (experimental)

Use the same native frontend, driver and source as for the ordinary threaded
build. Without the switch, none of these commands selects a plan:

```sh
lanflow-native graph.lf emit-llvm --pipeline-plan --locations -o graph.ll
lanflow-native graph.lf build --pipeline-plan --opt 3 -o app
lanflow-native graph.lf run --pipeline-plan --opt 3 -- input
```

This is **require a proved plan**, not an automatic retry. The frontend must
certify the whole eligible domain. If it rejects the source, no output file is
installed; omit the switch to request the ordinary threaded backend. The driver
never replays a partially executed program on a different runtime. Plans use
the real LLVM module verifier via Clang, including emit-only. The normal
backend retains its own verifier. The build uses the existing runtime plus
`plan_runtime.o` from the same direct selfhost build; normal links exclude it.
For `--lto`, build the kit with `-DLTO_RUNTIME=ON`; both runtime modules are
linked as bitcode with the existing Clang target/version checks. The existing
LTO optimization-level restrictions are unchanged. Custom runtime/link inputs
and build caching are not supported for explicit plans. When moving a minimal
kit, include these additional host artifacts if plans are needed. Use
`--verbose` to see both the exact frontend mode and link inputs. POSIX process
exit status still exposes only the low byte of a program's Int32 return.

Alternatively, request `--pipeline-auto` rather than `--pipeline-plan`. This
is a compile-time choice, not a global default. Only the frontend's dedicated
checked-but-not-applicable result selects the ordinary compiler in a fresh
process. Syntax, type, borrow, verifier, tool, link, and runtime failures never
cause replay. Use `--verbose` to inspect selection and actual link arguments.
A supported plan still requires the plan host; an ordinary fallback does not.

### Explicit serial/parallel scheduling for proven pipeline plans

For a module with a supported v2 region, run the same source and arguments:

```sh
lanflow-native program.lf run --pipeline-plan --pipeline-schedule serial -- input
lanflow-native program.lf run --pipeline-plan --pipeline-schedule parallel -- input
```

A schedule requires exactly one of `--pipeline-plan` (strict) or
`--pipeline-auto` (fallback allowed). With no schedule the driver retains the
existing serial plan behavior; with neither option it retains ordinary threads.
Parallel targets only certified v2 regions; legacy-only/unproved programs cannot
be compiled as parallel plans. In auto mode, only frontend status 3 (checked,
not supported) causes a fresh ordinary-thread compilation. It does not choose a
schedule by workload name or estimated speed. A compiler/link failure or a
return from the application never triggers replay. The host may use the serial
executor if worker resources are unavailable before any callback has run.

Use `emit-llvm` to distinguish actual calls to `lf_plan_run_v2` and
`lf_plan_run_v2_parallel`; these are separate functions in the same bundled
host object (bitcode for LTO). A symbol declaration, or presence of an object
in a link line, does not establish how many workers actually ran. The existing
cache, custom runtime and LTO restrictions on explicit plan modes still apply.

### Experimental adaptive scheduling for v2 regions

```sh
lanflow-native program.lf run --pipeline-plan --pipeline-schedule adaptive -- input
```

This selects the adaptive ABI, not a guarantee of concurrency or higher speed.
The two decisions happen at different times:

1. At compile time, the frontend proves the region eligible. On a legacy-only
   or ineligible module, strict mode refuses to build; `--pipeline-auto` may
   use ordinary threads on the dedicated not-applicable status. It never retries
   a compiler, linker, or application failure.
2. For an eligible invocation, the emitted code calls `lf_plan_run_v2_adaptive`
   with the compiler's work descriptor. The bundled host chooses from certified
   executors before starting any callbacks. It does **not** time or replay the
   application to make this decision. In the absence of applicable calibration
   or sufficient evidence, the conservative executor is serial. This choice is
   inside the proved region; it is not the ordinary-thread compilation above.

In the current v1 host, **no platform profile is approved for automatic
parallel execution**. The Windows x86-64 and Linux x86-64 candidates did
not clear independent held-out validation, and other targets have no
profile. An eligible adaptive region therefore executes serially once.
This is a correctness-preserving fallback, not a guarantee of performance
parity with explicit serial or parallel mode. To request parallel execution
of a certified v2 region, use `--pipeline-schedule parallel` explicitly.

For a reproducible comparison, record the input, host/platform, compiler and
`plan_runtime.o` (or `.bc`) hashes. `--verbose` shows the compiler mode and
link inputs; `emit-llvm` exposes the actual adaptive call and its descriptor.
These static observations do not tell you how many workers ran. The driver
contains no workload names, machine thresholds, timing history, or user profile.
