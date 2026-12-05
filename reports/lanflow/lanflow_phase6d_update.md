# LanFlow Phase 6D 更新：CPython 生态兼容桥（`py_import` / `PyValue`）

日期：2026-12-04

## 改动汇总

| 文件 | 内容 |
|---|---|
| `lanflow/token.py`、`lanflow/ast.py`、`lanflow/parser.py` | 新增 `py_import` 关键字、模块导入声明 `PyImportDecl`（支持 `py_import math`、`py_import "json" as j`、`py_import "urllib.parse"` 自动别名）与 `Program.py_imports` |
| `lanflow/typesys.py`、`lanflow/monomorph.py` | 新增 `PyValue` 类型（`PY_VALUE`）、可封送检查 `_is_py_marshalable`、属性/方法/可调用对象/下标类型检查、`py_int`/`py_float`/`py_bool`/`py_text`/`py_len`/`py_from` 内置签名与 `comptime` 拦截；`monomorph.py` 保留 `py_imports` |
| `lanflow/interpreter.py`、`lanflow/fastvm.py` | 解释器通过 `importlib.import_module` 加载本机/第三方 Python 库并支持 `PyValue` 调用/下标/`py_*` 转换；`_FastVM` 对 `PyValue` 函数安全回退解释器 |
| `lanflow/backend.py`、`lanflow/ir.py`、`lanflow/ssa_backend.py` | AST C11 与 SSA IR / SSA→C11 全面打通 CPython C-API（`py.import`/`py.getattr`/`py.call`/`py.call_method`/`py.getitem`/`py.setitem`，`lf_py_init` 在 `main` 首行初始化避免 C 参数求值序隐患，`py_text` 接入 `LFArena`，且顺带修复 `Text` `==`/`!=` 为 `strcmp` 消除 `-Waddress`）；未使用 Python 时保持零 `<Python.h>` 产物 |
| `lanflow/compiler.py` | 多文件 `load_file` 合并 `py_imports`；`_compile_c11_binary` 仅在出现 `#include <Python.h>` 时自动探测本机 CPython 头文件路径、`LF_PY_HOME` 与动态库并传给 `gcc` |
| `tests/test_lanflow.py` | 新增 `Phase6DCPythonBridgeTests`（6 项测试，涵盖 `math`/`json`/`statistics`/`urllib.parse`/条件第三方 PyPI 包 `yaml` 三方一致 + `gcc -std=c11 -O2 -Wall` 零警告、`PyValue` 跨函数/结构体/数组与 `Text` 返回、`comptime` 及非法类型/别名错误、纯程序零 Python 依赖断言、多文件 + `lanflow build --via-ssa` 验证） |

## 本地验证（2026-12-04 23:15）

- `D:\anaconda\python.exe -m pytest tests/test_lanflow.py -q`：128 passed in 17.02s
- `D:\anaconda\python.exe -m unittest discover -s tests -q`：Ran 128 tests in 15.932s, OK
- `D:\anaconda\python.exe -m compileall -q lanflow`：exit 0
- `D:\anaconda\python.exe benchmarks\run_benchmarks.py`：全部 11 项工作负载通过，零回退（`W1_ssa_c11_100M_O3` 27.826 ms、`W1_ssa_c11_bounds_elim_O3` 15.35 ms）

## 限制

- 当前支持传向 Python 的集合以 `Array<T>`、`Map<K, V>` 标量/嵌套封送与拷贝列表为主；C 连续内存视图 zero-copy Buffer Protocol 与原生多线程并发调度留待后续阶段按需扩展。
