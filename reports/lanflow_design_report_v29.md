# 澜语 LanFlow 程序设计语言设计报告

## 摘要

本文设计一门面向数据处理与并发服务的静态类型程序设计语言“澜语（LanFlow）”。澜语的核心目标是把安全并发、可预测的资源管理和可读的错误处理放在同一套语言规则中，使程序员能够在接近 C 语言性能的前提下，减少悬空指针、数据竞争和错误传播不清晰等问题。报告从设计背景、范型选择、语法与词法、抽象语法树、类型与所有权、控制流、对象、闭包、并发、语义规则、实现差异以及验证测试等方面给出完整方案。报告选取 C 作为经典对标语言，重点比较内存别名、错误处理和并发通信三个机制。澜语采用“默认不可变、唯一可变、消息传递”的设计，并提出三项面向数据流程序的机制：带容量证明的数据流管线、显式效果能力类型、可确定性重放的并发运行时。编译器将源程序转换为带类型信息的 SSA 中间表示，再生成 LLVM 或 C11 目标代码。通过类型保持、进展性和无数据竞争性质的示例证明，说明设计规则如何支撑可靠实现。

关键词　程序设计语言；静态类型；所有权；消息传递；形式语义；编译器

## 1 新定义语言的背景和目标

### 1.1 问题背景

课程中的优秀设计报告通常先从真实语言的痛点出发，再给出语法、语义和实现上的闭环。GPJ 手册展示了以 Go 为基础、围绕异常、切片、枚举和泛型做定向改造的路径。澜语沿用这种“明确设计动机、给出可执行规则、最后安排验证”的方法，但把重点放在数据处理程序中最常见的两个风险上：资源和别名管理，以及多线程之间的共享可变状态。

C 的优点是抽象成本低、运行时小、接口稳定，适合系统编程。它把指针、数组和线程等能力交给程序员，代价是很多约束只能在代码评审或运行时暴露。现代语言往往在安全性和性能之间做取舍。澜语希望保留 C 的可预测布局和本地调用能力，同时让编译器在编译期检查“谁拥有一块可变数据”和“哪个任务可以发送它”。

### 1.2 设计目标

澜语有五个设计目标。

1. 安全并发。普通程序只能通过有界通道或只读共享数据通信。可变数据在任一时刻只有一个所有者，发送后发送方立即失去访问权。
2. 显式错误。可能失败的函数返回 Result<T, E>，调用方可使用 try 传播错误，也可用 match 分支处理。异常只用于不可恢复的边界错误。
3. 低运行时负担。基本数值、记录和唯一数组不需要垃圾回收。不可变值允许引用计数或静态提升，内存释放由编译器插入 drop。
4. 可读且可实现。语法使用熟悉的花括号和关键字，编译器分为词法、语法、类型检查、所有权检查、优化和代码生成阶段。
5. 便于教学和迁移。提供 C ABI、显式 unsafe 区域和清晰诊断，允许从 C 逐步迁移，而不是要求一次性更换整个工具链。

### 1.3 基础范型与设计准则

澜语采用静态类型的命令式语言作为基础范型，吸收函数式语言的代数数据类型和模式匹配，吸收并发语言的轻量任务与通道。对象模型使用“记录加接口”，不提供隐式继承。设计准则包括：默认行为应当安全；需要付出运行时成本的机制必须可见；语义规则优先于语法便利；每个编译器诊断都应指出责任变量、发生位置和修复方向。


### 1.4 名称与词源

语言名称“澜语”取数据流动和程序执行流之意，英文名 LanFlow 由 Language 与 Flow 组合而成。名称对应本语言的核心设计重点，即在明确所有权的前提下表达数据流、任务流和控制流。


### 1.5 澜语的创新点与优越性

澜语的创新不在于重新发明 if、函数或数组，而在于把数据流程序中通常依赖运行时约定的三个问题交给编译器检查。

**第一，带容量证明的数据流管线。** 传统 channel 只描述“能否通信”，不描述一条管线是否可能无限积压。澜语增加 stage 和 pipeline 声明，阶段接口包含输入类型、输出类型和缓冲容量。编译器检查相邻阶段类型一致、每个缓冲区有界、循环边必须显式标为 feedback，并为每个阶段生成背压路径。这样可以在部署前发现类型接错、无界缓存和无法关闭的管线。

**第二，效果能力类型。** 传统函数签名通常只能看到参数和返回值，文件、网络和终端访问隐藏在全局库中。澜语把效果写入函数签名，并要求调用方持有对应能力令牌。没有 FileCap 的函数不能打开文件，没有 NetCap 的函数不能建立网络连接。效果可以沿调用链静态传播，测试时可注入假的能力实现。

**第三，可确定性重放。** 多线程错误通常难以复现。澜语运行时为每个任务和通道事件分配逻辑编号，测试模式使用确定性调度器记录事件序列。发生失败时，replay 文件可以重现相同的任务交错，而不依赖操作系统线程调度。这使并发测试从“偶尔失败”变成可以回放的证据。

这三项机制共同形成澜语的设计识别度。与 C 相比，澜语把缓冲边界、外部能力和并发时序写入程序规格。与 Python 相比，澜语把关键数据结构和并发边界交给静态检查，而不是完全依赖运行时约定。与 Rust 相比，澜语在所有权之外增加了数据流拓扑和效果能力检查，直接面向服务管线的可验证性。

~~~text
stage parse(input: Channel<Text>, output: Channel<Row>)
    capacity 32 effects {cpu} {
    for text in input {
        send(output, parse_row(text)?)
    }
}

pipeline ingest {
    source Text -> parse -> validate -> sink Row
    policy bounded deterministic
}
~~~


### 1.6 目标场景与需求矩阵

澜语的设计选择来自三个具有不同约束的场景。日志处理要求输入速率变化时能够背压，不能因瞬时流量导致内存无限增长。工业采集要求外部设备访问权限明确，错误可以追踪到具体设备和采集周期。渲染任务要求大量独立任务并行执行，同时能够重放某次错误的任务交错。

| 需求 | 日志管线 | 工业采集 | 渲染任务 | 澜语机制 |
| --- | --- | --- | --- | --- |
| 输入类型稳定 | 文本到结构化记录 | 设备帧到测量值 | 场景到图块 | stage 类型接口 |
| 流量波动 | 高峰时阻塞上游 | 采集端不能丢帧 | 任务队列可限流 | 有界 channel |
| 外部资源 | 文件与网络 | 串口、文件、时钟 | GPU 或文件 | effects 与 capability |
| 并行执行 | 多解析器 | 多设备任务 | 多图块任务 | spawn 与 send |
| 错误复现 | 异常日志样本 | 设备偶发超时 | 线程竞争错误 | deterministic replay |
| 资源释放 | 文件句柄 | 设备句柄 | 缓冲区 | drop 与 defer |

需求矩阵直接约束语言设计。每一个机制都必须回答三个问题。它在源代码中如何表达，编译器如何检查，运行时如何保持同样的语义。

## 2 语法设计

### 2.1 源文件与词法

源文件使用 UTF-8 编码，区分大小写。行注释以 // 开始，块注释使用 /* ... */，注释不能嵌套。标识符允许 ASCII 字母、数字和下划线，首字符不能为数字。关键字保留如下：

module import as let var fn record enum interface impl match if else for in while break continue return defer spawn channel send recv select try catch unsafe async await true false

整数支持十进制和十六进制，浮点数支持小数和指数形式，字符串使用双引号并支持 \n、\t 和 Unicode 转义。词法分析器将字符流转换为带位置的 Token。典型 Token 包括 IDENT、INT_LIT、TEXT_LIT、FN、ARROW、LBRACE、RBRACE、ASSIGN、EQ 和 PIPE。关键字在扫描阶段直接归类，因此 fn 不会被当作普通标识符。

### 2.2 类型与声明

内置类型为 Bool、Char、Int32、Int64、Float64 和 Text。复合类型包括异构元组 Tuple<T1, T2>、数组 Array<T>、映射 Map<K, V>、可选值 Option<T>、错误值 Result<T, E> 和通道 Channel<T>。当前原型已经实现 Tuple 的字面量、类型检查和常量下标，以及 Map 的字面量、键索引、可变更新和安全查询函数 `map_get`、`map_contains`；带载荷枚举和动态切片仍属于后续后端阶段。典型的数据建模代码如下：

~~~lanflow
let pair: Tuple<Int32, Text> = (42, "answer")
var counts: Map<Text, Int32> = Map{"ok": 1}
counts["ok"] = counts["ok"] + 1
~~~

记录使用字段名描述数据布局，枚举可以携带数据：

~~~text
record User {
    id: Int64
    name: Text
}

enum Result<T, E> {
    Ok(T)
    Err(E)
}
~~~

变量声明分为不可变绑定 let 和可变绑定 var。类型可以显式写出，也允许在不改变所有权规则的情况下进行局部推断：

~~~text
let n: Int32 = 3
var total: Int64 = 0
~~~

函数签名写出参数类型、返回类型和效果集合。效果集合用于标记输入输出、异步等待和不安全操作，例如 fn read(path: Text) -> Result<Text, IoError> effects {io}。

### 2.3 BNF 语法

下面给出程序主体、声明、语句和表达式的核心 BNF。方括号表示可选项，花括号表示重复。

~~~text
<program> ::= { <decl> }
<decl> ::= <fn-decl> | <record-decl> | <enum-decl> | <interface-decl>
<fn-decl> ::= "fn" IDENT [ "<" IDENT { "," IDENT } ">" ] "(" [ <params> ] ")" "->" <type> [ <where-clause> ] <block>
<where-clause> ::= "where" IDENT ":" IDENT { "," IDENT ":" IDENT }
<params> ::= <param> { "," <param> }
<param> ::= IDENT ":" <type>
<block> ::= "{" { <stmt> } "}"
<stmt> ::= <let-stmt> | <assign-stmt> | <if-stmt> | <for-stmt>
         | <return-stmt> | <spawn-stmt> | <expr-stmt>
<let-stmt> ::= ("let" | "var") IDENT [ ":" <type> ] "=" <expr>
<if-stmt> ::= "if" <expr> <block> [ "else" <block> ]
<for-stmt> ::= "for" IDENT "in" <expr> <block>
<expr> ::= <literal> | IDENT | <call> | <binary> | <match-expr>
<call> ::= IDENT "(" [ <args> ] ")"
<binary> ::= <expr> <op> <expr>
<type> ::= IDENT | "Tuple" "<" <type-list> ">" | "Array" "<" <type> ">" | "Result" "<" <type> "," <type> ">"
<type-list> ::= <type> { "," <type> }
~~~

表达式使用 Pratt 解析器处理优先级，声明和语句使用递归下降解析。解析器在缺少分号、括号或右花括号时采用同步点恢复，继续报告后续错误，避免一次小错误只得到一条诊断。

### 2.4 抽象语法树

解析器不保留多余的括号和分隔符，而是生成带源位置的抽象语法树。以 let z = f(x + 1) 为例，树结构为：

~~~text
Let(name=z)
 └── Call(name=f)
     └── Binary(op=+)
         ├── Name(x)
         └── Int(1)
~~~

AST 节点分为声明、语句、表达式和类型四类。类型检查阶段在节点上附加推导类型、可变性和效果集合。后续所有权检查只读取带注释的 AST，不重新解析源文本，保证诊断位置一致。

### 2.5 编译方式与跨平台

编译器前端完成 UTF-8 解码、词法分析、语法分析和名称解析，中端依次执行类型检查、所有权检查、效果检查和 SSA 转换，后端可选择 LLVM、C11 或 WebAssembly。默认目标为本地机器码。运行时只包含通道、任务调度、错误对象和边界检查支持，平台相关部分通过统一接口封装。C ABI 入口使用 extern "C" 声明，字符串和数组跨边界时必须显式给出长度和释放函数。


### 2.6 模块、包和宿主互操作

参考范例中对模块、宿主语言接口和跨平台实现的处理，澜语把模块边界纳入语法。文件顶部可以写 module，使用 import 引入公开符号，private 符号默认只在本模块可见。包管理器记录模块版本、目标平台和编译特性，构建时生成锁定文件，避免依赖漂移。

~~~text
module image.pipeline
import std.io as io
import c.math as cmath

pub fn normalize(x: Float64) -> Float64 {
    return cmath.sqrt(x * x)
}
~~~

extern fn 只允许在显式的 unsafe 模块中声明。跨语言函数必须给出 C ABI、参数布局和所有权约定。Text 与 Array 不直接作为裸指针传给 C，编译器要求转换为指针加长度的视图，并由原语言侧负责释放。

### 2.7 完整语法覆盖矩阵

为了避免只定义基础语法而忽略工程设施，澜语规格还覆盖模块、函数默认参数、关键字传参、数组切片、记录字段、枚举构造、接口实现、闭包、迭代器、协程、错误传播和资源清理。第一版编译器按照“基础表达式和控制流、数据类型、模块和互操作、并发和协程、优化后端”的顺序实现。每个语法特性都必须同时拥有词法规则、AST 节点、类型规则、运行时行为和至少一个运行实例。


### 2.8 词法规格表

| 类别 | 规则 | 示例 | 错误处理 |
| --- | --- | --- | --- |
| 标识符 | 字母或下划线开头，后接字母、数字或下划线 | parse_row、x2 | 非法字符位置报错 |
| 整数 | 十进制或 0x 开头的十六进制 | 42、0xff | 溢出在类型检查报告 |
| 浮点 | 数字、小数点和可选指数 | 3.14、1e-3 | 缺少数字报词法错误 |
| 字符串 | 双引号包围，支持转义 | "line\n" | 未闭合字符串报起始位置 |
| 注释 | // 行注释，/* */ 块注释 | // note | 块注释未闭合报起始位置 |
| 关键字 | 由关键字表优先识别 | fn、stage、pipeline | 不能作为普通名称 |
| 运算符 | 最长匹配 | ->、>=、&& | 单字符回退 |
| 分隔符 | 括号、花括号、逗号、分号 | { } ( ) , | 交给语法分析器 |

Token 数据结构包含 kind、lexeme、line、column 和 length。词法器采用最长匹配策略，先尝试双字符运算符，再识别单字符运算符。错误恢复跳过当前未知字符并继续扫描，只有字符串和块注释缺少终止符时才终止当前文件的扫描。

### 2.9 扩展 EBNF

~~~text
program        ::= { top_decl } EOF
top_decl       ::= fn_decl | record_decl | enum_decl | interface_decl
                 | stage_decl | pipeline_decl | import_decl
fn_decl        ::= "fn" IDENT "(" [ param_list ] ")" "->" type effect_spec block
stage_decl     ::= "stage" IDENT "(" param_list ")" capacity_spec effect_spec block
pipeline_decl  ::= "pipeline" IDENT "{" pipeline_item* "}"
pipeline_item  ::= [ "feedback" ] IDENT "->" IDENT | "buffer" IDENT "=" INT
                 | "policy" ("bounded" | "deterministic" | "feedback")
record_decl    ::= "record" IDENT "{" field_decl* "}"
enum_decl      ::= "enum" IDENT type_params? "{" variant_decl* "}"
interface_decl ::= "interface" IDENT "{" fn_signature* "}"
import_decl    ::= "import" qualified_name ["as" IDENT]
param_list     ::= param { "," param }
param          ::= IDENT ":" type
field_decl     ::= IDENT ":" type
variant_decl   ::= IDENT ["(" type_list ")"]
type           ::= primitive | qualified_name | type_constructor
                 | "(" type_list ")" | "fn" "(" type_list ")" "->" type
type_constructor ::= IDENT "<" type_list ">"
type_params    ::= "<" type_param { "," type_param } ">"
type_param     ::= IDENT [":" qualified_name]
effect_spec    ::= ["effects" "{" effect { "," effect } "}"]
effect         ::= "io" | "net" | "clock" | "unsafe" | "spawn" | "cpu"
capacity_spec  ::= ["capacity" INT]
block          ::= "{" { statement } "}"
statement      ::= let_stmt | var_stmt | assign_stmt | if_stmt | while_stmt
                 | for_stmt | return_stmt | spawn_stmt | defer_stmt | expr_stmt
let_stmt       ::= "let" IDENT [":" type] "=" expr terminator
var_stmt       ::= "var" IDENT [":" type] "=" expr terminator
if_stmt        ::= "if" expr block ["else" block]
while_stmt     ::= "while" expr block
for_stmt       ::= "for" IDENT "in" expr block
spawn_stmt     ::= "spawn" ["move" capture_list] block
return_stmt    ::= "return" [expr] terminator
defer_stmt     ::= "defer" block
expr           ::= literal | IDENT | array | call | lambda | match_expr
                 | unary | binary | field | index | expr "?"
lambda         ::= "|" [param_list] "|" block
match_expr     ::= "match" expr "{" match_arm+ "}"
match_arm      ::= pattern "=>" expr [","]
pattern        ::= IDENT | literal | IDENT "(" pattern_list ")" | "_"
terminator     ::= ";" | NEWLINE
~~~

## 3 涉及范型的设计

### 3.1 控制流

if 的条件必须为 Bool。match 必须覆盖枚举的全部构造，编译器可以为 _ 分支发出“过宽匹配”的可选警告。for x in collection 通过迭代器接口工作，迭代器的可变性与集合一致。while 保留给需要手工控制条件的场景。条件表达式不自动把整数转换为布尔值，避免 C 中常见的隐式真值错误。

~~~text
match reply {
    Ok(value)  => print(value)
    Err(error) => log(error)
}
~~~

### 3.2 记录、接口与对象

澜语没有类继承。record 描述数据，interface 描述一组方法，impl 为记录提供实现：

~~~text
interface Printable {
    fn print(self: &Self)
}

impl Printable for User {
    fn print(self: &Self) {
        io.write(self.name)
    }
}
~~~

&Self 是只读借用，调用期间不能修改记录。需要修改时写 &mut Self，但同一作用域内不能同时存在读借用和可变借用。动态分派只在接口对象出现时发生，普通泛型函数默认单态化为静态调用。

### 3.3 泛型

泛型参数可以附带接口约束。排序函数示例如下：

~~~text
fn max<T>(a: T, b: T) -> T where T: Ordered {
    if a > b { return a } else { return b }
}
~~~

编译器对常用类型进行单态化，生成 max_Int32、max_Float64 等专门版本。需要代码体积可控时，用户可使用接口对象进行一次动态分派。泛型约束在实例化前检查，错误信息会同时显示缺少的接口方法和调用位置。

### 3.4 闭包

闭包写作 |x| expression 或 |x| { block }。捕获默认为只读借用，move 表示把捕获变量的所有权转移到闭包中：

~~~text
let factor = 2
let twice = |x: Int32| x * factor
let task = move |data: Array<Int32>| sum(data)
~~~

闭包类型包含参数、返回值和捕获集合。当前原型对 spawn 采用保守规则：普通可变绑定不能被任务捕获，Channel、Mutex、Atomic 等同步对象可以跨任务共享；完整 move 捕获语法和独立任务环境仍属于后续实现。

### 3.5 并发机制

并发的基本单位是任务。channel<T>(capacity) 创建有界通道，spawn move 启动一个独立任务。send 会转移消息的所有权，recv 获得一份新的所有权：

~~~text
fn worker(input: Channel<Packet>, output: Channel<Report>) {
    for packet in input {
        let report = analyze(packet)
        send(output, report)
    }
}

fn main() {
    let jobs = channel<Packet>(32)
    let reports = channel<Report>(32)
    spawn move jobs, reports { worker(jobs, reports) }
    send(jobs, Packet::from_file("a.dat")?)
    let first = recv(reports)?
    io.write(first.summary)
}
~~~

通道关闭后，recv 返回 Option<T>。当前原型已经实现 `select(channel) -> Option<T>`、`select([channel_a, channel_b]) -> Option<T>` 的非阻塞轮询路径，以及带 `case value = recv(channel) => { ... }` 和 `default` 的分支式 select 语句。相同通道集合使用轮询游标，避免固定首项造成饥饿。澜语不允许普通变量被两个任务同时可变访问。若确实需要共享状态，必须使用 shared<T>，并通过 with_lock 在闭包内访问。锁的保护范围由闭包边界决定，不能把锁内借用带出闭包。

### 3.6 错误与资源释放

可能失败的操作返回 Result。问号操作符 `?` 等价于检查 Ok 或立即返回 Err，但不会吞掉错误。当前实现要求 `?` 的操作数是 `Result<T,E>`，并要求所在函数返回 `Result<_,E>`；成功路径取出 T，失败路径通过内部传播信号越过当前函数边界。这条规则把 Rust 的简洁错误传播和澜语已有的显式错误类型结合起来，同时保留静态可检查的错误类型。defer 注册当前作用域结束时执行的清理动作，编译器也会为唯一资源自动生成 drop。不可恢复的内部错误使用 panic，只能在程序边界被捕获并记录。


### 3.7 函数式特性、迭代器与用户态协程

闭包之外，澜语提供迭代器和管道表达式，用于表达数据处理流程。迭代器只要求实现 next 方法，for 会在编译期展开为重复调用。管道操作符 |> 将左侧结果作为右侧函数的第一个参数，保持普通函数调用语义，不引入隐式线程。

~~~text
let result = [1, 2, 3, 4]
    |> map(|x: Int32| x * 2)
    |> filter(|x: Int32| x > 4)
~~~

需要主动挂起的任务可以声明 async fn，并使用 await 等待异步结果。async 函数编译为状态机，挂起点保存局部变量和下一条状态编号。spawn 负责调度任务，channel 负责通信，二者分开定义以便在单线程事件循环和多线程运行时之间切换。


### 3.8 数据流管线与背压语义

stage 是带有输入通道、输出通道和容量参数的函数。pipeline 只允许连接类型匹配的 stage。对每条边 e，编译器记录容量 cap(e) 和元素类型 T(e)，并检查相邻端点满足 T(out)=T(in)。当下游缓冲区满时，send 进入阻塞状态，阻塞会沿管线向上游传播，禁止运行时偷偷创建无界队列。

管线的静态检查可以表达为：

~~~text
well_typed(Pipeline) iff
    forall edge (u -> v), OutType(u) = InType(v)
    and forall edge e, cap(e) > 0
    and every cycle is marked feedback
~~~

关闭语义从 source 向 sink 传播。一个阶段正常结束后关闭自己的输出通道，消费者读取到 None 后完成收尾。编译器据此生成关闭顺序和资源释放路径。

### 3.9 效果能力类型

效果集合描述函数可能产生的外部影响，能力令牌描述调用者是否被授权产生该影响。两者必须同时满足：函数声明 effects {io} 只表示它可能执行 IO，调用环境还必须存在 FileCap 或 TerminalCap。能力是线性资源，不能复制给两个不相关的安全域。

~~~text
fn load(path: Text, cap: FileCap) -> Result<Text, IoError>
    effects {io} {
    return cap.read(path)
}
~~~

测试代码可以传入 MemoryFileCap，生产代码传入 OsFileCap。编译器因此能够区分“函数有 IO 代码”和“当前调用确实有权访问 IO”。

### 3.10 确定性重放

运行时为 spawn、send、recv、close 和锁竞争事件分配递增的逻辑编号。普通模式使用工作窃取调度器，replay 模式按照 trace 文件中的事件编号选择下一个可运行任务。重放文件只保存任务编号、事件类型和通道编号，不保存业务数据，既便于复现也减少敏感数据泄露。


### 3.11 类型系统与诊断规则

澜语类型分为值类型、资源类型和能力类型。Int32、Bool、Float64、Text 和 Tuple<T...> 是值类型。Channel<T>、FileCap 和 NetCap 是资源或能力类型，默认采用线性使用规则。Tuple<T...> 采用不可变值语义，Array<T> 在不可变绑定中可以共享，在可变绑定中必须保持唯一可变访问。

| 类型类别 | 例子 | 默认行为 | 关键诊断 |
| --- | --- | --- | --- |
| 标量值 | Int32、Bool | 复制 | 算术操作数不匹配 |
| 不可变容器 | Text、Array<T> | 只读共享 | 写入只读借用 |
| 唯一资源 | Channel<T>、File | 移动和销毁 | use after move |
| 能力令牌 | FileCap、NetCap | 线性传递 | 缺少 capability |
| 函数值 | fn(A)->B | 闭包捕获检查 | 捕获生命周期不足 |

类型推导只在局部绑定和泛型实例化中启用。跨函数边界必须写出参数和返回类型，确保接口稳定。错误信息至少包含期望类型、实际类型、源位置和一个修复建议。

~~~text
error E203 at line 7:18
cannot use moved binding packet
packet was moved by send(out, packet) at line 6:9
suggestion: create a copy with packet.clone() or use a new binding
~~~

控制流合并使用环境交集规则。只有在所有到达分支都保持 Owned 的变量，才能在分支之后继续使用。某个分支将 x 移动而另一个分支保留 x 时，合流状态为 MaybeMoved，后续使用必须显式重新绑定。

## 4 典型语言机制的语义证明

### 4.1 类型判断与所有权状态

用判断式 Γ; Ω ⊢ e : T ▷ ε 表示在环境 Γ 和所有权状态 Ω 下，表达式 e 具有类型 T，并产生效果集合 ε。Ω 记录每个变量是 Owned、Borrowed、Moved 还是 Shared。变量使用规则为：

~~~text
Γ(x)=T, Ω(x)=Owned
———————————————  T-Use
Γ;Ω ⊢ x:T ▷ ∅   Ω'(x)=Moved
~~~

对于只读借用，所有权状态保持不变，但借用的生命周期不得超过来源变量。可变借用规则要求同一时间不存在其他借用：

~~~text
Ω(x)=Owned, no active borrow of x
——————————————————————————————  T-MutBorrow
Γ;Ω ⊢ &mut x:&mut T ▷ ∅
~~~

赋值规则要求左值可变且右值类型一致。由于 Moved 状态不能再次通过 T-Use 使用，悬空或重复释放在类型检查阶段被拒绝。

### 4.2 通道发送的语义

发送操作的类型规则为：

~~~text
Γ;Ω ⊢ q:Channel<T> ▷ ∅      Γ;Ω ⊢ v:T ▷ ∅
——————————————————————————————————————  T-Send
Γ;Ω ⊢ send(q,v):Unit ▷ {channel}
Ω'(v)=Moved
~~~

运行时配置写成 <H, P, q, v>，其中 H 是堆，P 是任务集合。发送转换为：

~~~text
<H, P1 | send(q,v), Q>  →  <H, P1, Q | q:=q·v>
~~~

当通道未满时，消息进入队列；通道已满时，发送任务挂起。接收规则把队首消息转移给接收任务：

~~~text
<H, P1 | let x=recv(q), Q | q:=v·R>
→ <H, P1 | let x=v, Q | q:=R>
~~~

### 4.3 类型安全性质

定理 1，保持性。若 Γ;Ω ⊢ e:T 且 <H,P,e> → <H',P',e'>，则存在 Ω' 使得 Γ;Ω' ⊢ e':T。证明按求值规则归纳。赋值只替换同类型值，函数调用使用已经检查过的参数类型，发送和接收分别改变消息队列和变量所有权，不改变表达式的结果类型。

定理 2，进展性。若闭表达式 e 具有类型 T，则 e 已经是值、可以继续一步求值，或处于显式的阻塞状态。阻塞只可能来自空通道、满通道或等待锁。不存在把整数当作函数、把文本当作通道等未定义状态。

### 4.4 无数据竞争说明

假设任务间可变数据只能通过 send、recv 或 with_lock 访问。send 之后发送方变量为 Moved，接收方在获得消息后成为唯一 Owned 持有者。若使用 shared<T>，任何读写都必须在同一把锁的闭包内完成。因此两个任务不能同时持有同一可变位置的写权限。由此可得，满足类型检查的程序不会产生由普通变量别名引起的数据竞争。该结论不覆盖 unsafe 区域，unsafe 代码必须单独审计。


### 4.5 指称语义补充

为了使语义证明不只依赖操作步骤，澜语把程序状态定义为环境、存储和控制结果的三元组。环境 rho 将变量映射到地址，存储 sigma 将地址映射到值，控制结果 k 可以是正常值、返回值或错误值。

~~~text
Env     rho  = Name -> Addr
Store   sigma = Addr -> Value
Result  k    = Normal(Value) | Return(Value) | Error(Error)

[[x]] rho sigma = sigma(rho(x))
[[let x = e]] rho sigma =
    let a = fresh(sigma) in (rho[x -> a], sigma[a -> [[e]] rho sigma])
[[e1 + e2]] rho sigma = [[e1]] rho sigma + [[e2]] rho sigma
~~~

函数的指称是参数值到控制结果的映射。try 先求出被调用表达式，若结果为 Error 则沿当前函数的错误出口返回，否则继续使用成功值。send 的指称除了更新通道队列，还将发送变量标记为 Moved。该定义与前面的操作语义一致，因此实现可以用解释器验证，再用 SSA 后端保持相同结果。


### 4.6 创新机制的安全性

对于管线，若 pipeline 通过类型和容量检查，则每条消息只能进入声明的下游通道，且每个队列容量有限，因此不会因为语言运行时自动扩容而失去背压边界。对于效果能力，若函数调用满足效果集合和能力环境的匹配关系，则没有 FileCap 的代码无法构造文件操作。对于重放，调度器在相同初始状态和相同 trace 下选择相同的事件序列，因此程序结果与第一次失败执行一致，允许测试比较两个执行的状态差异。


### 4.7 语义规则总表

以下规则补充表达式、作用域、资源和管线的语义。它们采用带环境和存储的判断式，便于解释器和后端使用同一份规格。

~~~text
T-Int       Γ;Ω ⊢ n : Int32
T-Bool      Γ;Ω ⊢ true : Bool
T-Name      Γ(x)=T, Ω(x)=Owned -> Γ;Ω ⊢ x:T
T-Add       Γ;Ω ⊢ e1:Int32, Γ;Ω ⊢ e2:Int32 -> Γ;Ω ⊢ e1+e2:Int32
T-If        Γ;Ω ⊢ c:Bool, Γ;Ω ⊢ s1:Unit, Γ;Ω ⊢ s2:Unit -> Γ;Ω ⊢ if c s1 else s2:Unit
T-Call      Γ(f)=(T1...Tn)->R, Γ;Ω ⊢ ei:Ti -> Γ;Ω ⊢ f(e1...en):R
T-Let       Γ;Ω ⊢ e:T -> Γ,x:T;Ω[x=Owned] ⊢ let x=e
T-Move      Ω(x)=Owned -> Ω'(x)=Moved
T-Borrow    Ω(x)=Owned -> Ω'(x)=Borrowed
T-Send      Γ;Ω ⊢ q:Channel<T>, Γ;Ω ⊢ v:T -> Ω'(v)=Moved
T-Recv      Γ;Ω ⊢ q:Channel<T> -> Γ;Ω ⊢ recv(q):Option<T>
T-Stage     Out(u)=T, In(v)=T, cap(e)>0 -> well_typed(u->v)
T-Effect    effect(e) subset capability(Γ) -> Γ;Ω ⊢ e
T-Replay    same initial state + same trace -> same scheduler choices

E-Add       <H,P,e1> -> <H,P,e1'> => <H,P,e1+e2> -> <H,P,e1'+e2>
E-Send      q not full => enqueue(q,v), sender becomes Moved
E-Recv      q=v::rest => dequeue(q), bind receiver to v
E-Block     q full => sender waits on q
E-Close     close(q) => future recv(q) returns None after queue drains
E-Drop      scope exit => drop resources in reverse acquisition order
E-Spawn     spawn b => create task id and schedule b
~~~

## 5 与 C 语言在实现上的差异

### 5.1 语言差异

C 允许隐式整数到布尔转换、任意指针转换和手工 malloc/free。澜语要求条件为 Bool，指针能力被拆成只读借用、可变借用和显式 unsafe 指针，资源释放由所有权和 defer 协同完成。C 的错误通常通过返回值、全局变量或 errno 传递，澜语用 Result<T,E> 把成功值和错误值放在同一个类型中。

C 的线程库通常以共享内存和锁为中心，正确性依赖程序员遵守约定。澜语把消息传递放到语法和类型系统中，通道容量也成为程序的一部分。C 的结构体布局强调 ABI 稳定，澜语记录默认按声明顺序布局，需要跨语言时可标注 repr(C)。

### 5.2 运行差异

对纯数值循环，澜语的所有权检查在编译期完成，生成的机器码可与等价 C 代码接近。不可变文本和动态数组可能引入引用计数或边界检查，编译器可以在循环中消除已证明安全的检查。通道和任务需要运行时调度，单次通信成本高于直接写共享内存，但换来清晰的阻塞语义和更少的锁竞争。澜语的后端可以生成 C11 作为可移植的中间目标，再交给现有 C 编译器完成平台优化。

### 5.3 实现流水线

实现分为六层：词法器、递归下降与 Pratt 解析器、名称和类型检查器、所有权与效果检查器、SSA 优化器、LLVM/C11 后端。前端错误使用统一诊断结构，包含文件、行列、错误码、主消息和建议。中端将 send、recv、spawn 降级为运行时调用，将 defer 展开为作用域退出块。后端为每个拥有堆资源的值插入移动标记和释放路径，并在异常或提前返回时沿反向顺序执行清理。



### 5.4 函数重载

澜语允许同一模块内按参数类型进行有限函数重载，例如 print(Int32) 与 print(Text)。重载解析只使用函数名、参数个数和静态参数类型，不允许根据返回值选择重载，也不允许隐式数值转换。编译器在类型检查阶段把重载名称改写为唯一内部名称，避免运行时分派开销。

### 5.5 内存模型

澜语采用所有权加借用的内存模型。栈上的局部值随作用域结束释放，堆上的 Array、Text 和 Channel 由运行时对象管理。唯一所有者可以移动值，只读借用可以复制引用，可变借用在作用域内排他存在。unsafe 区域可以使用裸指针，但必须显式标注边界，不能把裸指针直接发送到普通任务。

### 5.6 终端交互和宏系统

标准库提供 io.read_line、io.write 和 io.clear 等终端接口，终端能力通过 effects {io} 标记。宏系统只提供语法树级的声明宏，不进行字符串替换。宏在类型检查之前展开，并保留原始调用位置，展开结果必须再次经过词法、语法和类型检查。这样既保留代码生成能力，也避免 C 式宏造成的优先级和类型错误。

### 5.7 运行时和后端映射

解释器运行时以 Value、Environment、Store 和 Scheduler 为核心。编译器后端将变量绑定映射为 SSA 值，将 if 和 while 映射为基本块，将函数调用映射为 call，将 defer 映射为反向清理块，将 channel 映射为运行时库函数。数组和 Text 在边界检查已被证明冗余时可以消除检查，否则保留显式的越界失败路径。

后端提供 LLVM、C11 和 WebAssembly 三种目标。LLVM 目标用于本地性能，C11 目标用于验证和移植，WebAssembly 目标用于浏览器和教学沙箱。所有后端共享同一个类型检查和所有权检查结果，避免解释器和编译器出现不同语义。


### 5.9 创新机制的实现代价与收益

管线检查增加了编译器中的拓扑分析，但不增加普通函数的运行时开销。效果能力在安全模式下是一个轻量句柄，优化后可内联为普通指针或表索引。确定性重放只在测试模式记录事件，生产模式关闭日志后不影响任务调度。与无界消息队列相比，有界管线可能更早暴露吞吐不足，但这正是设计希望保留的可观测性。

| 机制 | 传统实现 | 澜语设计 | 主要收益 |
| --- | --- | --- | --- |
| 管线缓存 | 运行时动态扩容 | 编译期容量与拓扑检查 | 背压边界可证明 |
| 外部资源 | 全局库或约定 | 效果与能力令牌 | 权限可审计、测试可替换 |
| 并发故障 | 依赖日志和偶然复现 | 事件 trace 与确定性 replay | 失败可重现 |


### 5.10 编译器模块和核心伪代码

编译器按照前端、中端、后端和运行时四层组织。前端负责文本到 AST，中端负责 AST 到带所有权事实的 SSA，后端负责目标代码，运行时负责通道、任务、重放和资源管理。

~~~text
compile(source, target):
    tokens = Lexer(source).tokenize()
    ast = Parser(tokens).parse()
    names = NameResolver(ast).resolve()
    typed = TypeChecker(names).check()
    owned = OwnershipChecker(typed).check()
    effects = EffectChecker(owned).check()
    ir = LowerToSSA(effects).lower()
    ir = Optimize(ir, target.optimization_level)
    return Backend(target).emit(ir)

check_pipeline(p):
    graph = build_graph(p)
    reject_if_unbounded_buffer(graph)
    reject_if_unmarked_cycle(graph)
    reject_if_edge_type_mismatch(graph)
    return graph
~~~

## 6 验证与测试

### 6.1 测试分层

第一层是词法和语法单元测试，覆盖 Unicode 标识符、嵌套泛型、优先级、缺失分隔符和错误恢复。第二层是类型与所有权测试，使用“应通过”和“应拒绝”两类样例，检查诊断位置和错误码。第三层是解释器与后端一致性测试，用同一 AST 分别执行小型解释器和生成的 C11/LLVM 程序，比较标准输出和错误值。第四层是运行时并发测试，覆盖空通道、满通道、关闭通道、任务退出和锁竞争。第五层是性能测试，比较数组遍历、文件管道和多生产者多消费者场景。

### 6.2 典型测试用例

1. 重复使用已移动值。send(q, buffer) 后再次读取 buffer，编译器必须指出发送位置和非法使用位置。
2. 悬空闭包。闭包借用局部变量并传入 spawn，编译器必须要求改为 move 或延长生命周期。
3. 匹配不完整。对 Option<T> 只处理 Some，编译器必须报告缺少 None。
4. 错误传播。read(path)? 出现在返回 Int32 的函数中时，编译器要指出返回类型不匹配。
5. 通道边界。容量为 1 的通道连续发送两个值，第二次发送必须阻塞，关闭后接收必须得到 None。
6. C 互操作。repr(C) 记录传给 C 函数，测试字段偏移、字符串长度和释放函数是否一致。

### 6.3 性质测试与基准

对解析器使用随机生成的括号、表达式和类型树，要求解析后再打印能够得到等价 AST。对所有权检查器使用随机的移动、借用和作用域序列，验证“通过的程序不会出现重复释放”。对通道运行时使用模型检查器枚举小容量队列的交错执行，检查消息不重复、不丢失。性能基准报告吞吐量、尾延迟、峰值内存和编译时间，不把不同优化级别混在同一结论中。配套项目中的 `benchmarks/BENCHMARK_PLAN.md` 固定了 C、Python、Rust、Go 和 LanFlow 的输入、构建参数、预热次数、统计口径、输出校验与原始 JSON 字段，是本节实验的可执行协议。

### 6.4 已知限制

第一版不处理分布式任务的网络故障，也不保证 unsafe 代码的内存安全。引用循环需要程序员使用弱引用或显式生命周期管理。泛型单态化可能增加代码体积，动态接口对象会产生一次间接调用。通道默认有界，容量选择不当仍可能造成业务层面的等待，编译器只能报告潜在阻塞，不能替代系统设计。


### 6.5 运行实例

基础实例验证函数调用、分支、循环、数组和错误传播。并发实例创建两个生产者和一个消费者，设置容量为 2 的通道，记录每次发送、接收、阻塞和关闭事件。模块实例从文件加载一个处理函数，再通过 C ABI 调用平方根函数。编译器测试同时保存源程序、Token、AST、类型环境和目标代码，便于复现实验。

报告配套项目中的 examples 目录给出 hello、control_flow 和 channel 三个可执行样例。它们对应范例报告中常见的基础功能、控制流、数组和运行结果展示部分。


### 6.6 代码测试与运行结果

项目代码使用 unittest 验证词法、语法、类型、移动后使用、算术执行和通道执行。examples 目录提供 hello、control_flow 和 channel 三个完整源程序，分别验证函数调用、数组循环和并发通信。测试命令、运行输出和错误样例均保存在项目 README 与 IMPLEMENTATION 文档中，报告结论以这些可重复运行的结果为依据。


### 6.7 创新机制验证指标

管线实验比较有界检查开启和关闭时的峰值队列长度、尾延迟和丢弃数量。效果实验验证无能力调用是否全部在编译期拒绝，并比较注入 MemoryFileCap 后的测试覆盖率。重放实验让两个生产者以不同系统线程调度执行同一输入，记录失败 trace，再要求 replay 模式得到相同错误位置和最终状态。报告提交时应同时给出输入规模、硬件、编译选项、运行次数和失败样本，不能只给单次成功截图。


### 6.8 逐步运行实例

以 hello 示例为例，源代码首先被分成 FN、IDENT、LPAREN、RPAREN、ARROW、IDENT、LBRACE、RETURN、INT 和 RBRACE 等 Token。解析器构造 FunctionDecl(main) 和 ReturnStmt。类型检查器建立符号表 main: () -> Int32，并确认整数常量和返回类型一致。SSA 降低结果可以写成 const 42、ret 42。解释器直接返回 42，C11 后端生成等价的 main 函数。

以 channel 示例为例，q 的类型为 Channel<Int32>。send(q, value) 产生 channel effect 并把 value 标记为 Moved。spawn 创建任务 T1，T1 将 41 放入 q，主任务在 recv(q) 上等待。close(q) 只关闭写端，队列中的 41 仍然可以被取出。主任务得到 41，计算 41+1 并返回 42。这个实例同时验证了容量、移动、阻塞、关闭和任务回收。

### 6.9 负例诊断集合

| 负例 | 编译阶段 | 预期诊断 |
| --- | --- | --- |
| send 后读取消息 | 所有权 | use of moved binding |
| if 条件为 Int32 | 类型 | expected Bool |
| Array<Int32> 放入 Text | 类型 | element type mismatch |
| channel 容量为 0 | 常量检查 | capacity must be positive |
| stage 两端类型不同 | 管线检查 | edge type mismatch |
| effects {io} 没有 FileCap | 效果检查 | missing capability |
| 未标记 feedback 的循环 | 管线检查 | unmarked pipeline cycle |
| replay trace 版本不匹配 | 运行时 | incompatible trace version |

### 6.10 复现实验协议

每次性能或并发实验固定源代码提交号、编译器版本、目标平台、优化级别、输入规模和随机种子。每组实验至少重复 30 次，报告中位数、P95、最大值和失败次数。并发重放实验保存 trace 的 SHA-256，测试者可以用同一输入和 trace 验证错误位置、返回值和最终资源计数一致。

## 7 结论

澜语以静态类型、所有权、消息传递、效果能力和可确定性管线为五个支点，把“能否安全访问数据”和“任务之间如何通信”纳入同一套可检查规则。与 C 相比，澜语牺牲了部分指针自由度和极低级别的即时控制，换取了编译期的资源约束、结构化错误传播和可解释的并发行为。报告给出的 BNF、AST、类型规则、状态转换和测试矩阵构成了一个可以继续实现的最小语言规格。后续工作可以加入包管理器、异步网络库、调试器和更完整的 C 迁移工具，但这些扩展不应破坏默认不可变、唯一可变和消息传递的核心原则。

## 参考资料

[1] GPJ语言参考手册，用户提供课程范例，2023。

[2] industrialized-c-2022，用户提供课程范例，2022。

[3] sloth-lang设计报告，用户提供课程范例，2024。

[4] SRL设计语言报告，用户提供课程范例。

[5] ISO/IEC 9899:2011，Programming languages — C。

[6] Alfred V. Aho 等，Compilers: Principles, Techniques, and Tools，第二版。






## 附录 A 完整示例 日志清洗管线

~~~text
record Raw { line: Text }
record Row { level: Text, message: Text }

stage parse(input: Channel<Raw>, output: Channel<Row>) capacity 32 effects {cpu} {
    for item in input {
        send(output, parse_row(item.line)?)
    }
    close(output)
}

stage sink(input: Channel<Row>, cap: FileCap) capacity 32 effects {io} {
    for row in input {
        cap.append(row.level + ":" + row.message)?
    }
}

pipeline logs {
    source Raw -> parse -> sink Row
    buffer parse = 32
    policy bounded deterministic
}
~~~

## 附录 B 符号表样例

| 名称 | 类别 | 类型 | 所有权 | 效果 |
| --- | --- | --- | --- | --- |
| main | function | () -> Int32 | static | none |
| q | local | Channel<Int32> | Owned | none |
| value | local | Int32 | Moved after send | none |
| recv | builtin | Channel<T> -> Option<T> | runtime | channel |
| cap | capability | FileCap | Linear | io |

## 附录 C 运行时 API 草案

~~~text
channel_new(capacity: Int32) -> ChannelHandle
channel_send(handle: ChannelHandle, value: Value) -> Unit
channel_recv(handle: ChannelHandle) -> Option<Value>
channel_close(handle: ChannelHandle) -> Unit
scheduler_spawn(task: TaskFn, captures: CaptureSet) -> TaskId
replay_record(event: SchedulerEvent) -> Unit
replay_next(task: TaskId) -> SchedulerEvent
resource_drop(resource: ResourceHandle) -> Unit
~~~

## 附录 D 代码与报告的对应关系

lexer.py 对应词法和 Token 设计。parser.py 对应递归下降、Pratt 表达式和 AST 构造。typesys.py 对应基本类型、函数签名和 moved 检查。interpreter.py 对应操作语义、通道状态和 spawn 运行时。docs/IMPLEMENTATION.md 对应编译器流水线、测试命令和扩展路线。项目中的示例和测试可以作为报告中运行实例与验证结果的复现入口。


## 8 设计决策评估

### 8.1 安全性、性能和复杂度的权衡

澜语的默认安全规则会增加编译器前端的复杂度。词法器和解析器只处理结构，真正的复杂度集中在类型环境、所有权状态和效果环境的合并。这个代价发生在编译阶段，运行时可以使用普通值传递、静态函数调用和无锁的独占数据。对于必须共享的状态，shared<T> 的锁边界仍然显式存在，调试工具可以把锁持有时间和任务编号写入 trace。

与纯动态语言相比，澜语需要更多类型声明。换来的结果是错误在输入规模较小、测试覆盖不足时也能被发现。与完全手工内存管理的系统语言相比，澜语的 drop 和移动状态会限制一部分写法，但资源释放路径可以由编译器穷举。与依赖全局运行时的并发语言相比，澜语让 channel 容量、效果和任务捕获都出现在源代码中，部署时能够估算资源上界。

### 8.2 设计失败模式

设计评估也要记录可能失败的情况。容量太小会造成生产者长期阻塞，容量太大则会增加内存占用。能力令牌传递过宽会让一个模块获得过多权限，应该通过模块接口缩小令牌范围。deterministic replay 只能重放调度事件，不能替代外部设备的真实时序，因此工业采集测试仍需要设备模拟器。单态化泛型可能导致代码膨胀，需要在后端提供共享字典版本。

### 8.3 与对标语言的定量比较计划

比较对象为 C11、Python 3 和 Rust，Go 作为扩展对标组。相同机器上编写数值循环、日志解析和多生产者消费者三个程序。每个程序使用相同输入，记录二进制大小、冷启动时间、吞吐量、P95 延迟、峰值内存和错误复现成功率。C11 版本使用 pthread 和手工队列，Python 版本使用标准库实现等价逻辑，Rust 版本使用 `std::sync::mpsc` 或明确记录的有界队列，Go 版本使用 goroutine 和 channel；澜语分别测试解释器、C11 后端和 LLVM 后端。结果表需要保留编译参数、运行时版本、完整源代码哈希和输入文件哈希；详细命令与 JSON 字段见 `benchmarks/BENCHMARK_PLAN.md`。

### 8.4 面向 C、Python、Rust 的可验证优化目标

“超过两倍”只能作为待验证的工程目标，不能在没有同机基准的情况下写成既成事实。澜语把目标拆成三个可以分别测量的轴：数值循环、通用数据处理和安全并发。数值循环要求 C11/LLVM 后端消除解释器开销，使用静态类型、连续数组和边界检查消除后生成接近 C 的机器码；通用数据处理通过 Text、Array、Result、闭包、模块和能力注入减少 Python 胶水代码，并以每秒处理记录数和峰值内存作为指标；安全并发使用有界 Channel、spawn 捕获检查、Mutex/Atomic 和公平 select，比较吞吐、P95 尾延迟、数据竞争缺陷数和故障重放成功率。

验收表采用相同硬件、相同输入、相同编译器版本和固定优化级别。每个基准预热 10 次、正式运行 30 次，报告中位数和 P95，并保存源码哈希、构建命令和原始 JSON。相对 C 的数值循环目标是性能比达到 0.9 以上；相对 Python 的日志解析目标是吞吐达到 2 倍以上且峰值内存不超过一半；相对 Rust 的安全并发目标是吞吐达到 0.8 以上，同时保留编译期 race/ownership 诊断。只有满足统计显著性和可重复性后，报告才能声称某一场景超过两倍。这个目标设计把“C 的速度、Python 的通用、Rust 的安全”变成可审查的实验协议，而不是宣传口号。

## 9 编译器实现细节

### 9.1 Token 和 AST 的内存布局

Token 使用固定字段结构，kind 使用紧凑整数编码，lexeme 保存源文件切片的起止位置，避免词法阶段反复复制字符串。AST 节点使用枚举式标签，节点携带 Span、父节点可选索引和类型检查附加信息。对大型文件，解析器可以使用 arena 分配节点，编译结束统一释放。

### 9.2 名称解析和作用域

名称解析器维护模块作用域、函数作用域和块作用域三层符号表。导入名称在模块解析结束后加入模块表，局部名称可以遮蔽外层名称，但不能重复声明同一块中的变量。每个符号保存声明 Span、可见性、类型、所有权模式和能力集合。错误诊断使用声明位置和使用位置的双位置消息。

### 9.3 类型推导算法

局部推导使用约束集合。遇到 let x = expression 时建立变量类型变量 α，遍历表达式产生约束，例如 α = Int32 或 α = Array<β>。统一算法合并约束，函数边界先读取显式参数和返回类型，再检查函数体。泛型函数实例化时复制约束环境，替换类型变量，最后进行单态化或接口字典生成。

### 9.4 所有权数据流

所有权分析对每个基本块保存入口状态和出口状态。状态包含 Owned、Borrowed、Moved、MaybeMoved 和 Dropped。顺序语句使用转移函数更新状态，分支使用交集合并，循环使用不动点迭代，直到入口状态不再变化。为了限制编译时间，分析器在函数边界截断深层调用，只使用函数签名中的资源模式。

### 9.5 SSA 降低示例

~~~text
source:
    let x: Int32 = 2
    let y: Int32 = x + 3
    return y

ssa:
    %x0 = const.i32 2
    %c0 = const.i32 3
    %y0 = add.i32 %x0, %c0
    ret.i32 %y0
~~~

带分支的变量使用 phi 节点合并。若某变量在一个分支中被移动，SSA 值会携带 MaybeMoved 标志，后续操作必须经过重新绑定或编译器报错。

### 9.6 运行时调度器

默认调度器使用固定大小的工作线程池，每个任务保存栈、状态编号、捕获集合和等待原因。channel 等待表记录等待任务和等待方向。deterministic 模式关闭工作窃取，使用逻辑时间和任务编号选择下一个任务。trace 中的事件包括 task_create、channel_send、channel_recv、channel_close、lock_wait、lock_release 和 task_exit。

## 10 运行实例二 工业采集

工业采集程序把设备帧转换成 Measurement。source 阶段持有 DeviceCap，读取一个周期后发送数据帧。decode 阶段只拥有纯计算效果，validate 阶段产生 Result，sink 阶段持有 FileCap。类型检查器会阻止把 DeviceCap 传入不需要设备访问的模块，从而缩小权限边界。

~~~text
record Frame { device: Int32, bytes: Array<Int32> }
record Measurement { device: Int32, value: Float64 }

stage collect(cap: DeviceCap, out: Channel<Frame>) capacity 16 effects {io} {
    for tick in clock.every(10) {
        send(out, cap.read_frame()?)
    }
}

stage decode(input: Channel<Frame>, out: Channel<Measurement>) capacity 16 effects {cpu} {
    for frame in input {
        send(out, decode_frame(frame)?)
    }
}

pipeline acquisition {
    source Frame -> decode -> validate -> persist Measurement
    buffer decode = 16
    policy bounded deterministic
}
~~~

该实例的测试使用 FakeDeviceCap 和 MemoryFileCap。FakeDeviceCap 按预先保存的周期返回帧，MemoryFileCap 保存所有写入记录。测试可以在没有真实设备和文件系统的情况下覆盖超时、坏帧、校验失败和关闭顺序。

## 11 运行实例三 渲染任务

渲染场景由任务队列、图块缓存和输出阶段组成。每个 RenderTask 是唯一所有者，发送到 worker 后主任务不再访问同一图块。worker 可以并行处理不同图块，输出阶段只接受完成消息。发生错误时保存 replay trace，重新运行相同 trace 可以定位某一个图块的失败。

~~~text
record Tile { id: Int32, pixels: Array<Int32> }
record Rendered { id: Int32, pixels: Array<Int32> }

stage worker(input: Channel<Tile>, output: Channel<Rendered>) capacity 8 effects {cpu, spawn} {
    for tile in input {
        send(output, render(tile)?)
    }
}

pipeline render {
    source Tile -> worker -> compose -> sink Rendered
    buffer worker = 8
    policy bounded deterministic
}
~~~

## 12 课程作业实现边界

课程提交版本需要能够展示规格、解释器和测试结果的对应关系。项目当前已经能运行基础函数、表达式、Float64、Char、type alias、显式 as、泛型函数推导、泛型 interface 约束、effects 边界检查、stage/pipeline 容量、环路和显式 feedback 边检查、defer、record、enum、interface/impl 方法、Option/Result、try/catch、闭包、module/import、穷尽 match、字段访问、数组下标、嵌套泛型类型、循环、循环控制静态检查、channel、非阻塞 select 表达式、case/default select 语句和 moved 检查，并可将标量子集导出为 C11 和 SSA 文本 IR。capability、pipeline 调度和 replay 机制在报告中给出完整语法与实现接口。下一阶段可以将这些节点加入执行层，再把运行时事件接入当前 Interpreter。报告的实现边界表把可执行部分和后端阶段放在同一条演进路径中。

| 模块 | 当前原型 | 规格设计 | 后续实现入口 |
| --- | --- | --- | --- |
| Lexer | 已实现 | stage、effects 等扩展关键字已保留 | token.py、lexer.py |
| Parser | 已实现基础函数、控制流、record、enum、match、try/catch、闭包、module/import、type alias、as、interface/impl、stage/pipeline 和下标 | pipeline 参数化边待增加 | parser.py、ast.py |
| TypeChecker | 已实现基本类型、type alias、显式转换、泛型函数推导、泛型 interface 约束、effects 边界、stage/pipeline 容量、重复边、环路和显式 feedback 边检查、record 字段、enum 穷尽性、interface/impl 合约、Tuple、Option/Result、闭包类型、Float64、Char、数组下标、循环控制层级和 moved | capability、可见性和边类型检查待增加 | typesys.py |
| Interpreter | 已实现 record、enum/match、Tuple、Option/Result、try/catch、闭包、模块加载、字段读写、channel、非阻塞 select 表达式、case/default select 语句、公平轮询和 spawn | replay、可配置调度策略、stage 调度待增加 | interpreter.py、compiler.py |
| C11 Backend | 标量子集已实现，函数原型已生成 | record/channel/闭包 ABI、LLVM/WASM 待增加 | backend.py |
| SSA IR | 标量函数文本 IR 已实现 | 控制流 phi、优化 pass、完整 lowering 待增加 | ir.py |
| Backend | 解释执行和标量 C11/SSA 导出 | record/channel/闭包 ABI、LLVM/WASM | compiler.py、backend.py |
| Tests | 63 个单元测试 | 场景、压力、回放测试 | tests/ 和 examples/ |

## 附录 E 详细类型规则

~~~text
Γ ⊢ n : Int32
Γ ⊢ true : Bool
Γ(x)=T, state(x)=Owned
---------------------- T-Name
Γ;state ⊢ x : T

Γ ⊢ e1 : Int32    Γ ⊢ e2 : Int32
-------------------------------- T-Add
Γ ⊢ e1 + e2 : Int32

Γ ⊢ c : Bool    Γ ⊢ s1 : Unit    Γ ⊢ s2 : Unit
------------------------------------------------ T-If
Γ ⊢ if c {s1} else {s2} : Unit

Γ(q)=Channel<T>    Γ ⊢ v:T    state(v)=Owned
------------------------------------------- T-Send
Γ;state[v->Moved] ⊢ send(q,v) : Unit

Γ(cap)=FileCap    effects(f)={io}
-------------------------------- T-Effect
Γ;capabilities {FileCap} ⊢ f : allowed
~~~

## 附录 F 完整错误输出示例

~~~text
$ lanflow acquisition.lf check
error E410 at acquisition.lf:18:9
pipeline edge decode -> persist has incompatible types
producer output: Channel<Measurement>
consumer input: Channel<Frame>
suggestion: insert validate<Frame, Measurement> or change persist input

error E203 at acquisition.lf:7:21
use of moved binding frame
frame was moved by send(out, frame) at acquisition.lf:6:9
suggestion: create a new binding before send

error E502 at acquisition.lf:22:5
effect io requires capability DeviceCap
the current function has effects {cpu}
suggestion: add a capability parameter or remove the IO operation
~~~

## 附录 G 提交前检查清单

1. 报告是否说明语言背景、目标、参考语言和设计准则。
2. 词法表是否包含标识符、关键字、字面量、运算符和 Token 位置。
3. EBNF 是否覆盖函数、声明、控制流、数据类型、stage 和 pipeline。
4. AST 是否给出节点类型和至少一个树形实例。
5. 类型系统是否说明推导、泛型、接口和错误诊断。
6. 所有权、借用、资源释放、spawn 捕获和通道是否有规则。
7. 语义部分是否同时包含指称语义和操作语义。
8. 创新机制是否说明动机、语法、检查、运行时、收益和代价。
9. 是否给出 C、Python、Rust 的机制与运行差异，并说明 Go 扩展组的并发运行时差异。
10. 编译器实现是否给出数据结构、伪代码、IR 和后端路径。
11. 测试是否包含正例、负例、性能、并发和复现实验协议。
12. 代码、报告、示例输出和测试命令是否能够相互定位。


## 13 与 C 语言的完整要素对照

为了检验语言是否足够完备，澜语以 C 的语言要素作为基线，逐项检查词法、类型、声明、表达式、控制流、函数、内存、并发和工具链。完整矩阵保存在项目 docs/LANGUAGE_FEATURE_MATRIX.md 中。

当前原型已经可以运行函数、整数、Float64、布尔、Char、文本、const/let/var、type alias、显式 as、泛型函数推导、泛型 interface 约束、effects 边界检查、defer、record 字面量、字段读写、enum 值、穷尽 match、Tuple、Map、map_get、map_contains、Option/Result、try/catch、Result `?` 错误传播、闭包、module/import、数组字面量、数组遍历、数组下标、映射键索引、算术表达式、比较表达式、逻辑表达式、if、elif、else if、while、do-while、for、break、continue、函数调用、channel、send、recv、select、close、spawn 和 moved 检查。它能够对错误类型、`?` 的返回类型不匹配、元组越界、映射键类型错误、不可变绑定和字段赋值、未知名称、函数参数不匹配、非法字段、非法 variant、非穷尽 match、循环外 break/continue、unwrap 错误、模块循环依赖、类型别名环、非法转换、效果越权、非法下标、pipeline 环路、moved 后使用给出诊断，并能导出带函数前置声明的标量 C11 源码和 SSA 文本 IR。

报告规格已经定义接口、泛型、效果能力、stage、pipeline、async/await、确定性重放、C ABI 和 SSA 后端。当前实现已经覆盖泛型接口约束、Tuple、Map、feedback 边、分支式 select、公平轮询、spawn 捕获安全、Result `?` 传播和 C11 函数前置声明；这些已实现部分在报告中单独标注。Option/Result、闭包、module/import 和 C11 标量后端已有可执行的教学型闭环，仍需要继续增强为完整的错误类型推导、可见性、线性 capability 转移、pipeline 运行时 ABI 和完整控制流 SSA。其余机制需要分别增加 AST 节点、解析器分支、类型规则、解释器语义和测试。

这个对照过程改变了澜语的完整性判断标准。语言要素被列出后，缺失项可以定位到具体编译器模块和测试文件，不会通过增加报告篇幅掩盖代码实现缺口。

