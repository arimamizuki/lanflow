# LanFlow Phase 5A 更新：原生性能内核

日期：2026-12-04

## 改动

| 文件 | 内容 |
|---|---|
| `lanflow/backend.py` | 开放寻址 `LFMap`（FNV-1a / 整数位混合哈希，0.7 负载扩容）；作用域 `LFArena` 自动释放；`for i in 0..len(arr)` 边界检查消除；辅助函数 `restrict`；record 与泛型辅助类型按依赖拓扑排序 |
| `benchmarks/run_benchmarks.py` | 新增 `W1_c11_bounds_elim_O3`、`W2_c11_hash_heavy_O3` |
| `tests/test_lanflow.py` | 新增 `Phase5ASpeedTests`（4 项，均以 `gcc -std=c11 -O2 -Wall` 编译并要求 stderr 为空、退出码与解释器一致） |
| `docs/IMPLEMENTATION.md`、`docs/ROADMAP_TO_BEST.md` | Phase 5A 说明与 Phase 5–7 路线 |

## Arena 启用条件

函数参数与返回类型都不含 `Array`/`Map`/`Text`，且函数体内存在堆分配节点（数组/Map 字面量、Map 下标写入、`Text` 拼接）。否则使用 `NULL` arena（`calloc`），保证返回到调用方的堆数据不被提前释放。纯标量函数不生成 arena 代码。

## 边界检查消除条件

`for i in <非负整数字面量>..len(arr)`，且循环体内没有对 `arr` 或 `i` 的 `let`/赋值/同名 `for` 绑定。满足时 `arr[i]` 读写生成 `arr.data[i]`；否则保留 `lf_arr_get_*` / `lf_arr_set_*`。

## 验证（本地，2026-12-04 16:53）

- `python -m pytest tests/test_lanflow.py -q`：90 passed
- `python -m unittest discover -s tests -q`：Ran 90 tests, OK
- `python -m compileall -q lanflow`：exit 0

## 基准（`benchmarks/run_benchmarks.py`，MinGW-W64 gcc 8.1.0，-O3，中位数，含进程启动开销）

| 项目 | 中位数 | 结果 |
|---|---|---|
| W1_interp_50k | 90.887 ms | 175000 |
| W3_channel_2000 | 13.638 ms | 2000 |
| W1_c11_100M_O3 | 25.444 ms | stdout 350000000 |
| W1_c11_bounds_elim_O3（200000×16 次数组读） | 15.164 ms | stdout 27200000 |
| W2_c11_map_300_O3 | 14.284 ms | exit 300 |
| W2_c11_hash_heavy_O3（2000 次插入 + 40000 次查找） | 15.127 ms | stdout 119980000 |

说明：C11 项的耗时包含 Windows 进程创建（约 10+ ms 的固定成本），新增两项与空程序启动开销处于同一量级，说明热循环本身已不是瓶颈。

## 限制

- 闭包、`Channel`/`spawn` 的原生 C11 ABI 仍未实现（Phase 5B）。
- Arena 目前是函数粒度；跨函数的逃逸分析与区域推断留待后续阶段。
