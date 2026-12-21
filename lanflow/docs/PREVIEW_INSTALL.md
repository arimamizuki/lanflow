# 本地试装包与复验

本包供本地协作复验自举子集。没有签名、正式版本号或发布授权。项目级分发许可证尚待维护者确认。请勿公开发布。manifest.json 分别记录编译器源码提交与打包工具提交。包内 bootstrap 来自编译器提交，根目录的验证器脚本、说明与日志样例来自打包工具提交。

## 依赖

- Windows x86-64 试装使用 LLVM-MinGW 的 Clang、链接器和 CMake。Linux x86-64 试装使用 Alpine 的 musl 环境、Clang 20、链接器和 CMake。其他架构、Linux 的 glibc 二进制兼容性未验收，建议从源码在目标平台重建。
- 使用 CMake 3.20 或更新版本。Clang 要支持 opaque pointer。命令从 PATH 查找 clang 与 cmake。工具链和操作系统库须事先准备，包内未包含外部工具链、Python、Rust、操作系统镜像或第三方测试资产。复验过程不联网。
- 以本地可信来源的压缩包和独立给出的摘要为准。随包文件可检查损坏，不能证明来源。先运行 `cmake -E sha256sum 包文件名` 核对归档，再解压进新的版本目录。不要覆盖上一版。

## 试装

在空目录里用 `cmake -E tar xzf /absolute/path/preview.tar.gz` 解包。将示例路径换成本机文件名。下面从解压目录运行，Windows 可执行文件带 .exe 后缀。WORK 必须是包目录以外的新路径。

```sh
cmake -P verify_preview.cmake
cmake -DBUILD=bin -DEXAMPLE=examples/log_summary -DWORK=../trial-project -P check_workshop.cmake
cmake -DBUILD=bin -DWORK=../trial-offline -P bootstrap/check_offline.cmake
cmake -P verify_preview.cmake
```

在 `../trial-project/transcript.log` 中找到失效的锁和 events.lf 的错误行，核对编辑前后的计数。要手工重做，请先把 `examples/log_summary` 复制到包外，照其中的 README 操作。不要在校验目录中生成锁或缓存。原生驱动的常用命令为 `bin/lanflow-native <文件或项目> check`、`build --verbose -o 路径` 和 `run --offline`。显式构建命令的日志应包含 `backend: selfhost SSA -> LLVM`。

## 源码重建与恢复

源码种子是 bootstrap/seed.c，按 LF 规范化后摘要见 manifest.json 和 selfhost.cmake。没有替换仓库种子。Linux 可用以下命令冷启动，Windows 将编译工具参数均改为 clang。

```sh
cmake -DCC=gcc -DLL_CLANG=clang -DDIRECT_LLVM=ON -DOUT=../trial-rebuild -P bootstrap/selfhost.cmake
```

升级时分别校验和演练旧目录与新目录，项目锁在移动目录后重新生成。选择新目录的 bin 执行。回退时切换到旧目录的 bin，必要时使用另一缓存目录。未修改系统 PATH、注册表、系统服务或默认编译器。卸载只需移除自己新建的版本目录。先确认目录内没有用户项目，项目、日志和试验目录由使用者另行保管。
