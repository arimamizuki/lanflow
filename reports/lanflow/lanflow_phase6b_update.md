# LanFlow Phase 6B 更新：Rust 级借用检查器与零成本 C11 指针

日期：2026-12-04

## 改动汇总

| 文件 | 内容 |
|---|---|
| `lanflow/token.py`、`lanflow/ast.py`、`lanflow/parser.py` | 新增 `mut` 关键字、`&T`（`Ref<T>`）与 `&mut T`（`MutRef<T>`）、`BorrowExpr`、`DerefExpr`、`DerefAssignStmt` |
| `lanflow/typesys.py` | `&` / `&mut` / `*` 类型规则、自动解引用穿透读取与不可变引用写拦截、`&mut T -> &T` 协变、接入 `Borrowck().check` |
| `lanflow/borrowck.py` | 新增 `Borrowck` 与 `OwnershipFacts`：多源列表追踪（支持 `IfExpr`/`MatchExpr`/`CallExpr` 派生借用传递）、块级末次使用 NLL 活性释放、共享/可变互斥（含同调用多参冲突）、借用期间禁用原值直接读写或 `send` 移动、悬垂局部与右值临时引用返回拦截 |
| `lanflow/interpreter.py`、`lanflow/fastvm.py` | 解释器 `RefValue` 原地引用读写（含 `FIELD_GET`/`FIELD_SET` 解包），`_FastVM` 对引用参数与借用语法安全回退 |
| `lanflow/backend.py` | C11 零成本生成 `const T *` / `T *`（形参附 `restrict`）、右值与非左值下标临时量取地址、`lf_arr_at_<T>` 边界安全数组元素指针、`->` 字段穿透、以及 `MutRef<非 heap-free>` 形参禁用局部 `LFArena` 防逃逸悬垂 |
| `tests/test_lanflow.py` | 新增 `Phase6BBorrowCheckTests`（12 项测试，含借用/NLL/泛型 `&T`/`gcc -std=c11 -O2 -Wall` 零警告运行一致、冲突与悬垂错误精确定位及 `OwnershipFacts` 接口测试） |

## 本地验证（2026-12-04 21:15）

- `D:\anaconda\python.exe -m pytest tests/test_lanflow.py -q`：114 passed in 10.26s
- `D:\anaconda\python.exe -m unittest discover -s tests -q`：Ran 114 tests in 9.860s, OK
- `D:\anaconda\python.exe -m compileall -q lanflow`：exit 0

## 限制

- 字段级拆借（如同时借用同一结构体不同字段 `&mut p.x` 与 `&mut p.y`）当前仍按根绑定名 `p` 保守检查；将在后续精细路径分析中放开。
- 跨函数生命周期参数注解（显式多引用返回消歧 `'a`/`'b`）待后续版本扩展，当前允许透传既有引用形参并严格禁止返回任何局部绑定引用。
