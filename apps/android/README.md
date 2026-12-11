# CTFKit · Android

Android 版，使用 [Jetpack Compose](https://developer.android.com/jetpack/compose) + [TesseraUI](https://github.com/DeepShawn/TesseraUI) 界面，
通过 [Chaquopy](https://chaquo.com/chaquopy/) 在应用内嵌 **Python 3.12**，运行与 Web、Docker 完全相同的 `ctfkit` 包。

- 最低 Android 7.0（API 24），与 TesseraUI 一致；
- 工具页由 `ctfkit manifest` 的工具描述文件自动生成，新增工具不用改 Android 代码；
- 工具在设备上运行。学习、代码库和 Kali 指南使用构建时生成的本地资料。

## 构建

需要 Android SDK（platform 35、build-tools 35）、JDK 17。TesseraUI 以 Git 子模块方式引入，先确保已拉取：

```bash
git submodule update --init
cd apps/android
# local.properties 里写 sdk.dir=<Android SDK 路径>，或设置 ANDROID_HOME
gradle :app:assembleDebug
```

产物：`app/build/outputs/apk/debug/app-debug.apk`（约 45 MB，含两套 ABI 的 Python 运行时）。
正式发布时按 `arm64-v8a`、`x86_64` 分包可减小体积。

## 结构

| 文件 | 说明 |
|---|---|
| `app/src/main/python/bridge.py` | Kotlin 与 Python 之间的桥，JSON 进出，与 Web 端 `worker.js` 一致 |
| `app/src/main/kotlin/.../Ctfkit.kt` | 读取 manifest、调用工具的封装 |
| `app/src/main/kotlin/.../ui/HomeScreen.kt` | 工具列表（按章节分类、搜索） |
| `app/src/main/kotlin/.../ui/ToolScreen.kt` | 工具页：由描述文件生成表单、运行、显示结果与讲解 |
| `app/src/main/kotlin/.../ui/StudyScreen.kt` | 学习路径、代码库和 Kali 指南 |
| `app/src/main/kotlin/.../ui/Files.kt` | 系统文件选择、保存和分享 |
| `app/build.gradle.kts` | `chaquopy { sourceSets { srcDir("../../../core") } }` 把仓库根部的 `ctfkit` 打包进来 |

Android 的 Python 工具读取 `core/ctfkit`。平板宽度下首页显示多列工具。文件工具可通过系统文件选择器读取附件，并预览或导出支持的输出。支持逐步运行的工具可导出当前变量和算法步骤的 PNG。

代码库可阅读和复制示例。脚本编辑及运行见 Web 单文件版。[离线 HTML 使用说明](../../docs/portable.md)

`assembleDebug` 已通过。签名发布、设备交互测试和 Google Play 上架待完成。
