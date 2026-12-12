## CryptoHack 五门课的离线学习手册

[打开课程目录](https://deepshawn.github.io/CTF/#/courses) · [下载单文件 HTML](https://github.com/DeepShawn/CTF/releases/download/v0.3.8/CTFKit.html) · [下载 Python 代码与讲解](https://github.com/DeepShawn/CTF/releases/download/v0.3.8/CTFKit-snippets.zip)

按 CryptoHack 在 2026 年 12 月 12 日公开的五门课程逐节配套。英文短标题用于定位。每节都有原创中文讲解、算法流程、独立 Python 示例、预期输出、变量回放和修改建议。不收录原题正文、官方附件、提交答案或 flag。涉及口令和协议安全的课次用本地样本演示派生、完整性校验和参数检查。

| 课程 | 节数 | 从这里开始 |
| --- | ---: | --- |
| 密码学入门 | 10 | [已知明文与循环密钥](https://deepshawn.github.io/CTF/#/courses/ch-intro-10) |
| 模运算 | 11 | [模平方根的逐轮修正](https://deepshawn.github.io/CTF/#/courses/ch-modular-08) |
| 对称密码 | 14 | [AES 的十轮与逆过程](https://deepshawn.github.io/CTF/#/courses/ch-symmetric-07) |
| 公钥密码 | 18 | [从公钥算到密文](https://deepshawn.github.io/CTF/#/courses/ch-public-key-02) |
| 椭圆曲线 | 11 | [点加与倍点](https://deepshawn.github.io/CTF/#/courses/ch-elliptic-03) |

## 第一次使用

1. 在首页点「CryptoHack 课程」，或在手机的「更多」里打开。按英文短标题、课次或中文知识点搜索。
2. 点「运行示例」对照输出。「逐步回放」可看原始示例每一步执行后的变化，点「保存本步截图」导出 PNG。
3. 点「送到 Python 工作台」再修改一个输入。工作台的「逐步运行」能检查修改后的变量。点「标为学会」仅在本机记录进度。
4. 代码库共 188 段。解压 ZIP 后打开 `CryptoHack 课程索引.md`，可找到每个脚本和对应的输出。135 个原有工具、教材目录及 30 项 Kali 指南继续保留。

## 手机与电脑

- **Android**　[已签名 APK](https://github.com/DeepShawn/CTF/releases/download/v0.3.8/CTFKit-Android.apk) 延续 v0.3.7 的签名。支持 Android 7.0 以上的 arm64 和 x86-64 设备。带 unsigned 的 APK 供自行签名使用。
- **iPhone 和 iPad**　支持 iOS 17 及以上。[兼容包 ZIP](https://github.com/DeepShawn/CTF/releases/download/v0.3.8/CTFKit-iOS-unsigned-compat.zip) 在「文件」里轻点一次，导入解压出的 IPA。也可以[直接下载 IPA](https://github.com/DeepShawn/CTF/releases/download/v0.3.8/CTFKit-iOS-unsigned.ipa)。两种下载均为未签名的同一真机包，需要适用于设备的签名与描述文件。另附 Xcode 源码和模拟器包。
- **Safari 主屏幕版**　在 Safari 打开 [Pages](https://deepshawn.github.io/CTF/)，分享后选「添加到主屏幕」。从主屏幕联网打开一次，确认「离线缓存已就绪」，再断网重开运行示例。
- **电脑**　下载本版 HTML 单文件即可断网使用。早期 Windows 与 Linux 桌面包保留在 [v0.3.0](https://github.com/DeepShawn/CTF/releases/tag/v0.3.0)，本次课程更新以新版 HTML 为准。

下载后可用 `SHA256SUMS.txt` 核对文件。请在比赛前确认允许使用的资料范围，并在实际设备上断网试运行。
