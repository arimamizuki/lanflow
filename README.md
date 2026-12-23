# LanFlow 澜语

这里是 `v2-dev` 开发分支。首次接手请先看交接文档，构建和测试命令在 `lanflow/` 下执行。

1. [搭档交接与 Codex 接手步骤](lanflow/HANDOVER_PHASE43.md)
2. [完整开发规划 · Phase 44–61](lanflow/docs/DEVELOPMENT_PLAN_PHASE44_60.md)
3. [Phase 61 · 开发完成后的 Rattle 对照实验](lanflow/docs/PHASE61_RATTLE_EVALUATION.md)
4. [语言与工具链说明](lanflow/README.md) · [自举构建](lanflow/bootstrap/README.md)
5. [纯 LanFlow x86-64 模拟器（嵌套 Linux 7.0.0 / KVM 实验）](lanflow/experiments/x86_64_nested_linux/README.md)

当前优先验证 Linux 自举，并将直接 LLVM 的代码生成用例和仓库示例纳入统一测试。
