# CTFKit · Android

Android 版，使用 [Jetpack Compose](https://developer.android.com/jetpack/compose) + [TesseraUI](https://github.com/DeepShawn/TesseraUI) 界面，
通过 [Chaquopy](https://chaquo.com/chaquopy/) 在应用内嵌 **Python 3.12**，运行与 Web、Docker 完全相同的 `ctfkit` 包。

- 最低 Android 7.0（API 24），与 TesseraUI 一致；
- 工具页由 `ctfkit manifest` 的工具描述文件自动生成，新增工具不用改 Android 代码；
- 工具在设备上运行。学习、代码库和 Kali 指南使用构建时生成的本地资料。

首页点「Python 工作台」打开离线脚本编辑器，点「教材与完整工具」打开带目录的完整工具集。两者均由系统 WebView 显示内置 HTML。请提前将 WebView 更新到支持 WebAssembly 的版本。应用不申请互联网权限，文件通过系统选择器导入和保存，工作台每次导出文件上限 16 MB。

正式签名版本的应用标识为 `com.ctfkit.app.mobile`，可与旧调试版 `com.ctfkit.app` 共存。两个应用的数据相互独立。

## 构建

需要 Android SDK 35、JDK 17、Gradle 8.11.1、Python 和 Node.js。在离线源码根目录先构建工作区，然后把同一个文件传给 Gradle。

```bash
python3 scripts/build_portable.py
cd apps/android
gradle -PctfkitHtml="$PWD/../../dist/CTFKit.html" :app:assembleRelease
```

输出 `app/build/outputs/apk/release/app-release-unsigned.apk`，发布前需用自己的密钥签名。调试可直接执行 `gradle :app:assembleDebug`，没有指定工作区时将自动构建 HTML。

## 结构

| 文件 | 说明 |
|---|---|
| `app/src/main/python/bridge.py` | Kotlin 与 Python 之间的桥，JSON 进出，与 Web 端 `worker.js` 一致 |
| `app/src/main/kotlin/.../Ctfkit.kt` | 读取 manifest、调用工具的封装 |
| `app/src/main/kotlin/.../ui/HomeScreen.kt` | 工具列表（按章节分类、搜索） |
| `app/src/main/kotlin/.../ui/ToolScreen.kt` | 工具页：由描述文件生成表单、运行、显示结果与讲解 |
| `app/src/main/kotlin/.../ui/StudyScreen.kt` | 学习路径、代码库和 Kali 指南 |
| `app/src/main/kotlin/.../WorkspaceActivity.kt` | 载入内置 HTML，处理工作台文件导入和导出 |
| `app/src/main/kotlin/.../ui/Files.kt` | 系统文件选择、保存和分享 |
| `app/build.gradle.kts` | `chaquopy { sourceSets { srcDir("../../../core") } }` 把仓库根部的 `ctfkit` 打包进来 |

Android 的 Python 工具读取 `core/ctfkit`。平板宽度下首页显示多列工具。文件工具可通过系统文件选择器读取附件，并预览或导出支持的输出。支持逐步运行的工具可导出当前变量和算法步骤的 PNG。
