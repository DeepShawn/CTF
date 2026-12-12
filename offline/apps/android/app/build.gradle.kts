plugins {
    id("com.android.application")
    id("org.jetbrains.kotlin.android")
    id("org.jetbrains.kotlin.plugin.compose")
    id("com.chaquo.python")
}

val repository = rootProject.projectDir.resolve("../..").canonicalFile
val studyAssets = layout.buildDirectory.dir("generated/study-assets")
val buildStudy by tasks.registering(Exec::class) {
    workingDir(repository)
    val output = studyAssets.get().file("study.json").asFile
    commandLine("python3", repository.resolve("scripts/build_study.py"), output)
    inputs.dir(repository.resolve("content"))
    inputs.dir(repository.resolve("examples"))
    inputs.dir(repository.resolve("core/ctfkit"))
    inputs.file(repository.resolve("scripts/build_study.py"))
    outputs.file(output)
}
// An explicit path lets the release build embed the exact same bytes as Pages and iOS.
val workspaceAssets = layout.buildDirectory.dir("generated/workspace-assets")
val workspaceHtml = providers.gradleProperty("ctfkitHtml")
val buildWorkspace by tasks.registering {
    val output = workspaceAssets.get().file("CTFKit.html").asFile
    outputs.file(output)
    if (workspaceHtml.isPresent) inputs.file(file(workspaceHtml.get()))
    else listOf("apps/web", "core/ctfkit", "content", "examples", "scripts").forEach { folder ->
        inputs.files(fileTree(repository.resolve(folder)) { exclude("**/node_modules/**", "**/__pycache__/**") })
    }
    doLast {
        output.parentFile.mkdirs()
        if (workspaceHtml.isPresent) file(workspaceHtml.get()).copyTo(output, overwrite = true)
        else project.exec {
            workingDir(repository)
            commandLine("python3", "scripts/build_portable.py", "--output", output)
        }
    }
}
tasks.matching { it.name == "preBuild" }.configureEach {
    dependsOn(buildStudy, buildWorkspace)
}

android {
    namespace = "com.ctfkit.app"
    compileSdk = 35
    defaultConfig {
        applicationId = "com.ctfkit.app"
        minSdk = 24
        targetSdk = 35
        versionCode = 7
        versionName = "0.3.7"
        ndk { abiFilters += listOf("arm64-v8a", "x86_64") }   // 真机 + 模拟器
    }
    buildFeatures { compose = true }
    sourceSets.getByName("main").assets.srcDir(studyAssets)
    sourceSets.getByName("main").assets.srcDir(workspaceAssets)
    kotlinOptions { jvmTarget = "17" }
    compileOptions {
        sourceCompatibility = JavaVersion.VERSION_17
        targetCompatibility = JavaVersion.VERSION_17
    }
    buildTypes {
        release {
            // v0.3.0 used an ephemeral CI debug certificate. Keep both editions installable.
            applicationIdSuffix = ".mobile"
            isMinifyEnabled = false
        }
    }
    packaging {
        resources.excludes += "/META-INF/{AL2.0,LGPL2.1}"
    }
}

// Chaquopy：在 Android 上内嵌 Python 3，运行与 Web、Docker 共用的 ctfkit 包
chaquopy {
    defaultConfig {
        version = "3.12"
        // v0.1 的工具只用标准库，不需要 pip 依赖
    }
    sourceSets {
        getByName("main") {
            srcDir("../../../core")        // 仓库根部 core/ 里的 ctfkit
            srcDir("src/main/python")      // 本应用的 bridge.py
        }
    }
}

dependencies {
    implementation(project(":tessera"))
    implementation(platform("androidx.compose:compose-bom:2024.12.01"))
    implementation("androidx.compose.ui:ui")
    implementation("androidx.compose.foundation:foundation")
    implementation("androidx.activity:activity-compose:1.9.3")
    implementation("androidx.lifecycle:lifecycle-viewmodel-compose:2.8.7")
    debugImplementation("androidx.compose.ui:ui-tooling")
}
