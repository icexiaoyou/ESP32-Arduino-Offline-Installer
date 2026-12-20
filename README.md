# ESP32 Arduino Offline Installer

**Yu Junzhan** · Windows 10/11 · Python 3.12+ · [MIT](LICENSE)

在已经能编译 ESP32 草图的 Windows 电脑上导出开发板核心和工具链，再带到同架构的离线电脑。提供中文图形界面和命令行。适用于课堂环境、实验室和重新装机。

**下载仓库仅得到迁移工具。** 离线目录需要自行从可信电脑导出。没有附带 Espressif 安装包、账号、WiFi 信息、草图或整个 Arduino15 缓存。

## 图形界面

安装带 Tk 的 Python 3.12 或更高版本。在项目目录执行：

~~~powershell
py -3.12 offline.py
~~~

1. 在源电脑点击「检测环境」，检查 Arduino15 路径、核心版本和 Arduino CLI 位置。使用默认板型或填写自己的 FQBN，先做一次「编译测试」。
2. 关闭 IDE。在「离线目录」输入尚不存在的路径，如 D:\Lab\ESP32-copy。点击「导出」，等待完成。目录包含 esp32 子目录及 manifest.json。工具链可能有数 GB，请用空间充足的磁盘和较短的路径。
3. 复制整个目录到目标电脑。目标机应已初始化 Arduino IDE、具备基础工具和 Python。关闭 IDE，选中刚复制的目录，确认 Arduino15 路径后点击「校验并安装」。
4. 点击「编译测试」。程序调用本机 Arduino CLI 编译 Probe/Probe.ino，不上传、不打开串口。重启 IDE，在开发板列表选择实际型号并编译自己的程序。

## 命令行

~~~powershell
py -3.12 offline.py info
py -3.12 offline.py export --folder D:\Lab\ESP32-copy
py -3.12 offline.py install --folder D:\Lab\ESP32-copy
py -3.12 offline.py test --fqbn esp32:esp32:esp32
~~~

可用 `--data D:\Arduino15` 指定数据根目录。默认读取 %LOCALAPPDATA%\Arduino15。导出范围为 packages\esp32，含该目录下全部版本。安装目标若已有 packages\esp32，程序会拒绝覆盖。可用新的测试数据目录验证，不要直接删除现有环境。

## 检查范围和限制

- SHA-256 清单检测传输错误，不证明文件来自可信作者。只使用自己导出的副本，拒绝第三方来历不明的离线包。导出前检查本地平台自定义配置。
- 校验系统和架构、文件清单、核心目录结构；拒绝符号链接和目录联接。复制先写入临时目录，复核后再改名。
- 不迁移其他供应商的工具、builtin 工具、索引、用户库或驱动。若缺少这些前置项，离线编译仍可能失败。先在源机核对 IDE 与 CLI 版本，再在目标机补齐依赖。仅迁移 esp32 目录不保证板卡管理器能离线列出在线索引。
- 目标已存在时不会自动升级或合并。本工具也不适用于 Arduino IDE 1.x portable 布局。
- 运行 `py -3.12 -m unittest -v` 可在临时目录内测试导出与导入、拒绝已改动文件、已有目标和嵌套目标。测试使用模拟文件，尚未完成两台真实电脑之间的离线迁移验收。

[原文 · 解决 Arduino IDE 无法安装 ESP32 的问题](https://blog.csdn.net/weixin_43034503/article/details/128733085) · [Espressif 官方安装文档](https://docs.espressif.com/projects/arduino-esp32/en/latest/installing.html)

Copyright (c) 2026 Yu Junzhan. MIT covers the original tool and documentation. Transferred software retains its own license.
