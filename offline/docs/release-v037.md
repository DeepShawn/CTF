## 在手机上使用 CTFKit

- **Android 直接安装**　[下载已签名的 APK](https://github.com/DeepShawn/CTF/releases/download/v0.3.7/CTFKit-Android.apk)，在系统「文件」里打开安装。支持 Android 7.0 及以上的 ARM64 和 x86-64 设备。新版独立安装，保留 v0.3.0 调试版及其数据。建议赛前更新系统 WebView。
- **iPhone 和 iPad**　用 Safari 打开 [CTFKit](https://deepshawn.github.io/CTF/)，点「分享」→「添加到主屏幕」。从主屏幕联网打开一次，在手机底部点「更多」，等到「离线缓存已就绪」，再断网重开并运行 Base64 示例。看到 Hello 即可。
- **iOS 原生包**　支持 iOS 17 起的设备，iOS 26 使用系统 Liquid Glass 导航。[真机 IPA](https://github.com/DeepShawn/CTF/releases/download/v0.3.7/CTFKit-iOS-unsigned.ipa) 未签名，需要 Apple 签名及相应描述文件才能安装。另附 [Xcode 源码包](https://github.com/DeepShawn/CTF/releases/download/v0.3.7/CTFKit-iOS-Source.zip)和模拟器包。
- **电脑**　[离线 HTML 单文件](https://github.com/DeepShawn/CTF/releases/download/v0.3.7/CTFKit.html) 可直接用现代浏览器打开。[Windows 与 Linux 桌面版](https://github.com/DeepShawn/CTF/releases/tag/v0.3.0) 保留在 v0.3.0。

## 本次更新

- Android 工作台为系统状态栏和底部手势区预留空间。iOS 本机页面服务只在回环网络打开，启动检查会验证 Python 的实际输出。
- 手机竖屏底部可直接切换工具、Python、教材目录和代码库。「更多」收纳赛前学习、Kali 指南、平台资源和收藏与历史。
- 运行、填入示例、清空、切换讲解和逐步回放时保持阅读位置。返回教材目录会恢复当前标签页里的筛选、展开的小节和滚动位置。
- 两个移动端均内置同一份离线工作区，含 135 个工具、124 段示例和 30 项 Kali 指南。在 Python 工作台可导入脚本、执行代码、查看变量并保存步骤截图。
- 下载文件可按附件 `SHA256SUMS.txt` 逐项核对。赛前请在实际使用的设备上断网试运行，单独保存重要脚本和结果。

供开发者使用的 `CTFKit-Android-unsigned.apk` 需自行签名。直接安装请选 `CTFKit-Android.apk`。
