# Phase 45–46 语义与实测矩阵

本轮以普通解释器、强制 FastVM、宿主 AST C11、宿主 SSA→C11、宿主 SSA→LLVM、自举 C11、自举直接 LLVM 为独立列。直接 LLVM 再按 O0 和 O3 分列。运行命令和构建版本见[进度与交接](SELFHOST_PROGRESS.md)。[原语言矩阵](LANGUAGE_FEATURE_MATRIX.md)中的历史“已实现”状态不能代替任何后端的实测。

## 读取方法

- 用例名对应 [45 个基础用例](../bootstrap/codegen_cases.json)、[14 个示例](../benchmarks/backend_matrix.py)、[组合用例](../bootstrap/semantic_edges.json) 和 [直接回归程序](../bootstrap/direct_regressions.lf)。同一行共用源码、标准输出和进程退出码。每次使用新目录，示例保留同级导入。编译失败不会执行遗留程序。
- 每一格的 `pass` 表示该输入受支持。`rejected` 表示该路径给出明确拒绝。`mismatch`、`link`、`emit`、`verify`、超时和异常终止分别保留。同类用例有通过也有拒绝时，该功能仅部分支持。未列入用例的组合均属未测。
- 执行 [semantic_matrix.py](../bootstrap/semantic_matrix.py) 时，解释器禁用快速编译，FastVM 禁止回退解释器，SSA→C 禁止回退 AST。宿主 LLVM 和两条自举路径独立生成及链接。全矩阵出现任一非通过结果即返回非零，包括明确拒绝。负例单独用 [check_rejections.py](../bootstrap/check_rejections.py) 验证。
- 负例对应 [类型与作用域](../bootstrap/semantic_rejections.json) 和 [借用](../bootstrap/borrow_cases.json)。宿主匹配静态错误正文，自举直接后端必须退出 1，标准输出必须仅含一行完全匹配的 `err` 诊断，标准错误为空。由此排除夹带部分 IR、超时或崩溃。

## 本轮使用的规则

| 主题 | 约定和可观察结果 | 正例与反例 |
| --- | --- | --- |
| 求值与作用域 | 实参从左到右各求值一次。短路跳过无需求值的分支。块内声明不泄漏，遮蔽在离开块时恢复 | `order` 打印 4、2 并返回 42，`short_circuit_trap` 不触发除零，`out_of_scope` 拒绝 |
| 记录和容器 | 记录按值复制。数组、Map 为共享容器。修改嵌套字段必须回写父值并保留兄弟字段。扩容或同键替换不改变已借出的单元 | `nested_record_and_container_writes` 打印 1、60，`map_growth` 打印 7、50，`map_reference_update` 先读 after 再读 done，`immutable_write` 拒绝 |
| 下标与越界 | 数组下标必须是 Int32。越界不能作为有效值继续执行。Map 直接访问不存在的键应失败，可选查找返回 none。各运行时的异常文本和退出信号尚未统一 | `array_and_map_updates_queries`、`bad_index`。动态越界的各端终止方式尚需逐项复验 |
| 整数 | 有符号除法向零截断，余数与被除数同号。除零不能返回正常数值。UInt32 算术按位宽回绕，右移补零，移位仅取计数低 5 位，比较与打印保留无符号值 | `sat_and_divrem`、`uint32_unsigned_ops`、`unsigned_boundary`、`bad_shift`、`bad_divisor`、`unsigned_large`。Int32 普通溢出尚未覆盖全部路径 |
| 浮点 | Float64 显式转 Int32 时截断小数，越界饱和。打印遵循原生 `%g` 的默认精度。不能隐式把浮点返回给 Int32 | `sat_and_divrem`、`types_and_index` 的第二行是 3、`bad_floating` |
| 枚举 | 先比较标签，再递归比较活动载荷，不比较填充或容器地址。浮点正负零相等 | `enum_nested` 中不同记录、不同数组内容与不同浮点值均不相等，相同数组内容相等，`bad_enum` 拒绝 |
| 清理 | defer 按块后进先出。return、break、continue 和失败的问号传播均经过清理。清理时新抛出的错误覆盖原错误，跳过同一块剩余清理，外层块继续清理。清理自己捕获的新错误不覆盖原错误 | `cleanup_throws` 不打印 1，`cleanup_replaces` 显示 cleanup，`question_cleanup` 打印 1，`handler_on_break`、`handler_on_continue`、`bad_propagation` |
| 错误值 | none 与 err 分开报告。失败的问号保留原始载荷，unwrap 到 catch 时才加消息前缀。再次等待同一失败任务会收到同样错误 | `result_only`、`result_int`、`result_uint`、`result_bool`、`async_error_twice`、`bad_async`。复合错误的格式化仍需补齐 |
| 闭包 | 局部共享借用延续到持有该借用的闭包最后一次使用。局部借用不能随闭包返回或跨线程传给 async、spawn | `generic_borrow_local`、`release_after_closure_use`、`write_before_closure_use`、`escape_generic_borrow_closure`、`async_local_reference`、`spawn_local_reference` |
| 通道与可见性 | 零容量发送发布待领取值，在接收确认前不能完成。接收确认与取值在同一把锁内。两个发送者间任意交错合法，单个发送者必须有序且每个值只交付一次。取消且无值返回 none，关闭后先排空已缓冲项目，Int32 的普通 recv 排空后返回 0，关闭后发送抛错 | [双通道压力程序](../bootstrap/direct_rendezvous.lf)、`cancel_future`、`closed_int`、`closed_send_error`、`bad_channel` |
| 管道 | 失败的上游必须关闭输出，失败的消费者要唤醒阻塞的生产者。等待其余任务后保留原始错误，不能由成功任务清空 | `pipeline_source_error` 与 `pipeline_sink_error` 都要求捕获 none 错误并返回 42 |

这里的并发证据只涵盖列出的调度和输入。尚无公平性证明，也未验证任意反馈管道、同时多点失败或长期资源上限。FFI、标准库、模块、泛型约束、所有权和工程构建仍需按后续阶段单列验证。

## Phase 47 补充

UInt8、UInt16、UInt32、UInt64 的算术按目标宽度回绕，逻辑右移补零，移位计数依次只用低 3、4、5、6 位。同类型除余使用无符号运算，除数为零时直接后端触发陷阱。十进制和十六进制字面量按上下文检查范围，负值和越界拒绝。变量声明、字段和下标赋值中的隐式 Int32 转换检查范围。显式整数 `as` 截取低位，无符号加宽补零，负 Int32 转 UInt64 按符号扩展。

直接 LLVM 的标量依次用 i8、i16、i32、i64。自举运行时的盒装值在本次 x86-64 目标占 16 字节，载荷偏移 8。窄无符号值零扩展后使用 B_UINT，UInt64 使用 B_UINT64，哈希和相等判断保留高位。宿主 LLVM 的 Map 按键的实际字节宽度读写。测试见[正反例生成器](../bootstrap/width_cases.py)和[陷阱检查](../bootstrap/check_integer_traps.py)。
