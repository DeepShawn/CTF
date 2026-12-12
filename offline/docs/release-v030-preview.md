## 多端离线工具包预发布

- **Windows x64** 解压 ZIP 后打开 `CTFKit.exe`。
- **Linux x64** Debian 和 Ubuntu 安装 DEB 后从应用菜单打开。使用 tar.gz 时，解压后运行 `launch-ctfkit.sh`。
- **Android** 使用 `CTFKit-Android-debug.apk` 在 ARM64 或 x86_64 设备侧载。
- **iPhone / iPad** 在 Safari 打开 [在线工作区](https://deepshawn.github.io/CTF/)，用分享菜单的「添加到主屏幕」。首次联网打开完成后可离线使用。

Apple 原生 SwiftUI 源码已放入 `CTFKit-iOS-Source.zip`。该源码使用 iOS 26 Liquid Glass 导航。预发布阶段的 Apple 下载为源码，原生编译和签名状态见构建记录。[GitHub Actions](https://github.com/DeepShawn/CTF/actions)

适用于所有端的离线 `CTFKit.html` 和 SHA-256 校验清单也随发布提供。
