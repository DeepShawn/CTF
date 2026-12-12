package com.ctfkit.app.ui

import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.PaddingValues
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.rememberLazyListState
import androidx.compose.foundation.lazy.items
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.verticalScroll
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Modifier
import androidx.compose.ui.platform.LocalClipboardManager
import androidx.compose.ui.text.AnnotatedString
import androidx.compose.ui.unit.dp
import com.ctfkit.app.Ctfkit
import com.ctfkit.app.WorkspaceActivity
import androidx.compose.ui.platform.LocalContext
import com.tesseraui.Tessera
import com.tesseraui.TesseraSpace
import com.tesseraui.TesseraText
import com.tesseraui.components.TesseraButton
import com.tesseraui.components.TesseraButtonVariant
import com.tesseraui.components.TesseraCard
import org.json.JSONArray
import org.json.JSONObject

private fun JSONObject.rows(key: String): List<JSONObject> = optJSONArray(key)?.let { array ->
    List(array.length()) { index -> array.getJSONObject(index) }
}.orEmpty()

private fun JSONArray?.textValues(): List<String> = this?.let { items -> List(items.length()) { items.getString(it) } }.orEmpty()

@Composable
internal fun StudyScreen(
    page: String,
    data: JSONObject,
    favorites: Set<String>,
    history: List<String>,
    onOpen: (String, Map<String, Any?>) -> Unit,
) {
    val context = LocalContext.current
    val list = rememberLazyListState()
    var selected by remember(page) { mutableStateOf<JSONObject?>(null) }
    if (selected != null) {
        val item = selected!!
        when (page) {
            "学习" -> LessonDetail(item, { selected = null }, onOpen)
            "代码库" -> ScriptTemplate(item, { selected = null })
            "Kali" -> KaliGuide(item, { selected = null })
        }
        return
    }
    val lessons = remember(data) { data.rows("lessons") }
    val start = remember(data) { data.rows("start") }
    val scripts = remember(data) { data.rows("scripts") }
    val guides = remember(data) { data.rows("guides") }
    val records = when (page) {
        "学习" -> lessons
        "代码库" -> scripts
        "Kali" -> guides
        else -> emptyList()
    }
    LazyColumn(
        Modifier.fillMaxSize(),
        state = list,
        contentPadding = PaddingValues(20.dp),
        verticalArrangement = Arrangement.spacedBy(TesseraSpace.s3),
    ) {
        item { TesseraText(page, style = Tessera.type.title1) }
        if (page == "学习") item {
            TesseraCard {
                TesseraText("上场前 10 分钟", style = Tessera.type.title3)
                for (item in start) {
                    TesseraText(item.getString("title"), style = Tessera.type.label)
                    for (step in item.optJSONArray("steps").textValues()) {
                        TesseraText(step.replace("`", ""), style = Tessera.type.bodySm)
                    }
                }
            }
        }
        if (page == "代码库") item {
            TesseraText("内置 ${scripts.size} 段 Python 示例及预期输出，可离线编辑、运行和逐步查看变量。", style = Tessera.type.bodySm)
            TesseraButton("打开可运行的代码库", onClick = { WorkspaceActivity.open(context, "scripts") })
            StudyZip(data, "scriptArchive", "CTFKit-snippets.zip", "完整代码库")
        }
        if (page == "Kali") item {
            TesseraText("解压内置示例文件后，在 Kali 的终端进入 ctfkit-samples 目录。", style = Tessera.type.bodySm)
            StudyZip(data, "guideArchive", "CTFKit-Kali-samples.zip", "工具手册示例文件")
        }
        items(records, key = { it.getString("id") }) { item ->
            TesseraCard(onClick = { selected = item }, padding = TesseraSpace.s4) {
                TesseraText(item.getString("title"), style = Tessera.type.title3)
                TesseraText(item.getString("summary").replace("`", ""), style = Tessera.type.bodySm)
            }
        }
        if (page == "我的") {
            item { ToolLinks("收藏", favorites.toList(), onOpen) }
            item { ToolLinks("使用历史", history, onOpen) }
            item {
                TesseraCard {
                    TesseraText("CTFKit v" + Ctfkit.version, style = Tessera.type.title3)
                    TesseraText("工具与学习材料采用 MIT 许可协议。", style = Tessera.type.bodySm)
                }
            }
        }
    }
}

@Composable
private fun StudyZip(data: JSONObject, key: String, filename: String, caption: String) {
    val encoded = data.optString(key)
    if (encoded.isNotEmpty()) {
        val archive = remember(encoded, filename, caption) {
            JSONObject().put("name", filename).put("mime", "application/zip")
                .put("data", encoded).put("caption", caption)
        }
        BinaryOutput(archive)
    }
}

@Composable
private fun ToolLinks(title: String, ids: List<String>, onOpen: (String, Map<String, Any?>) -> Unit) {
    TesseraCard {
        TesseraText(title, style = Tessera.type.title3)
        val tools = ids.mapNotNull { Ctfkit.byId[it] }
        if (tools.isEmpty()) TesseraText("暂无记录", style = Tessera.type.caption)
        for (tool in tools) {
            TesseraButton(tool.title, { onOpen(tool.id, emptyMap()) }, variant = TesseraButtonVariant.Text)
        }
    }
}

@Composable
private fun LessonDetail(item: JSONObject, back: () -> Unit, open: (String, Map<String, Any?>) -> Unit) {
    Column(Modifier.fillMaxSize().verticalScroll(rememberScrollState()).padding(20.dp),
        verticalArrangement = Arrangement.spacedBy(TesseraSpace.s3)) {
        TesseraButton("返回学习", back, variant = TesseraButtonVariant.Text)
        TesseraText(item.getString("title"), style = Tessera.type.title1)
        Flowchart(item.optJSONArray("steps").textValues())
        for (paragraph in item.optJSONArray("paragraphs").textValues()) {
            TesseraText(paragraph.replace("`", ""), style = Tessera.type.body)
        }
        ToolLinks("相关工具", item.optJSONArray("tools").textValues(), open)
    }
}

@Composable
private fun ScriptTemplate(item: JSONObject, back: () -> Unit) {
    val clipboard = LocalClipboardManager.current
    Column(Modifier.fillMaxSize().verticalScroll(rememberScrollState()).padding(20.dp),
        verticalArrangement = Arrangement.spacedBy(TesseraSpace.s3)) {
        TesseraButton("返回代码库", back, variant = TesseraButtonVariant.Text)
        TesseraText(item.getString("title"), style = Tessera.type.title1)
        CodeBlock(item.getString("code"))
        TesseraButton("复制代码", { clipboard.setText(AnnotatedString(item.getString("code"))) },
            modifier = Modifier.fillMaxWidth())
        TesseraText("原样运行的输出", style = Tessera.type.title3)
        CodeBlock(item.getString("expected"))
    }
}

@Composable
private fun KaliGuide(item: JSONObject, back: () -> Unit) {
    val clipboard = LocalClipboardManager.current
    Column(Modifier.fillMaxSize().verticalScroll(rememberScrollState()).padding(20.dp),
        verticalArrangement = Arrangement.spacedBy(TesseraSpace.s3)) {
        TesseraButton("返回 Kali 指南", back, variant = TesseraButtonVariant.Text)
        TesseraText(item.getString("title"), style = Tessera.type.title1)
        TesseraText(item.getString("input").replace("`", ""), style = Tessera.type.body)
        TesseraText("用 command -v ${item.getString("command")} 检查是否安装。软件包为 ${item.getString("package")}。",
            style = Tessera.type.bodySm)
        TesseraText("命令格式", style = Tessera.type.title3)
        CodeBlock(item.getString("syntax"))
        TesseraText("跟着操作", style = Tessera.type.title3)
        val code = item.getString("code")
        CodeBlock(code)
        TesseraButton("复制用法", { clipboard.setText(AnnotatedString(code)) }, variant = TesseraButtonVariant.Text)
        val options = item.getJSONArray("options")
        for (index in 0 until options.length()) {
            val option = options.getJSONArray(index)
            TesseraText(option.getString(0), style = Tessera.type.label)
            TesseraText(option.getString(1).replace("`", ""), style = Tessera.type.bodySm)
        }
        TesseraText("输出示例", style = Tessera.type.title3)
        CodeBlock(item.getString("output"))
        TesseraText("如何读结果", style = Tessera.type.title3)
        TesseraText(item.getString("expected").replace("`", ""), style = Tessera.type.body)
        TesseraText("遇到问题时", style = Tessera.type.title3)
        TesseraText(item.getString("help").replace("`", ""), style = Tessera.type.bodySm)
    }
}
