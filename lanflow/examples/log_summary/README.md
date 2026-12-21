# 离线日志摘要

这是两个本地包。app 读取一个 UTF-8 文本文件，events 按每行第一个空格前的单词分类。匹配区分大小写，忽略空行，未知类型计入 other。它一次读入整个文件，适合小型样例。输入不含凭据或真实用户日志。

从 lanflow 目录执行以下命令。已安装预览包时，把编译器路径改成该包的 bin 目录，在包根目录运行。Windows 可执行文件带 .exe 后缀。

```sh
build/native/lanflow-native pkg lock examples/log_summary/app
build/native/lanflow-native pkg check examples/log_summary/app --locked
build/native/lanflow-native examples/log_summary/app run --offline --locked -- examples/log_summary/events.txt
```

依次应打印 `info=3`、`warn=1`、`error=1` 和 `other=1`。缺少文件参数时退出 2，文件打不开时退出 3。锁含本机路径，在自己的工作副本生成，换目录后重新生成。请先复制样例再编辑，避免改变包内校验文件。

## 试一次修复

1. 在 events/src/events.lf 中把 `info = info + 1` 改为 `info = missing + 1`。重新运行上面的第三条命令，确认旧锁被拒绝。
2. 重跑第一条命令，再运行第三条。定位到 events.lf 中包含 `missing` 的行，恢复为 `info`。
3. 把判断告警的条件改为 `words[0] == "WARN" || words[0] == "TRACE"`。更新锁后再运行。此时 warn 应为 2，other 应为 0。
4. 若安装了 Python 宿主，可用 `python -m lanflow.cli fmt examples/log_summary --check` 检查格式。原生构建和运行只需本机工具链。

自动演练在新建目录进行，全程保留命令与诊断。使用 `cmake -DBUILD=build/native -DWORK=build/first-workshop -P bootstrap/check_workshop.cmake`。
