# Windows、iOS、Android 与 Linux

本次 v0.3.7 发布 Android、iOS 开发包和离线 HTML。两个移动端均内嵌相同的工作区。Windows 与 Linux 桌面安装包仍为 v0.3.0，可在桌面浏览器中打开最新 HTML。

| 系统 | 包 | 打开方式 |
|---|---|---|
| Windows x64 | `CTFKit-Windows-x64.zip` | 解压整个目录，再打开其中的 `CTFKit.exe` |
| Linux x64 | `CTFKit-Linux-amd64.deb` 或 `CTFKit-Linux-x64.tar.gz` | Debian 和 Ubuntu 可安装 DEB 后从应用菜单启动。便携包解压后运行 `launch-ctfkit.sh`，需要支持用户命名空间沙箱的 Glibc 桌面环境 |
| Android 7.0+ | `CTFKit-Android.apk` | 用 Android 系统的文件管理器打开 APK。正式签名包支持 ARM64 和 x86_64，可与旧调试版共存，数据互相独立 |
| iPhone / iPad | Safari 主屏幕版 | 在 Safari 打开在线工具包，从分享菜单选择「添加到主屏幕」。从主屏幕联网打开一次，手机点「更多」核对缓存状态，然后断网重开验证 |
| Apple 原生开发包 | `CTFKit-iOS-Simulator.zip` 与 `CTFKit-iOS-unsigned.ipa` | 模拟器包在 Mac 的 Xcode Simulator 中打开。真机 IPA 是无签名开发包，需要适配该设备的 Apple 签名和配置描述文件 |

[移动端 v0.3.7](https://github.com/DeepShawn/CTF/releases/tag/v0.3.7) · [桌面端 v0.3.0](https://github.com/DeepShawn/CTF/releases/tag/v0.3.0) · [在线工具包](https://deepshawn.github.io/CTF/)

原生 iOS 应用使用 SwiftUI。iOS 26 上的底部导航采用系统 Liquid Glass，较早系统使用 SwiftUI 的常规材质。Safari 主屏幕版使用网页的半透明导航栏。

## 构建

先按单文件文档生成 `dist/CTFKit.html`。桌面打包器需要 Node.js 24。Windows 和 Linux 原生包使用 Electron 隔离工作区与本机 API。

```bash
npm ci --prefix apps/desktop --ignore-scripts
node apps/desktop/package-app.mjs linux dist/CTFKit.html dist/desktop
node apps/desktop/package-app.mjs win32 dist/CTFKit.html dist/desktop
```

Android 使用 JDK 17、SDK 35 与 Gradle 8.11.1。在 `apps/android` 执行 `gradle -PctfkitHtml="$PWD/../../dist/CTFKit.html" :app:assembleRelease`，再用自己的签名密钥和 Android SDK 中的 apksigner 签名。

iOS 需要 Mac 上的 Xcode 26 与 XcodeGen。运行 `bash apps/ios/build.sh dist/CTFKit.html dist/ios` 生成模拟器和设备开发包。签名发行由持有该应用标识的 Apple 开发者完成。

Android 首页的「Python 工作台」与「教材与完整工具」均打开内置页面。建议赛前更新 Android System WebView，离线试运行脚本、视频和二维码工具。
