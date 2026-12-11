# Windows、iOS、Android 与 Linux

各端使用 CTFKit 的离线工具配置。桌面版和 iOS 界面内嵌相同的 HTML 工作区。Android 使用原生界面和内嵌 CPython，可直接读取文件并保存逐步演示截图。

| 系统 | 包 | 打开方式 |
|---|---|---|
| Windows x64 | `CTFKit-Windows-x64.zip` | 解压整个目录，再打开其中的 `CTFKit.exe` |
| Linux x64 | `CTFKit-Linux-amd64.deb` 或 `CTFKit-Linux-x64.tar.gz` | Debian 和 Ubuntu 可安装 DEB 后从应用菜单启动。便携包解压后运行 `launch-ctfkit.sh`，需要支持用户命名空间沙箱的 Glibc 桌面环境 |
| Android 7.0+ | `CTFKit-Android-debug.apk` | 用 Android 系统的文件管理器打开 APK。该直装包使用调试签名，支持 ARM64 和 x86_64 |
| iPhone / iPad | Safari 主屏幕版 | 在 Safari 打开在线工具包，从分享菜单选择「添加到主屏幕」。首次在线打开，待 Python 就绪后可使用离线工具 |
| Apple 原生开发包 | `CTFKit-iOS-Simulator.zip` 与 `CTFKit-iOS-unsigned.ipa` | 模拟器包在 Mac 的 Xcode Simulator 中打开。真机 IPA 是无签名开发包，需要适配该设备的 Apple 签名和配置描述文件 |

[发布下载](https://github.com/DeepShawn/CTF/releases/tag/v0.3.0) · [在线工具包](https://deepshawn.github.io/CTF/)

原生 iOS 应用使用 SwiftUI。iOS 26 上的底部导航采用系统 Liquid Glass，较早系统使用 SwiftUI 的常规材质。Safari 主屏幕版使用网页的半透明导航栏。

## 构建

先按单文件文档生成 `dist/CTFKit.html`。桌面打包器需要 Node.js 24。Windows 和 Linux 原生包使用 Electron 隔离工作区与本机 API。

```bash
npm ci --prefix apps/desktop --ignore-scripts
node apps/desktop/package-app.mjs linux dist/CTFKit.html dist/desktop
node apps/desktop/package-app.mjs win32 dist/CTFKit.html dist/desktop
```

Android 使用 JDK 17、SDK 35 与 Gradle 8.11.1。用 `scripts/build_release_source.py` 生成分发源码后，在其中的 `apps/android` 执行 `gradle :app:assembleDebug`。

iOS 需要 Mac 上的 Xcode 26 与 XcodeGen。运行 `bash apps/ios/build.sh dist/CTFKit.html dist/ios` 生成模拟器和设备开发包。签名发行由持有该应用标识的 Apple 开发者完成。

Windows、Linux 和 iOS 版本的脚本编辑器与离线工具页与 Web 共享。Android 原生应用运行 Python 工具并提供代码模板，视频、二维码等浏览器工具可用 Web 版。
