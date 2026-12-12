# CTFKit 离线工具包

[下载 HTML 单文件](https://github.com/DeepShawn/CTF/releases/download/v0.3.8/CTFKit.html) · [版本说明与校验值](https://github.com/DeepShawn/CTF/releases/tag/v0.3.8)

在桌面浏览器中打开 `CTFKit.html`。文件内嵌 135 个工具、上场前 10 分钟、12 节学习内容、188 段可运行的 Python 代码和 30 项 Kali Linux 手册。第一次打开也能离线计算。[在线工具包](https://deepshawn.github.io/CTF/) · [多端下载说明](https://github.com/DeepShawn/CTF/blob/v0.3.8/docs/platforms.md)

## CryptoHack 课程

[进入课程目录](https://deepshawn.github.io/CTF/#/courses) · [下载带中文索引的脚本 ZIP](https://github.com/DeepShawn/CTF/releases/download/v0.3.8/CTFKit-snippets.zip)

按 [CryptoHack 公开目录](https://cryptohack.org/courses/) 的 5 门课程、64 节课组织。密码学入门 10 节，模运算 11 节，对称密码 14 节，公钥密码 18 节，椭圆曲线 11 节。只用英文短标题定位，讲解和样本独立编写。口令及协议风险采用离线防护示范。

1. 在首页打开「CryptoHack 课程」，也可在「更多」中找到。输入英文短标题或中文关键词。建议先从「密码学入门」开始。
2. 点「运行示例」，展开「对照预期输出」检查结果。「逐步回放」展示原始主代码每次执行后变化的变量和输出，可以拖动进度或保存单步 PNG。
3. 点「送到 Python 工作台」，按「自己改一处」的提示改一个值。工作台的逐步运行会记录修改后的代码。点「标为学会」后可筛选未学会的课次。进度只记录在当前浏览器或应用内。
4. 断网时也可解压代码库，打开「CryptoHack 课程索引.md」。每个脚本均含输入和必要的辅助函数，可在 Python 3.10 及以上独立执行。

## 手机上手

Android 用户可下载 [APK](https://github.com/DeepShawn/CTF/releases/download/v0.3.8/CTFKit-Android.apk)。首页的「Python 工作台」打开脚本编辑器，「教材与完整工具」打开内置工作区。新版可与旧调试版共存，数据各自保存。

iPhone 或 iPad 用户在 Safari 打开[在线工具包](https://deepshawn.github.io/CTF/)，点「分享」→「添加到主屏幕」。先联网从主屏幕打开一次，在手机底部点「更多」，看到「离线缓存已就绪」后，再断网重开验证。系统清理网站数据后需重新联网缓存。Release 的原生 IPA 未签名，安装需要 Apple 签名与描述文件。

手机竖屏下，底部的「更多」可以进入 CryptoHack 课程、赛前学习、Kali 指南、平台资源和收藏与历史。在教材目录搜索小节并进入工具，返回时会恢复筛选、展开状态和阅读位置。用「逐步运行」看代码时，只有编辑器内的高亮行会跟随步骤移动。

## Python 工作台

进入 [Python 工作台](https://deepshawn.github.io/CTF/#/python)，在顶部点「运行」。第一段脚本会把文字转换成 UTF-8 字节，再编码成 Base64。终端应该显示 `Hello, CTFKit!`、字节数 `14` 和 `SGVsbG8sIENURktpdCE=`。接着在终端输入 `message.upper()` 并按回车，输出为 `'HELLO, CTFKIT!'`。

- **录制步骤**　从「从示例新建」选「循环与变量回放」，点「逐步运行」。高亮行即将执行。点「下一步」观察 `total` 从 0 变为 2、5、10。可拖动进度条或保存当前步骤的 PNG。只记录当前文件的前 240 步，「变量」面板展示运行结束后的值。
- **输入与参数**　展开「运行设置」。`input()` 每次读取一行，标准输入可提前填好。支持 WebAssembly JSPI 的浏览器也可留空，运行时在终端逐行回答。命令行参数框输入 `"hello world" 42`，脚本中的 `sys.argv[1:]` 是 `['hello world', '42']`。
- **脚本与终端**　每次运行整个脚本都会新建解释器。终端可继续使用这次的变量、函数与文件。Ctrl 或 ⌘ + Enter 运行脚本，Shift + Enter 发送选区或当前行，Ctrl 或 ⌘ + F 查找替换，Ctrl 或 ⌘ + S 下载脚本。终端中用 Shift + Enter 换行，↑ 和 ↓ 查历史。卡住时点「停止」。
- **多文件与库**　可导入 UTF-8 的 `.py`、数据文件以及能直接从 ZIP 导入的 Python 3 通用 `-none-any.whl` 包。导入 `helper.py` 后在另一个脚本写 `import helper`，再运行该脚本。内置 CPython 3.14、常用标准库和 ctfkit。依赖需自行带齐。浏览器不提供本机系统命令、桌面窗口和原生扩展安装。
- **离线保存**　代码库的「在工作台打开」会把当前代码带入新标签。脚本草稿随浏览器保存，重要代码请额外下载。数据、终端与运行结果只在本页保留。再次运行脚本前，先到「文件」下载生成的文件。工作区最多导入 32 个文件，共 16 MB，单个脚本上限 512 KB。只运行自己理解的代码。

下面的脚本把导入的 `data.bin` 前 16 个字节转换为十六进制，写入 `header.txt`。可在「文件」中下载结果。脚本在浏览器的临时目录处理副本。

```python
from pathlib import Path

raw = Path("data.bin").read_bytes()
header = raw[:16].hex(" ")
print(header)
Path("header.txt").write_text(header, encoding="utf-8")
```

## 按教材查找

[教材目录](https://deepshawn.github.io/CTF/#/book) 收录第 0～8 章的 57 节和 226 个三级小节。每个小标题都可打开带预设参数、样本和观察提示的工具。多个小节可以使用同一个工具的不同模式。首页可直接输入小节号，目录还可按页码或关键词检索。代码 ZIP 中的 `教材索引.md` 按小节列出操作与提示，并链接到本地脚本和预期输出。

先打开 [3.2.5 DES](https://deepshawn.github.io/CTF/#/tool/modern.block/3.2.5)，结果应为 `85e813540f0ab405`。点「下一小节」切到 [3.2.6 AES](https://deepshawn.github.io/CTF/#/tool/modern.block/3.2.6)，工具会更换密钥长度和输入，得到 `69c4e0d86a7b0430d8cdb78070b4c55a`。从「逐步运行」进入每一轮，查看算法、变量和当前状态。

[爆破与枚举](https://deepshawn.github.io/CTF/#/book/enum) 收录 17 个可直接运行的演示。先点单字节 XOR 的「运行示例」，在结果里搜 `Hello` 找到 `0x2a`。打开「逐步运行」，点「运行当前输入」，查看各步的算法和变量。长表格支持本地筛选，复制结果保留全部行。

古典密码、字节位序、字符编码和图像尺寸均可用本地样本演示。账号与压缩包章节提供脱敏日志分析、ZIP 结构检查和安全防护。短摘要碰撞采用固定 16 张卡片的玩具模型。目录中的原理与防护条目只提供对应的说明和核对工具。

## 已知明文攻击

[已知明文专题](https://deepshawn.github.io/CTF/#/book/known) 有 7 个离线演示。先看表格中同一段密文如何随假设变化，再点「打开演算，修改输入」。每个演示都能查看代码、核对回代和保存步骤截图。

1. [只计算已知位置](https://deepshawn.github.io/CTF/#/tool/modern.known-plain/kpa-xor) 用 `Hel` 对齐 `62 4f 46`，得到 `2a 2a 2a`。没有其他条件时，末两项显示 `??`。
2. [单字节重复](https://deepshawn.github.io/CTF/#/tool/modern.known-plain/kpa-single) 假设周期为 1，结果为 `Hello`。把已知片段换成 `Hey` 再运行，可以看到矛盾发生在哪个字节。
3. [中间片段](https://deepshawn.github.io/CTF/#/tool/modern.known-plain/kpa-repeat) 以字节为单位填偏移。也可选择十六进制明文，用 `??` 跳过一个未知字节。
4. [古典密码](https://deepshawn.github.io/CTF/#/tool/classical.known-plain) 支持凯撒、维吉尼亚、仿射和二阶希尔。用剩余字母检查已知前缀所推导的参数。多个相容候选需另找已知片段区分。

## 第一次使用

1. 在首页点「运行 Base64 示例」。输入是 `SGVsbG8=`，输出应该显示 `Hello`。Base64 用可打印字符表示字节，便于复制和传输。
2. 有文件时先保留原件，在「文件识别」中打开副本。文件头部的签名可帮助判断真实格式。进入「文件摘要核对」可记录文件的 SHA-256 指纹。
3. 进入 AES 工具，打开「逐步运行」后点「演示示例」。每步会标出当前操作和变量。点「保存步骤截图」可保存该步的 PNG。
4. 打开「单字节 XOR 爆破」，选择密文格式。运行后看候选密钥、得分和文本。可切换到「全部 256 项」，也可用逐步运行查看当前字节如何异或。[单字节 XOR 工具](https://deepshawn.github.io/CTF/#/tool/modern.xor-single)
5. 在「代码库」里选一个示例，运行后对照预期输出。可导入 `.py`、编辑或恢复示例，也可保存包含独立脚本、预期输出和可复用函数的完整 ZIP。

打开「Kali 指南」即可离线查看命令格式、参数、步骤、输出和排错。保存内置样本 ZIP，在 Kali 终端进入解压后的 `ctfkit-samples` 目录，再按手册运行已安装的命令。每项手册都能打开相关的 Python 示例。「资源」列出比赛和学习平台。

收藏、使用历史与脚本草稿保存在浏览器中。本地 HTML 的记录能否跨重启保留取决于浏览器的文件存储策略。

## 重新构建

需要 Python 3 与 Node.js。发布版附有 TesseraUI 的 Web 产物。在仓库主分支中请先进入 `offline` 目录。下载版本标签的源码后，直接在解压目录运行下面的命令。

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

工作台内嵌了已打包的 CodeMirror 编辑器。只有升级编辑器时才需要在 `scripts/editor` 中运行 `npm ci` 和 `npm run build`。本地已有 Playwright 及相应浏览器时，可运行 `node tests/python-desk.cjs` 检查离线工作台。使用环境变量 `BROWSER` 选择 chromium、firefox 或 webkit，`BROWSER_PATH` 可指定本机可执行文件。
