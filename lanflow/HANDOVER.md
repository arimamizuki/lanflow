# LanFlow（澜语）项目工作交接文档

> **交接日期**：2026-12-19  
> **主代码仓库**：`D:\LanFlowCourseProject\lanflow`（分支 `v2-dev`，最新提交 `5ffe61d`，远端 `origin`：`https://github.com/arimamizuki/lanflow.git`；**注意：大量最新代码与基准位于工作区尚未提交**）  
> **报告与汇报目录**：`D:\LanFlowCourseProject\reports\`  
> **测试基线**：`D:\anaconda\python.exe -m pytest -q` → **`282 passed in 346.96s`（0 failed）**  
> **课程与作者信息**：北京航空航天大学《程序设计语言原理》课程设计 · `张宝仁（SY2621121）`、`许兴城（BY2621126）`

本文档用于帮助后续新开会话或协作者在最短时间内全面接手 **澜语（LanFlow）** 的编译器研发、基准验证、设计报告维护与答辩 PPT 准备，涵盖核心定位、全量代码与实测基线、报告/PPT 风格铁律、本机工具链坑点及后续待办。

---

## 1. 核心定位与不可偏离的叙事主线

本项目的核心动机（Motivation）已正式定稿，报告、PPT 与工具链高度一致，后续迭代请严格延续：

- **定位**：**面向“AI 辅助生成与人机协同开发”的轻量高契约静态验证语言（Verification-First High-Contract Language）**。
- **核心痛点**：大模型让“写代码”成本骤降，工程瓶颈已从编写速度转向**如何不靠痛苦的人肉逐行审查，也能低成本、高确定性地验证与审计海量 AI 生成代码**，并在传统“开发反馈速度 × 运行性能 × 静态安全”不可能三角中求得平衡。
- **与前沿产业坐标的差异化（重要答辩口径）**：
  - 2026 年 12 月 Anthropic 开源实验性语言 **Rattle**（`anthropics/rattle`），从产业前沿印证了“AI 时代转向验证优先语言”的大方向；
  - **Rattle 走的是“重型定理证明路线”**（依赖类型 + 23 万条定理证明器 AnTT + 手写/AI 写 `requires/ensures` 证明），面向操作系统内核/密码库等极高证明成本底座；
  - **澜语走的是“轻量零证明负担的全自动高契约路线”**：**不要求写一行证明脚本、不要求手写 Rust 式 `<'a>` 生命周期标注**，用简洁语法 + 毫秒级全自动静态检查（穷尽匹配、零标注拆字段借用、发送即转移、全路径严格效应沙箱、一级有界数据流管线）+ 一键静态契约审计（`lanflow audit`）与 `--json` 结构化修复闭环，瞄准日常高并发服务与数据流工程。

---

## 2. 当前工程成果与全量代码地图

### 2.1 代码规模与验证基线（2026-12-19 实测）

| 组成部分 | 文件/规模 | 说明 |
| :--- | ---: | :--- |
| **宿主编译器核心**（`lanflow/*.py`） | 26 文件 · **17,868 行** | 前端/借用 3,745 行 + 中端/解释器 3,645 行 + C11/LLVM/运行时 8,436 行 + 审计与工具链 2,042 行 |
| **独立自举编译器**（`bootstrap/`） | 2 文件 · **3,219 行** | `lanflow_front.lf`（**3,006 行**）+ `lf_boot.h`（**213 行**）；支持 `--ast`/`--check`/`--borrow`/`--emit-c` |
| **自动化回归测试**（`tests/`） | 2 文件 · **6,479 行** | `test_lanflow.py`（237 项）+ `test_a2_contracts.py`（45 项），**共 282 项 100% 通过** |
| **工程总代码量** | **27,566 行** | 未计入 `benchmarks/` 评测与 `bootstrap/check_*.py` 差分脚本 |
| **独立自编译与差分验证** | **592 条语料 + 28 程序** | 语义差分 327 条（249 合法 + 78 非法）、借用差分 265 条（237 通过 + 28 拒绝）、28 项原生程序与宿主 100% 对拍；Windows 连续自编译逐字节固定点 **`675,570` 字节**（SHA-256 `43d3f2c8...fd1abed`） |

### 2.2 宿主编译器 26 模块清单（`lanflow/`）

| 分层 | 模块与精确行数 | 核心职责 |
| :--- | :--- | :--- |
| **词法与语法**（1,539 行） | `token.py`(184)、`lexer.py`(213)、`ast.py`(418)、`parser.py`(724) | 54 个关键字、UTF-8 扫描、带 `Span` 与 `effects_declared` 标记的 AST、递归下降 + Pratt 解析 |
| **静态安全与泛型**（2,206 行） | `typesys.py`(1,501)、`borrowck.py`(382)、`monomorph.py`(323) | 类型与 `Bytes` 推导、全路径效应与跨过程不动点、`--strict-effects`、穷尽匹配、零标注拆字段借用与单态化 |
| **中端优化与解释执行**（3,645 行） | `ir.py`(1,639)、`stage_fusion.py`(179)、`interpreter.py`(1,406)、`fastvm.py`(421) | SSA CFG、常量折叠/DCE/LICM/CSE/BCE、任意规模 Auto-SoA、栈数组提升、无栈协程降级、纯计算阶段融合、带 `seed` 重放解释器与字节码 VM |
| **多目标后端与运行时**（8,436 行） | `backend.py`(3,746)、`ssa_backend.py`(2,101)、`native_stdlib.py`(850)、`llvm_backend.py`(1,351)、`llvm_rt.py`(388) | AST/SSA 双 C11 后端、16B SSO、循环 Arena、通道嵌套载荷快照回收、Map 首借稳态单元、小根堆定时器 + `WSAPoll`/`poll` Reactor、有界重试/批收发、平铺 LLVM 运行时、`wasm32` 与 WASI Preview 1 |
| **契约审计与工具链**（2,042 行） | `audit.py`(131)、`errors.py`(97)、`compiler.py`(356)、`cli.py`(152)、`formatter.py`(530)、`lsp.py`(330)、`pkg.py`(271)、`cache.py`(167)、`__main__.py`(5)、`__init__.py`(3) | 一键静态契约审计 `lanflow audit`、`LF-E001..E402` 多错误收集与 `--json`、多模块加载、增量缓存（含 `strict_effects` 缓存键）、安全格式化、LSP 服务与包管理 |

### 2.3 最近新增的高契约补强特性（均已完成并通过 45 项专项测试）
1. **封堵效应沙箱全部 5 处边界漏洞**：
   - 修复 `async { ... }` 清空外层效应约束的逃逸漏洞，要求 `async`/`await` 具备 `concurrency`；
   - `py_import`、`PyValue` 属性/下标/调用及 `py_*` 转换全部强制 `ffi` 效应；
   - `impl` 方法调用与 `pipeline` 各阶段并集效应完整传播；
   - `file_cap()`、`program_args()` 纳入 `io` 效应约束；
   - 跨过程调用图不动点效应推导 + `--strict-effects`（省略标注默认纯函数；已写入 `IncrementalCache` 缓存键）。
2. **多错误结构化诊断（`errors.py`、`cli.py`）**：
   - `TypeChecker.collect_errors()` + 全量 `Borrowck` 违规汇总；
   - `LF-E001`（语法）、`LF-E101–E103`（类型/穷尽性/可变性）、`LF-E201–E202`（效应/编译期求值）、`LF-E301–E303`（借用/逃逸/移动）、`LF-E401–E402`（并发捕获/管线拓扑）；
   - 终端渲染出错源码行、`^` 定位与 `= hint:` 修复建议；`--json` 输出机器可读诊断数组。
3. **一键静态契约审计器（`audit.py`）**：
   - `lanflow audit <file> [--strict-effects] [--json]` 输出声明 vs 推断效应对照表、`py_import`/`extern "C"` 逃逸边界清单、借用与内存安全摘要、管线拓扑有界性及 `PASS` / `WARN` / `FAIL` 总结论。

---

## 3. 核心实测基准数据汇总（全部有脚本与 JSON 存证）

### 3.1 对标 Rattle 范式三维对照实验（`benchmarks/run_rattle_eval.py` → `benchmarks/rattle_eval_results.json`）

1. **实验一（12 项配对 AI 高危缺陷运行前拦截）**：
   - Python (`py_compile`)：`1/12`（`8.3%`，仅拦 `duplicate_unreachable_arm`）
   - C11 (`gcc -std=c11 -O2 -Wall -Wextra -Wswitch -Wreturn-local-addr -Werror`)：`2/12`（`16.7%`，仅拦 `missing_enum_arm` 与 `return_local_ref`）
   - **LanFlow (`--strict-effects --json` + `audit`)**：**`12/12`（`100.0%`）**，全部返回有效 JSON、`LF-E*` 错误码、可执行 `hint` 与 `FAIL` 审计结论。
   - **真实反哺发现**：对自身 3,006 行 `bootstrap/lanflow_front.lf` 跑 `audit --strict-effects`，真实检出第 **2977–2978 行** `emitProgram` 调用 `print` 却漏标 `effects {io}` 的两处契约遗漏（为维持 `675,570` 字节固定点基准，原文件刻意未改并在报告/PPT 如实记录）。
2. **实验二（AI 交互反馈与增量构建延迟，9 轮中位数）**：
   - 宿主常驻 `audit_source`（模拟 LSP/Agent 常驻）：44 行 **`3.19 ms`**、150 行并发管线 **`11.13 ms`**、181 行同步 **`15.91 ms`**（远低于 100 ms 阈值）；3,006 行自举源码 `828.96 ms`。
   - 独立原生自举前端 `front_ssa.exe`（含冷进程启动）：44 行 **`29.3–35.1 ms`**、181 行 **`33.7–37.0 ms`**（比 Python CLI 子进程 `~224 ms` 快 6–7 倍）；3,006 行自举源码 `2,468–2,495 ms`（存在线性表查找优化空间）。
   - `--cache` 增量缓存构建（18/18 次 SHA-256 核验命中）：44 行 `523.3 → 224.0 ms`（`2.34×`）；150 行并发管线 `1,761.1 → 226.3 ms`（**`7.78×`**）。
3. **实验三（同算法三语言实机性能，7 轮中位数，100% 校验和一致）**：
   - **康威生命游戏**（`64×64×200` 代，校验 `983886`）：Python `382.15 ms` / **LanFlow SSA `26.50 ms`** / C11 `-O3` `28.99 ms`（**`14.42×` vs Python，`**`1.09×` vs C11**）。
   - **10 万×16 字段记录热扫描**（128 轮 = 1,280 万次访问，校验 `140800000`）：Python `1,124.09 ms` / **LanFlow Auto-SoA ON `25.84 ms`** / Auto-SoA OFF `33.29 ms` / C11 `-O3` AoS `31.72 ms`（**`43.51×` vs Python，`1.23×` 反超常规 C11 AoS**，Auto-SoA 独立提速 `1.29×`）。
   - **20 万元素原地递归快排**（`&mut Array<Int32>`，校验 `310277158`）：Python `529.68 ms` / **LanFlow SSA `46.57 ms`** / C11 `-O3` `43.53 ms`（**`11.37×` vs Python，`93.5%` C11 速度**）。

### 3.2 已有内部机制消融基线（`benchmarks/run_benchmarks.py`、`measure_buffers.py`、`measure_pipeline.py`）
- **中端内存布局消融**：64 条记录 Auto-SoA **`1.68×`**、10 万条堆对齐 Auto-SoA **`1.53×`**、300 万次短数组栈提升 **`5.89×`**（耗时 −83%）。
- **无 GC 内存峰值消融**（百万次压测）：`text_slice` / `Channel<Bytes>` / 嵌套 `record Packet` / 96MB TCP 流峰值从 `105–112 MiB` 压至 **`4.49–5.80 MiB`**（**降幅 94.6%–95.7%**）。
- **并发与 LLVM 运行时消融**：无栈管线 64 次有界重试使 3.2 万消息批接收从 `98.5 → 18.4 ms`（**`5.34×`**，重入队 `52,123 → 42` 次）；LLVM 十万键平铺映射分配 `100,016 → 16` 次；LLVM 事件订阅 `select` 200 轮从 `4,390 → 18.79 ms`。

---

## 4. 课程交付物现状与排版铁律

### 4.1 设计报告（最新版本 `v10`，已同步主版本）
- **主交付路径**：
  - `D:\LanFlowCourseProject\reports\lanflow_design_report.pdf`（同 `lanflow_design_report_v10.pdf`，**53 页、88 个可点击目录链接与 PDF 书签**）
  - `D:\LanFlowCourseProject\reports\lanflow_design_report.docx`（同 `lanflow_design_report_v10.docx`）
  - `D:\LanFlowCourseProject\reports\lanflow_design_report.md`（同 `lanflow_design_report_v10.md`）
- **图表素材**：`D:\LanFlowCourseProject\reports\assets\`（`fig1`～`fig11`，含终端实测图、生命游戏演化图、自编译流程图、消融与三维对照黑白学术图）。
- **必须严守的报告红线（用户反复确认）**：
  1. **全篇纯黑 `#000000` 学术排版**，表格表头浅灰 `#EAEAEA`，代码框浅灰 `#F4F4F4`，**绝不出现任何蓝色文字或蓝色表格**；
  2. **目录必须可点击跳转且带 PDF 侧边书签**（通过 Word COM `TablesOfContents.Add(..., UseHyperlinks=$true)` + `ExportAsFixedFormat(..., CreateBookmarks=1)` 生成并经 PyMuPDF 验签）；
  3. **严禁出现内部开发术语**（`Phase`、`Wave`、`18.1`、`GPT`、`Codex`、`W5_`、`A2` 等）及课程范例名称；
  4. **封面固定格式**：`程序设计语言原理课程设计报告` / `澜语 LanFlow 语言参考手册` / `张宝仁（SY2621121）    许兴城（BY2621126）`（两人同一行，无多余宣传标语）。

### 4.2 答辩汇报 PPT（最新版本 `v4`，已同步主版本）
- **主交付路径**：`D:\LanFlowCourseProject\reports\LanFlow_汇报展示.pptx`（同 `LanFlow_汇报展示_v4.pptx`，16:9 宽屏，**14 页**）。
- **页面主线**：
  `P1 封面` → `P2 动机（不可能三角 + Anthropic Rattle 2026 差异化定位）` → `P3 总体设计（4 对 4 映射）` → `P4 权限沙箱与 audit` → `P5 零标注借用与所有权并发` → `P6 一级管线与轻量协程` → `P7 工程工作量全景（27,566 行条形图 + 6 维能力清单）` → `P8 架构全景` → `P9 对照实验一（12/12 拦截 + 3.2–15.9 ms 延迟）` → `P10 对照实验二（打破安全=慢，1.23× 反超 C11 AoS）` → `P11 消融实验（无 GC 内存与调度重构）` → `P12 实机演示` → `P13 独立自编译与差分` → `P14 信任边界（TCB）与致谢`。
- **必须严守的 PPT 视觉红线（用户明确要求）**：
  1. **无顶部/底部蓝色版边框**，无默认投影；
  2. **极简克制配色**：纯白底 `#FFFFFF` + 深灰正文 `#1A1A1A`/`#595959` + 极浅灰卡片 `#F6F7F9` + **单一北航蓝 `#005BAC`**（仅用于标题、大数字和核心强调，禁止红绿彩色大块）；
  3. **精简大字、通俗易懂**：避免长段文字和晦涩编译行话，靠图表和可视化条形图展现工作量；每次修改后务必经 PowerPoint COM 导出 PNG 逐页肉眼复核无遮挡/孤字换行。

### 4.3 报告与 PPT 自动化构建脚本存档
本次会话的整套构建与质检脚本保存于：  
`C:\Users\brzzz\.gemini\antigravity\brain\aaea5d1e-7883-41e9-80b4-6f5cb30bfb17\scratch\`
- 报告构建链：`build_v10_md.py` → `pandoc` → `style_docx.py` → `word_finish.ps1`
- 图表绘制：`make_rattle_charts.py`、`make_audit_asset.py`、`make_ppt_audit_img.py`
- PPT 构建与逐页导出质检：`build_ppt.py`、`export_ppt_qa.ps1`、`beihang_logo.png`

---

## 5. 本机环境、工具链与排坑备忘

### 5.1 本机已验证工具路径

| 工具 | 实测路径 | 版本 / 用途 |
| :--- | :--- | :--- |
| **Python** | `D:\anaconda\python.exe` | Python `3.13.5`（已装 `lanflow` editable、`pytest`、`python-pptx 1.0.2`、`PyMuPDF`、`Pillow`、`matplotlib`） |
| **GCC (MinGW)** | `D:\c++\bin\gcc.exe` | GCC `8.1.0`（C11 后端与原生性能对比） |
| **Clang** | `D:\tools\llvm-mingw\bin\clang.exe` | Clang `23.1.7`（LLVM 本地后端，不在默认 PATH，代码自动兜底） |
| **Zig** | `D:\tools\zig\zig.exe` | Zig `0.14.0`（`wasm32` / WASI 链接，不在默认 PATH） |
| **Wasmtime** | `D:\tools\wasmtime\wasmtime.exe` | Wasmtime `48.0.11`（WASM / WASI 沙箱执行） |
| **Pandoc + Office COM** | `D:\anaconda\Scripts\pandoc.exe` / Word & PowerPoint COM | 报告 DOCX/PDF 转换与 PPT 逐页导出 PNG |
| **Codex CLI（支持 `gpt-6.3-astra`）** | `C:\Program Files\WindowsApps\OpenAI.Codex_*\app\resources\codex.exe` | `0.179.0-alpha.5.1`（**关键坑点**：PATH 上默认 `codex` 是旧版 `0.162.1`，调 `gpt-6.3-astra` 会报 `model_not_found`，必须动态定位 WindowsApps 下最新桌面内置 `codex.exe`！） |

### 5.2 常用验证与复现指令速查

```powershell
Set-Location D:\LanFlowCourseProject\lanflow

# 1. 全量 282 项自动化回归（耗时约 5~6 分钟）
D:\anaconda\python.exe -m pytest -q

# 2. 快速验证高契约与 AI 缺陷拦截专项测试（45 项，< 1 秒）
D:\anaconda\python.exe -m pytest tests/test_a2_contracts.py -q

# 3. 复现三组对标基准实验（输出 benchmarks/rattle_eval_results.json）
D:\anaconda\python.exe benchmarks/run_rattle_eval.py

# 4. 一键静态契约审计与结构化 JSON 诊断
D:\anaconda\python.exe -m lanflow.cli audit <file.lf> --strict-effects
D:\anaconda\python.exe -m lanflow.cli check <file.lf> --strict-effects --json

# 5. 独立自编译固定点与 28 项原生对拍验证
D:\anaconda\python.exe -m bootstrap.check_codegen --host-reference
```

### 5.3 关键工程避坑提醒
1. **三端与隔离铁律**：任何语法/语义改动须保持 `Interpreter ≡ AST→C11 ≡ SSA→C11` 对等；纯计算程序不得引入线程/网络/Python 依赖或 `@lf_llvm_` 符号（确保 `wasm32-freestanding` 零依赖）。
2. **缓存版本治理**：改动 `backend.py`、`ssa_backend.py`、`native_stdlib.py` 或代码生成后，务必同步更新 `lanflow/cache.py` 缓存版本前缀。
3. **Windows 文件占用锁**：当 Word/PowerPoint/PDF 阅读器正在打开目标文件时直接覆写会报 `PermissionError`，修改报告/PPT 时建议生成递增版本号（如 `v11` / `v5`）再尝试同步覆盖主文件名。
4. **Git 提交边界**：当前 `v2-dev` 工作区含大量未提交的编译器、测试与基准更新；同时子仓库能看到父目录 `../reports/*` 状态，提交代码到 GitHub 时请仅暂存 `lanflow/`、`bootstrap/`、`tests/`、`benchmarks/`、`docs/`、`HANDOVER.md` 等源码与文档，避免将大体积 `.docx`/`.pdf`/`.pptx` 误提交入编译器仓库历史。

---

## 6. 后续优先级待办

### 短期（课程答辩前）
1. **答辩演练与问答准备**：可基于 `LanFlow_汇报展示.pptx`（14 页）生成逐页 30–50 秒口语化讲稿，并重点准备四类高频追问：
   - 与 Anthropic Rattle 的异同（重型定理证明 vs 轻量零证明高契约）；
   - 自举“三步逐字节固定点”为何能证明稳定性 + 宿主机对拍为何才能证明正确性；
   - Auto-SoA 为何能让带安全检查的 LanFlow 在 10 万条记录扫描上反超常规 AoS C11；
   - 信任边界（TCB）与当前原型局限的坦诚回应。
2. **整理并推送 GitHub**：核对 `git diff` 后将近期代码补强、45 项契约测试与 `benchmarks/run_rattle_eval.py` 规范提交并推送至 `origin/v2-dev`。

### 中长期（若继续作为科研/工程项目演进）
1. **优化自举前端性能并收口 2 处严格效应提示**：将 `bootstrap/lanflow_front.lf` 符号查找由线性遍历改为哈希索引，将 3,006 行全量校验从 `2.47s` 压进百毫秒级；补齐第 2977–2978 行 `emitProgram` 的 `effects {io}` 声明并更新固定点记录。
2. **扩大自举语言覆盖面**：向自举后端逐步纳入浮点数、泛型单态化、多线程并发与多文件工程链接。
3. **补齐工业级短板**：构建面向任意长驻复杂堆图对象的确定性内存回收（ARC/区域分析融合），并扩充原生标准库（HTTP/JSON/正则/文件流）与跨平台 CI。

### Phase 32 — SSA → LLVM 局部对象回收
编译器跟踪 move 别名，在同一基本块最后一次使用后，或入口块对象跨块使用后的正常返回处，释放可证明私有的 Map、Atomic、Mutex、Channel 和已在创建块 await 的 Future。await 临时槽移至函数入口。已更新缓存版本。返回、捕获、未知调用、未等待的 Future 等保守跳过，尚未覆盖通用堆对象管理。
Windows 相关测试 24 通过（含 tests/test_phase32_lifetime.py），350 未选。WSL Linux x86-64 Clang 20 -O3，5 万轮文本键 Map、Atomic、Mutex 和 Channel，另 2000 轮 async/await。新旧各 3 次均输出 52000，wait4 峰值 RSS 中位数 45696 → 1536 KiB，耗时中位数 197.05 → 88.91 ms（新版 77.42–164.39 ms，限本用例）。新版单独运行 ASan 含泄漏检测和运行时 UBSan 无报错。
后续优先 33、36，暂缓 31、34、35、37。

### Phase 33 — LLVM 补齐 text_from_utf8
复用 C11 的 UTF-8 校验，按 Bytes 视图长度复制为 Text，返回 Result<Text,Text>，缓存版本已更新。共用用例覆盖中文、表情、截断、空切片及 ? 错误传播。Windows LLVM O0/O3 原生运行返回 42，相关测试 10 通过，另 1 项 C11 零警告检查在 LLVM-MinGW 因未使用函数警告失败（默认 GCC 启动报 WinError 623），该项在 WSL GCC 下通过，解释器及两条 C11 路径均返回 42。未放宽断言。解码出的非空文本仍按运行时普通堆文本处理，未实现通用回收。LLVM tcp_read_bytes / tcp_write_bytes 仍未支持。下一步 36，只做重点验证。

### Phase 36 — 跨后端验证与修复
修复 Python 3.12 命令行参数顺序及 Linux 嵌入 Python 链接顺序。C11 对可选内联辅助函数添加 unused 属性，移除等值条件的冗余括号，保留零警告检查并更新缓存。测试从 PATH 查找 GCC，813、4500、500 在程序内按完整整数比较，避免 POSIX 退出码截断。
自举语法树对比使用原始 parallel_syntax（保留显式线程数与嵌套循环），排除降级阶段 parallel_owned。澜语前端增加并行循环解析、语义与借用检查，未新增自举并行代码生成。
Windows LLVM-MinGW 全量 324 通过、50 失败，修复后分批复测 49+1 项通过，累计覆盖 374 项。WSL GCC/Clang 全量 369 通过、4 项 Zig/Wasmtime 缺失跳过、1 项旧括号文本断言失败；更新断言后包含此项在内的 9 项复测通过。以上为多轮合并结果。WSL backend_matrix.py --strict 的 64 个用例在解释器、AST→C11、SSA→C11、LLVM、LLVM+LTO 下各通过 64 项，合计 320 项。暂缓 31、34、35、37，Phase 32/33 的适用范围与限制仍保留。

### Phase 37 — 自举泛型函数与独立编译工具
bootstrap/lanflow_front.lf 根据调用点推断结果生成具体函数，复用重复实例并支持嵌套、递归、多类型参数；仍沿用 BV 值表示，限制 1024 个实例和单个具体类型名 4096 字节。仅覆盖自举 C11 子集中的直接泛型函数调用，不代表支持完整语言或自举 LLVM。新增 4 个程序及实例数量检查。
从工程根目录运行 python -m bootstrap.check_codegen --install-dir build/stage3（新目录，需 GCC 兼容 C11 编译器）可保留验证通过的第三代编译器、生成的 C 和 lf_boot.h。使用 lanflow-front.exe 文件.lf --emit-c 输出 C11，再以 C 编译器和配套头文件链接。
Windows LLVM-MinGW 和 WSL GCC 各 32 个原生程序通过，第二、三代各自重新生成的 C 均与本平台第一代输出字节一致；统一为 LF 后 SHA-256 为 846116bb21e2ea4ba1dcd76700fa331ebf1b292a56ef42e53f0d43efffeab21c。Linux 额外用两条宿主 C11 路径对照，Windows 另有 6 项相关测试通过。独立第三代编译演示程序打印 LanFlow 和 42。31、34、35 仍暂缓。

### Phase 38 — 无 Python 的自举构建
GitHub v2-dev 已核对 bb856b3 和后续提交 fede9fd49c48c82bacaa48cc71478c6029f99d39。进入 lanflow 后执行 cmake -P bootstrap/selfhost.cmake。以 Phase 37 C 源码为种子，stage2、stage3 及 stage3 重建的 C 逐字节相同。Windows Clang 经 LLVM IR 的自举与 Linux GCC 自举统一 LF 后哈希均为 62f4162cefac15960a66d4bb73d85d3fd4cb5152be725e5dd4b1415fdab69f05。只导出提交的 bootstrap 和 examples 后，Linux 干净构建及跨文件示例返回 42。Windows 14 个示例、Linux 43 个原生程序通过。这是自举子集闭环，直接 SSA→LLVM、并行循环、管道调度、具名 async、select 等仍依赖宿主。详见 bootstrap/README.md。
