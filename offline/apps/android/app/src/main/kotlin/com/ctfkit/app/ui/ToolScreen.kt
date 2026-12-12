package com.ctfkit.app.ui

import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.horizontalScroll
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.verticalScroll
import androidx.compose.runtime.*
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.platform.LocalClipboardManager
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.semantics.heading
import androidx.compose.ui.semantics.semantics
import androidx.compose.ui.text.AnnotatedString
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.unit.dp
import com.ctfkit.app.Ctfkit
import com.ctfkit.app.Field
import com.ctfkit.app.Tool
import com.tesseraui.Tessera
import com.tesseraui.TesseraRadius
import com.tesseraui.TesseraSpace
import com.tesseraui.TesseraText
import com.tesseraui.components.*
import com.tesseraui.icons.TesseraIcon
import com.tesseraui.icons.TesseraIcons
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.launch
import kotlinx.coroutines.withContext
import org.json.JSONArray
import org.json.JSONObject

@Composable
fun ToolScreen(
    toolId: String,
    onBack: () -> Unit,
    initialParams: Map<String, Any?> = emptyMap(),
    favorite: Boolean = false,
    onFavorite: (() -> Unit)? = null,
    onResult: (() -> Unit)? = null,
) {
    val t = Ctfkit.byId[toolId] ?: return
    val scope = rememberCoroutineScope()
    val clipboard = LocalClipboardManager.current
    val context = LocalContext.current
    // 参数状态：字段 id -> 值
    val values = remember(toolId) {
        mutableStateMapOf<String, Any?>().apply {
            (t.inputs + t.options).forEach { f -> put(f.id, initialParams[f.id] ?: f.default ?: defaultFor(f)) }
        }
    }
    var output by remember(toolId) { mutableStateOf<JSONObject?>(null) }
    var running by remember(toolId) { mutableStateOf(false) }
    var explainTab by remember(toolId) { mutableIntStateOf(0) }
    var sourceText by remember(toolId) { mutableStateOf<String?>(null) }
    val playback = remember(toolId) { TracePlayback() }
    val tabs = if (t.traceWhen != null) listOf("原理", "逐步运行", "Python 代码") else listOf("原理", "Python 代码")

    fun readParams() = JSONObject().apply { values.forEach { (key, value) -> put(key, value) } }

    fun run() {
        running = true
        scope.launch {
            val params = readParams()
            val r = withContext(Dispatchers.IO) { Ctfkit.run(toolId, params) }
            output = r
            if (r.optBoolean("ok")) onResult?.invoke()
            running = false
        }
    }

    // live 工具：参数变化后自动运行（简单防抖）
    LaunchedEffect(toolId) {
        if (initialParams.isNotEmpty() || (t.live && t.examples.isEmpty())) run()
    }

    Column(Modifier.fillMaxSize().padding(WindowInsets.safeDrawing.asPaddingValues())) {
        // 顶栏
        Row(Modifier.fillMaxWidth().padding(horizontal = 8.dp, vertical = 6.dp),
            verticalAlignment = Alignment.CenterVertically) {
            TesseraIconButton(icon = TesseraIcons.ArrowLeft, onClick = onBack, contentDescription = "返回")
            TesseraText(t.title, style = Tessera.type.title3, modifier = Modifier.weight(1f).padding(start = 4.dp))
            if (onFavorite != null) TesseraButton(if (favorite) "已收藏" else "收藏", onFavorite,
                size = com.tesseraui.components.TesseraButtonSize.Sm,
                variant = com.tesseraui.components.TesseraButtonVariant.Text)
        }
        Column(Modifier.fillMaxSize().weight(1f).verticalScroll(rememberScrollState())
            .padding(horizontal = 20.dp), verticalArrangement = Arrangement.spacedBy(14.dp)) {
            Row(horizontalArrangement = Arrangement.spacedBy(6.dp)) {
                if (t.chapter.isNotEmpty()) TesseraTag("教材 " + t.chapter, tone = TesseraTone.Accent)
                TesseraTag("离线可用", tone = TesseraTone.Success, icon = TesseraIcons.Check)
            }
            TesseraText(t.summary, style = Tessera.type.bodySm, color = Tessera.colors.textSecondary)

            // 参数表单
            TesseraCard {
                val visible = visibleFields(t, values)
                for (f in visible) {
                    FieldEditor(f, values[f.id]) { values[f.id] = it; if (t.live) run() }
                    Spacer(Modifier.height(10.dp))
                }
                Row(horizontalArrangement = Arrangement.spacedBy(10.dp)) {
                    TesseraButton(if (t.live) "运行" else "运行", onClick = { run() }, icon = TesseraIcons.Play,
                        loading = running)
                    if (t.examples.isNotEmpty()) {
                        TesseraButton("填入示例", onClick = {
                            val ex = t.examples.first()
                            (t.inputs + t.options).forEach { f -> values[f.id] = ex[f.id] ?: f.default ?: defaultFor(f) }
                            run()
                        }, variant = com.tesseraui.components.TesseraButtonVariant.Secondary)
                    }
                }
            }

            // 结果
            TesseraCard {
                Row(verticalAlignment = Alignment.CenterVertically) {
                    TesseraText("结果", style = Tessera.type.title3, modifier = Modifier.weight(1f))
                    val out = output
                    if (out != null && out.optBoolean("ok")) {
                        TesseraButton("复制", onClick = {
                            clipboard.setText(AnnotatedString(outputToText(out.getJSONObject("output"))))
                        }, size = com.tesseraui.components.TesseraButtonSize.Sm,
                            variant = com.tesseraui.components.TesseraButtonVariant.Secondary, icon = TesseraIcons.Copy)
                        val resultText = outputToText(out.getJSONObject("output"))
                        if (resultText.isNotEmpty()) TesseraButton("分享", onClick = { shareText(context, resultText) },
                            size = com.tesseraui.components.TesseraButtonSize.Sm,
                            variant = com.tesseraui.components.TesseraButtonVariant.Text)
                    }
                }
                Spacer(Modifier.height(10.dp))
                OutputView(output, running)
            }

            // 讲解
            TesseraCard {
                TesseraText("讲解", style = Tessera.type.title3)
                Spacer(Modifier.height(8.dp))
                TesseraSegmentedControl(
                    options = tabs,
                    selectedIndex = explainTab,
                    onSelect = { idx ->
                        explainTab = idx
                        if (idx == tabs.lastIndex && sourceText == null) {
                            scope.launch { sourceText = withContext(Dispatchers.IO) { Ctfkit.source(toolId) } }
                        }
                    }, small = true,
                )
                Spacer(Modifier.height(10.dp))
                when (tabs[explainTab]) {
                    "原理" -> {
                        if (t.flowchart.isNotEmpty()) {
                            Flowchart(t.flowchart)
                            Spacer(Modifier.height(TesseraSpace.s4))
                        }
                        MarkdownText(t.principle)
                    }
                    "逐步运行" -> TracePanel(t, playback, ::readParams)
                    else -> {
                        val s = sourceText
                        if (s == null) TesseraSkeleton(Modifier.fillMaxWidth().height(200.dp))
                        else CodeBlock(s)
                    }
                }
            }
            Spacer(Modifier.height(40.dp))
        }
    }
}

private fun defaultFor(f: Field): Any? = when (f.type) {
    "number" -> 0
    "switch" -> false
    "segmented", "select" -> f.choices.firstOrNull() ?: ""
    else -> ""
}

private fun visibleFields(t: Tool, values: Map<String, Any?>): List<Field> =
    (t.inputs + t.options).filter { f ->
        f.visibleWhen.all { (k, allowed) -> allowed.contains(values[k]?.toString()) }
    }

@Composable
private fun FieldEditor(f: Field, value: Any?, onChange: (Any?) -> Unit) {
    when (f.type) {
        "text" -> TesseraTextArea(value?.toString() ?: "", onChange, label = f.label,
            placeholder = f.placeholder.ifEmpty { null }, help = f.help.ifEmpty { null }, minLines = 3)
        "string" -> TesseraTextField(value?.toString() ?: "", onChange, label = f.label,
            placeholder = f.placeholder.ifEmpty { null }, help = f.help.ifEmpty { null })
        "number" -> TesseraNumberInput((value?.toString()?.toDoubleOrNull()) ?: 0.0,
            { onChange(it.toInt()) }, label = f.label,
            min = (f.min ?: Int.MIN_VALUE).toDouble(), max = (f.max ?: Int.MAX_VALUE).toDouble())
        "select" -> TesseraSelect(f.choices, f.choices.indexOf(value?.toString()).coerceAtLeast(0),
            { onChange(f.choices[it]) }, label = f.label)
        "segmented" -> Column(verticalArrangement = Arrangement.spacedBy(6.dp)) {
            if (f.label.isNotEmpty()) TesseraText(f.label, style = Tessera.type.label)
            TesseraSegmentedControl(f.choices, f.choices.indexOf(value?.toString()).coerceAtLeast(0),
                { onChange(f.choices[it]) })
            if (f.help.isNotEmpty()) TesseraText(f.help, style = Tessera.type.caption, color = Tessera.colors.textTertiary)
        }
        "switch" -> TesseraSwitch(value == true || value == "true", { onChange(it) }, label = f.label)
        "file" -> FileField(f.label, value, onChange)
    }
}

@Composable
private fun OutputView(output: JSONObject?, running: Boolean) {
    if (running && output == null) {
        TesseraProgress(value = null, modifier = Modifier.fillMaxWidth())
        return
    }
    if (output == null) {
        TesseraText("填好参数后运行", style = Tessera.type.bodySm, color = Tessera.colors.textTertiary)
        return
    }
    if (!output.optBoolean("ok")) {
        TesseraBanner(text = output.optString("error", "出错了"), tone = TesseraTone.Danger)
        return
    }
    RenderOutput(output.getJSONObject("output"))
}

@Composable
internal fun RenderOutput(o: JSONObject) {
    when (o.getString("type")) {
        "text" -> CodeBlock(o.getString("value"))
        "code" -> CodeBlock(o.getString("value"))
        "fields" -> {
            val items = o.getJSONArray("items")
            Column(verticalArrangement = Arrangement.spacedBy(8.dp)) {
                for (i in 0 until items.length()) {
                    val pair = items.getJSONArray(i)
                    Column {
                        TesseraText(pair.get(0).toString(), style = Tessera.type.caption, color = Tessera.colors.textSecondary)
                        TesseraText(pair.get(1).toString(), style = Tessera.type.bodySm)
                    }
                }
            }
        }
        "table" -> {
            val cols = o.getJSONArray("columns")
            val rows = o.getJSONArray("rows")
            Column(Modifier.horizontalScroll(rememberScrollState()), verticalArrangement = Arrangement.spacedBy(4.dp)) {
                Row(horizontalArrangement = Arrangement.spacedBy(12.dp)) {
                    for (i in 0 until cols.length())
                        TesseraText(cols.getString(i), style = Tessera.type.caption, color = Tessera.colors.textSecondary,
                            modifier = Modifier.widthIn(min = 60.dp))
                }
                for (r in 0 until minOf(rows.length(), 200)) {
                    val row = rows.getJSONArray(r)
                    Row(horizontalArrangement = Arrangement.spacedBy(12.dp)) {
                        for (i in 0 until row.length())
                            TesseraText(row.get(i).toString(), style = Tessera.type.bodySm, modifier = Modifier.widthIn(min = 60.dp))
                    }
                }
            }
            TesseraText("共 ${rows.length()} 行", style = Tessera.type.caption, color = Tessera.colors.textTertiary)
        }
        "group" -> {
            val items = o.getJSONArray("items")
            Column(verticalArrangement = Arrangement.spacedBy(12.dp)) {
                for (i in 0 until items.length()) RenderOutput(items.getJSONObject(i))
            }
        }
        "image", "file" -> BinaryOutput(o)
    }
}

@Composable
internal fun CodeBlock(text: String) {
    Column(
        Modifier.fillMaxWidth().clip(RoundedCornerShape(10.dp))
            .background(Tessera.colors.fillDefault)
            .padding(12.dp).horizontalScroll(rememberScrollState())
    ) {
        TesseraText(text, style = Tessera.type.bodySm.copy(fontFamily = androidx.compose.ui.text.font.FontFamily.Monospace))
    }
}

@Composable
internal fun Flowchart(steps: List<String>) {
    Column(
        horizontalAlignment = Alignment.CenterHorizontally,
        verticalArrangement = Arrangement.spacedBy(TesseraSpace.s1),
    ) {
        TesseraText("流程图", modifier = Modifier.align(Alignment.Start).semantics { heading() },
            style = Tessera.type.title3)
        for ((index, step) in steps.withIndex()) {
            if (index > 0) {
                TesseraIcon(TesseraIcons.ArrowDown, contentDescription = null, tint = Tessera.colors.accentText)
            }
            TesseraText(step, modifier = Modifier.fillMaxWidth().clip(RoundedCornerShape(TesseraRadius.md))
                .background(Tessera.colors.fillDefault).padding(TesseraSpace.s3),
                style = Tessera.type.label, textAlign = TextAlign.Center)
        }
    }
}

@Composable
private fun MarkdownText(md: String) {
    // 极简渲染：去掉表格竖线，保留段落；手机上原理文字以纯文本显示即可
    val clean = md.replace(Regex("\\*\\*([^*]+)\\*\\*"), "$1").replace("`", "")
    Column(verticalArrangement = Arrangement.spacedBy(8.dp)) {
        for (para in clean.split("\n\n")) {
            if (para.isBlank()) continue
            TesseraText(para.trim().replace("\n", " "), style = Tessera.type.bodySm)
        }
    }
}

private fun outputToText(o: JSONObject): String = when (o.getString("type")) {
    "text", "code" -> o.getString("value")
    "fields" -> {
        val items = o.getJSONArray("items")
        (0 until items.length()).joinToString("\n") {
            val p = items.getJSONArray(it); "${p.get(0)}: ${p.get(1)}"
        }
    }
    "table" -> {
        val cols = o.getJSONArray("columns"); val rows = o.getJSONArray("rows")
        val header = (0 until cols.length()).joinToString("\t") { cols.getString(it) }
        val body = (0 until rows.length()).joinToString("\n") { r ->
            val row = rows.getJSONArray(r); (0 until row.length()).joinToString("\t") { row.get(it).toString() }
        }
        "$header\n$body"
    }
    "group" -> {
        val items = o.getJSONArray("items")
        (0 until items.length()).joinToString("\n\n") { outputToText(items.getJSONObject(it)) }
    }
    else -> ""
}
