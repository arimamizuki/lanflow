# LanFlow 澜语原型实现

这是课程设计报告中“澜语 LanFlow”语言的可运行原型。项目位于 D 盘独立目录 D:\LanFlowCourseProject\lanflow，当前版本实现了从源代码到解释执行的最小闭环。

## 已实现的语言能力

- UTF-8 词法分析，支持标识符、整数、Float64、Char、字符串、注释、关键字和运算符，包括 `elif` 分支关键字。
- 递归下降解析器与 Pratt 表达式解析器。
- AST 节点、record、enum、interface/impl 方法、字段访问、穷尽 match、闭包、模块导入、函数、变量、数组、范围 for、条件、while/do-while 循环、返回和函数调用。
- 静态类型检查，支持 Int32、Float64、Bool、Char、Text、Tuple<T...>、Array<T>、Map<K,V>、Channel<T>、Unit；泛型函数支持 `where T: Interface` 约束，循环外 `break/continue` 在检查阶段拒绝。
- const 不可变绑定、类型别名、显式 as 转换、泛型函数推导、effects 边界检查、FileCap 能力值、async/await、stage/pipeline 容量、重复边、环路和显式 feedback 边检查、Mutex/Atomic 并发原语、defer 清理、数组 Int32 下标、Float64 运算、Text/Char 拼接、record 字段读写、enum 穷尽匹配、Option/Result 错误传播和 Rust 风格 `?` 运算符。
- 基础所有权检查。send(q, value) 后 value 进入 moved 状态，后续使用会被拒绝。
- 解释器运行时，支持算术、数组遍历、channel、send、recv、非阻塞 select 表达式、case/default select 语句和公平轮询、close、spawn。
- 命令行入口、示例程序和 67 个单元测试。

性能对比采用 `benchmarks/BENCHMARK_PLAN.md` 中的固定协议，包含 C、Python、Rust 三个主对标实现，并提供 Go 扩展组；协议统一输入、编译参数、重复次数、输出哈希和原始 JSON 记录格式。当前仓库已完成协议与可复现实验约定，实测数字需要在目标机器上执行后再写入报告。

词法层已经保留报告规格中的扩展关键字，包括 module、import、record、enum、interface、match、stage、pipeline、effects、async、await、unsafe 和 capability 相关词。解析器和解释器目前执行基础函数、控制流、数组、record、enum、match、channel、spawn 和 moved 检查。

当前实现状态如下。

| 功能 | 状态 |
| --- | --- |
| 词法分析和扩展关键字 | 已实现 |
| 函数、变量、表达式和控制流 | 已实现 |
| 静态类型和基础 moved 检查 | 已实现 |
| channel、send、recv、close、spawn | 已实现 |
| record | 已实现声明、字面量、字段读写 |
| enum、match | 已实现无载荷枚举和穷尽分支 |
| interface/impl | 已实现基础方法合约和 receiver 调用 |
| 泛型 interface 约束 | 已实现 `where T: Interface` 调用点检查 |
| Option/Result、try/catch、`?` | 已实现构造器、unwrap、错误捕获和 Result 失败短路传播 |
| 闭包、函数值、module/import | 已实现基础闭包捕获和递归模块加载 |
| tuple、type alias、as | 已实现异构元组、常量下标、别名展开、环检测和数值显式转换 |
| Map | 已实现 `Map{key: value}` 字面量、键索引、可变更新、`map_get` 和 `map_contains` |
| interface/impl | 已实现基础方法合约和 receiver 调用 |
| stage/pipeline | 已实现声明、容量、重复边、环路和显式 feedback 边检查 |
| stage、pipeline、effects、capability | 已实现静态子集，运行时能力仍在扩展 |
| async、await | 已实现 Future 基础运行时 |
| deterministic replay | 规格已写，运行时待实现 |
| C11 后端 | 已实现标量函数和基础控制流 | `if`、`while`、`do-while`、赋值、`break/continue`、Int32/UInt* 标量可导出，复杂值 ABI 仍在扩展 |
| LLVM、WebAssembly 后端 | 设计中 | 共享类型检查结果和运行时 ABI 的接口已保留 |
| SSA 控制流 | 部分实现 | 嵌套 `if/else` 已生成 then/else/join 基本块和 phi，循环和所有权事实待加入 |

## 运行方式

~~~powershell
cd D:\autoCompileFuzz\lanflow
python -m unittest discover -s tests -v
python -m lanflow.cli examples\hello.lf check
python -m lanflow.cli examples\hello.lf run
python -m lanflow.cli examples\control_flow.lf run
python -m lanflow.cli examples\channel.lf run
python -m lanflow.cli examples\types_and_index.lf run
python -m lanflow.cli examples\record.lf run
python -m lanflow.cli examples\enum_match.lf run
python -m lanflow.cli examples\option_result.lf run
python -m lanflow.cli examples\result_question.lf run
python -m lanflow.cli examples\map_tuple.lf run
python -m lanflow.cli examples\generic_constraint.lf run
~~~

输出结果分别为 42、6、42，以及 types_and_index 示例的 `item=x`、`3.0`、`3`；record 示例返回 8，enum_match 示例打印 `ready` 并返回 1，option_result 示例捕获 `none` 并返回 9，result_question 示例验证 `?` 成功路径并返回 0，map_tuple 示例验证异构元组和映射更新并返回 42。Windows PowerShell 可以直接使用上述命令，不依赖第三方库。

导出基础标量子集的 C11 代码：

~~~powershell
python -m lanflow.cli examples\hello.lf emit-c
python -m lanflow.cli examples\hello.lf emit-ir
~~~

安装为命令行工具时，在项目目录执行：

~~~powershell
python -m pip install -e .
lanflow examples\hello.lf check
lanflow examples\hello.lf run
~~~

## 目录结构

~~~text
lanflow/
├─ lanflow/
│  ├─ token.py       Token、Span 和关键字
│  ├─ lexer.py       UTF-8 词法分析
│  ├─ ast.py         抽象语法树
│  ├─ parser.py      递归下降和 Pratt 解析
│  ├─ typesys.py     静态类型与所有权检查
│  ├─ interpreter.py 解释器和并发通道
│  ├─ compiler.py    parse、check、run 统一入口
│  └─ cli.py         命令行入口
├─ examples/         可运行示例
├─ tests/            单元测试
└─ pyproject.toml
~~~

## 代码扩展路线

1. 将所有权状态从函数内局部环境扩展到控制流图上的数据流分析。
2. 为 spawn 增加 move 捕获列表，并在编译期拒绝借用局部变量的任务。
3. 将 pipeline 声明连接到运行时调度器，并实现 feedback 队列的关闭和背压语义。
4. 为 C11 后端补充 record、channel、闭包 ABI，并接入 LLVM/WASM 目标。
5. 增加确定性 replay、可配置调度策略、错误恢复、格式化器和语言服务器协议适配。

## 设计与实现对应关系

报告中的词法规则对应 lexer.py，BNF 中的函数、声明、语句和表达式对应 parser.py，AST 对应 ast.py，类型和所有权规则对应 typesys.py，通道的 send/recv 状态转换对应 interpreter.py。这样可以从报告中的形式规则直接定位到实现代码。
