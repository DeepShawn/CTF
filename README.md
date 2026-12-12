# CTFKit 离线工具包

在桌面浏览器中打开 `CTFKit.html`。文件内嵌 101 个工具、上场前 10 分钟、12 节学习内容、117 段可运行的 Python 代码和 30 项 Kali Linux 手册。第一次打开也能离线计算。[在线工具包](https://deepshawn.github.io/CTF/) · [多端下载说明](https://github.com/DeepShawn/CTF/blob/releases/v0.3.0/docs/platforms.md)

## 按教材查找

[教材目录](https://deepshawn.github.io/CTF/#/book) 收录第 0～8 章的 57 节和 225 个下级条目。可以搜索小节号、起始页或关键词。例如输入 `3.2.2` 或 `186`，就能找到单字节 XOR、已知密钥 XOR 和配套代码。离线 HTML 顶部有相同的入口。代码库 ZIP 中的 `教材索引.md` 也能打开本地脚本和预期输出。

[爆破与枚举](https://deepshawn.github.io/CTF/#/book/enum) 收录 17 个可直接运行的演示。先点单字节 XOR 的「运行示例」，在结果里搜 `Hello` 找到 `0x2a`。打开「逐步运行」，点「运行当前输入」，查看各步的算法和变量。长表格支持本地筛选，复制结果保留全部行。

古典密码、字节位序、字符编码和图像尺寸均可用本地样本演示。账号与压缩包章节提供脱敏日志分析、ZIP 结构检查和安全防护。短摘要碰撞采用固定 16 张卡片的玩具模型。目录中的原理与防护条目只提供对应的说明和核对工具。

## 第一次使用

1. 在首页点「运行 Base64 示例」。输入是 `SGVsbG8=`，输出应该显示 `Hello`。Base64 用可打印字符表示字节，便于复制和传输。
2. 有文件时先保留原件，在「文件识别」中打开副本。文件头部的签名可帮助判断真实格式。进入「文件摘要核对」可记录文件的 SHA-256 指纹。
3. 进入 AES 工具，打开「逐步运行」后点「演示示例」。每步会标出当前操作和变量。点「保存步骤截图」可保存该步的 PNG。
4. 打开「单字节 XOR 爆破」，选择密文格式。运行后看候选密钥、得分和文本。可切换到「全部 256 项」，也可用逐步运行查看当前字节如何异或。[单字节 XOR 工具](https://deepshawn.github.io/CTF/#/tool/modern.xor-single)
5. 在「代码库」里选一个示例，运行后对照预期输出。可导入 `.py`、编辑或恢复示例，也可保存包含独立脚本、预期输出和可复用函数的完整 ZIP。

打开「Kali 指南」即可离线查看命令格式、参数、步骤、输出和排错。保存内置样本 ZIP，在 Kali 终端进入解压后的 `ctfkit-samples` 目录，再按手册运行已安装的命令。每项手册都能打开相关的 Python 示例。「资源」列出比赛和学习平台。

收藏、使用历史与脚本草稿保存在浏览器中。本地 HTML 的记录能否跨重启保留取决于浏览器的文件存储策略。

## 重新构建

需要 Python 3 与 Node.js。源码发布包附有 TesseraUI 的 Web 产物。使用仓库开发分支时，先运行 `git submodule update --init` 取得 TesseraUI。

```bash
python3 -m unittest discover -s tests
python3 scripts/build_portable.py
```

产物为 `dist/CTFKit.html`。第一次构建会下载固定版本的 Pyodide 和 esbuild。可使用 `--runtime-dir` 复用已校验的 Pyodide 缓存，用 `--esbuild` 指定已有的构建工具。

构建分文件网页可运行 `python3 scripts/build_web.py`，得到 `dist/site`。运行 `python3 scripts/build_release_source.py <空目录>` 可导出同一套 Web 发布源码。

## 本机 Python 2.7 与 3

网页内可以用浏览器的 Python 3。需要 Python 2.7 或本机容器时，从「我的」下载 `ctfkit-runner.py`，安装 Docker 后预取镜像并启动。

```bash
docker pull python:2.7.18-slim-buster
docker pull python:3.13-alpine
python3 ctfkit-runner.py --html CTFKit.html
```

从终端输出的 `127.0.0.1` 地址打开脚本页，填写这次启动生成的令牌。运行器用无网络、只读的一次性容器执行脚本，并限制运行时间、内存和输出长度。

## English quick start

Open `CTFKit.html` in a desktop browser. Click **运行 Base64 示例** to decode `SGVsbG8=` into `Hello`. Open **逐步运行** in the AES tool to inspect the current operation and variables, then **保存步骤截图** to export a PNG. The **代码库** page includes an editable Python runner and downloadable examples. **Kali 指南** covers inspection of local files and saved captures. The UI and guides are in Simplified Chinese.
