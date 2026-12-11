# CTFKit for iPhone and iPad

本原生项目在 iOS 26 使用 SwiftUI Liquid Glass 导航。工作区内嵌 CTFKit HTML，通过只监听设备本机的地址加载离线 Python。

在安装 Xcode 26 和 XcodeGen 的 Mac 上，解压源码后运行下面的命令。

```bash
bash build.sh dist/CTFKit.html dist/ios
```

可以在 `dist/ios/project` 打开生成的 Xcode 项目。模拟器包可用于开发测试。设备包需要由对应 Apple 开发者签名后才能安装到 iPhone 或 iPad。
