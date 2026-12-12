# CTFKit for iPhone and iPad

本原生项目在 iOS 26 使用 SwiftUI Liquid Glass 导航。工作区内嵌 CTFKit HTML，通过只监听设备本机的地址加载离线 Python。

在安装 Xcode 26 和 XcodeGen 的 Mac 上，解压源码后运行下面的命令。

```bash
bash build.sh dist/CTFKit.html dist/ios
```

可以在 `dist/ios/project` 打开生成的 Xcode 项目。模拟器包可用于开发测试。设备包需要由对应 Apple 开发者签名后才能安装到 iPhone 或 iPad。

## 在自己的设备上运行

1. 从 Release 下载 `CTFKit-iOS-Source.zip` 并解压。包内已包含同版 `dist/CTFKit.html`。在解压目录执行上面的构建命令。
2. 打开 `dist/ios/project/CTFKit.xcodeproj`，选择 CTFKit 目标的 Signing & Capabilities，并选择自己的开发团队。如需修改应用标识，请使用自己可签名的标识。
3. 在 Xcode 中选择已连接的 iPhone 或 iPad，执行 Run。最低系统版本为 iOS 17。真机未签名 IPA 无法直接在普通设备上安装。

不使用 Xcode 时，在 Safari 打开 [Pages](https://deepshawn.github.io/CTF/)，点「分享」→「添加到主屏幕」。从主屏幕联网打开一次，等离线缓存完成后，再断网重开验证。
