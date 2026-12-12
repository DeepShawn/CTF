# CTFKit

面向初学者的中文 CTF 工具包。下载一个 HTML 文件即可断网学习和运算。工具、样本、Python 运行时和 Kali 手册均已内置。

[在线使用](https://deepshawn.github.io/CTF/) · [下载离线 HTML](https://github.com/DeepShawn/CTF/releases/latest/download/CTFKit.html) · [最新发布与校验值](https://github.com/DeepShawn/CTF/releases/latest) · [Windows 与 Linux v0.3.0](https://github.com/DeepShawn/CTF/releases/tag/v0.3.0)

## CryptoHack 课程

[进入离线学习手册](https://deepshawn.github.io/CTF/#/courses) · [下载含中文索引的 Python 代码库](https://github.com/DeepShawn/CTF/releases/download/v0.3.8/CTFKit-snippets.zip) · [逐步图解 · 1,444 张 PNG](https://github.com/DeepShawn/CTF/releases/download/v0.3.8/CTFKit-CryptoHack-steps.zip)

按 [CryptoHack 公开目录](https://cryptohack.org/courses/) 的顺序收录五门课的 64 个知识点。英文短标题用于检索，中文讲解和样本独立编写，不收录原题正文和提交答案。每节都能运行示例、逐步检查变量、保存 PNG，并将代码送到 Python 工作台修改。口令和协议风险使用本地演示与防护检查。

| 课程 | 节数 | 试一节 |
| --- | ---: | --- |
| 密码学入门 | 10 | [从已知前缀求循环密钥](https://deepshawn.github.io/CTF/#/courses/ch-intro-10) |
| 模运算 | 11 | [逐轮求模平方根](https://deepshawn.github.io/CTF/#/courses/ch-modular-08) |
| 对称密码 | 14 | [AES 十轮和逆过程](https://deepshawn.github.io/CTF/#/courses/ch-symmetric-07) |
| 公钥密码 | 18 | [DH 共享值](https://deepshawn.github.io/CTF/#/courses/ch-public-key-15) |
| 椭圆曲线 | 11 | [点加与倍点](https://deepshawn.github.io/CTF/#/courses/ch-elliptic-03) |

## 手机安装

- **Android**　[下载 v0.3.8 已签名安装包](https://github.com/DeepShawn/CTF/releases/download/v0.3.8/CTFKit-Android.apk)。打开 APK 安装后，在首页点「Python 工作台」即可写脚本。新版和旧调试版可以同时安装，各自保留数据。
- **iPhone 和 iPad**　用 Safari 打开[在线工具包](https://deepshawn.github.io/CTF/)，点「分享」→「添加到主屏幕」。先联网从主屏幕打开一次，手机底部点「更多」确认缓存完成。另有 [iOS 原生开发包](https://github.com/DeepShawn/CTF/releases/tag/v0.3.8)，真机 IPA 需自行签名。
- **iOS 真机包**　[兼容包 ZIP](https://github.com/DeepShawn/CTF/releases/download/v0.3.8/CTFKit-iOS-unsigned-compat.zip) 在系统「文件」中点一次即可解压，再导入得到的未签名 IPA。需自行签名。
- 竖屏导航可直达工具、Python、教材和代码库。按运行或切换步骤会保留阅读位置，返回教材目录可接着看之前展开的小节。详见[各端说明](offline/docs/platforms.md)。

## 第一次使用

1. 打开 [教材目录](https://deepshawn.github.io/CTF/#/book)，按小节号、页码或关键词搜索。226 个小节会分别载入对应的工具、输入与观察提示。
2. 在 [已知明文演算](https://deepshawn.github.io/CTF/#/book/known) 切换重复假设，观察哪些字节能被推算。进入示例可以查看每一步的算法与变量。
3. 打开 [Python 工作台](https://deepshawn.github.io/CTF/#/python)，点「运行」。完成后在终端输入 `message.upper()` 并按回车。用「逐步运行」可以逐行查看变量。工作台支持导入脚本、数据文件和可直接从压缩包加载的纯 Python 通用 wheel 包。
4. 赛前把单文件保存到本机。断网打开后，先用 Base64 示例确认能看到 Hello。

可以在[密码学入门](docs/cryptography.md)中查看流程图和验算示例。在工具页打开「逐步运行」，可以按步骤核对算法与当前变量，也可以把结果保存为 PNG。

## 版本和源码

网页版与单文件共用 [offline](offline/) 中的发布源码，包括 135 个工具、188 段 Python 示例和 30 项 Kali 手册。阅读[离线说明](offline/docs/portable.md)或下载[代码库](https://github.com/DeepShawn/CTF/releases/latest/download/CTFKit-snippets.zip)与[手册样本](https://github.com/DeepShawn/CTF/releases/latest/download/CTFKit-Kali-samples.zip)。

在仓库根目录使用 Python 3 和 Node.js 构建。首次构建需要联网下载固定版本的打包依赖。

```bash
python3 scripts/build_portable.py
python3 scripts/build_web.py
```

单文件生成在 `dist/CTFKit.html`，分文件网页生成在 `dist/site`。要单独运行离线版测试，请进入 `offline` 目录，执行 `python3 -m unittest discover -s tests -v`。

要从同版未签名真机包生成 iOS 兼容附件，在仓库根目录执行 `python3 scripts/package_ios_compat.py dist/CTFKit-iOS-unsigned.ipa dist`。脚本保留应用文件内容和执行权限，另存为兼容 IPA、只含该 IPA 的 ZIP 和 `SHA256SUMS-iOS-compat.txt`。

原有的 [核心库](core/)、[应用源码](apps/)、[Android 构建说明](apps/android/README.md) 和 [开发环境](env/docker/) 保留在原目录。下面的计划文档记录早期设计。当前工具与样例以 [发布版说明](offline/README.md) 为准。

## 计划文档

| 文档 | 内容 |
|---|---|
| [计划总览](plan/README.md) | 定位、架构、Python 环境、界面设计、版本路线、待决事项 |
| [工具清单](plan/tools.md) | 按教材第 0～8 章逐节列出的工具与各端可用性 |
| [部分内容讲解](plan/explainers.md) | 九个知识点的讲解示范，附可运行代码 |
| [靶场与例题](plan/range.md) | 例题格式、离线验证 flag、本地靶场的安全要求 |
| [示例脚本](plan/snippets/) | 讲解中的代码，Python 2.7 / 3 通用 |

## 使用声明

本项目仅用于学习、CTF 比赛与已获得授权的安全测试。未经授权对他人计算机系统进行扫描、入侵或破坏，违反《中华人民共和国网络安全法》等法律法规。使用者须自行承担因不当使用产生的一切后果。

## 许可协议

本项目以 [MIT 许可协议](LICENSE)发布。第三方组件遵循其各自的许可协议，详见[计划总览第 8 节](plan/README.md#8-开源协议与第三方组件)。

Copyright © 2026 DeepShawn
