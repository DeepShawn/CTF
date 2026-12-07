package com.ctfkit.app.ui

import android.graphics.Bitmap
import androidx.activity.compose.rememberLauncherForActivityResult
import androidx.activity.result.contract.ActivityResultContracts
import androidx.compose.foundation.background
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.lazy.LazyRow
import androidx.compose.foundation.lazy.rememberLazyListState
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableIntStateOf
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.rememberCoroutineScope
import androidx.compose.runtime.setValue
import androidx.compose.runtime.withFrameNanos
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.drawWithContent
import androidx.compose.ui.graphics.asAndroidBitmap
import androidx.compose.ui.graphics.layer.drawLayer
import androidx.compose.ui.graphics.rememberGraphicsLayer
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.text.font.FontFamily
import com.ctfkit.app.Ctfkit
import com.ctfkit.app.Tool
import com.tesseraui.Tessera
import com.tesseraui.TesseraRadius
import com.tesseraui.TesseraSpace
import com.tesseraui.TesseraText
import com.tesseraui.components.TesseraBanner
import com.tesseraui.components.TesseraButton
import com.tesseraui.components.TesseraButtonSize
import com.tesseraui.components.TesseraButtonVariant
import com.tesseraui.components.TesseraTone
import kotlinx.coroutines.CancellationException
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.launch
import kotlinx.coroutines.withContext
import org.json.JSONObject

internal class TracePlayback {
    var response by mutableStateOf<JSONObject?>(null)
    var index by mutableIntStateOf(0)
}

private data class ExecutionStep(val title: String, val algorithm: String, val variables: List<Pair<String, String>>)

private fun stepsFrom(response: JSONObject?): List<ExecutionStep> {
    val steps = response?.optJSONArray("steps") ?: return emptyList()
    return List(steps.length()) { index ->
        val step = steps.getJSONObject(index)
        val variables = step.getJSONArray("variables")
        ExecutionStep(step.getString("title"), step.getString("algorithm"), List(variables.length()) { i ->
            val pair = variables.getJSONArray(i)
            pair.getString(0) to pair.getString(1)
        })
    }
}

@Composable
internal fun TracePanel(tool: Tool, playback: TracePlayback, readParams: () -> JSONObject) {
    val scope = rememberCoroutineScope()
    val context = LocalContext.current
    val layer = rememberGraphicsLayer()
    var busy by remember { mutableStateOf(false) }
    var saving by remember { mutableStateOf(false) }
    var image by remember { mutableStateOf<Bitmap?>(null) }
    var message by remember { mutableStateOf("") }
    var showOutput by remember { mutableStateOf(false) }
    val response = playback.response
    val steps = remember(response) { stepsFrom(response) }
    val rail = rememberLazyListState()
    val demo = remember(tool) {
        val defaults = (tool.inputs + tool.options).associate { it.id to it.default }
        tool.examples.firstOrNull { example ->
            tool.traceWhen.orEmpty().all { (key, choices) -> (example[key] ?: defaults[key])?.toString() in choices }
        }
    }

    val chooseFile = rememberLauncherForActivityResult(ActivityResultContracts.CreateDocument("image/png")) { uri ->
        val bitmap = image
        image = null
        if (uri == null || bitmap == null) {
            saving = false
            return@rememberLauncherForActivityResult
        }
        scope.launch {
            try {
                val saved = withContext(Dispatchers.IO) {
                    context.contentResolver.openOutputStream(uri)?.use { bitmap.compress(Bitmap.CompressFormat.PNG, 100, it) } == true
                }
                message = if (saved) "步骤截图已保存" else "保存步骤截图失败"
            } catch (e: CancellationException) {
                throw e
            } catch (e: Exception) {
                message = "保存步骤截图失败"
            } finally {
                saving = false
            }
        }
    }

    fun start(params: JSONObject) {
        busy = true
        message = ""
        playback.response = null
        showOutput = false
        scope.launch {
            try {
                val result = withContext(Dispatchers.IO) { Ctfkit.trace(tool.id, params) }
                playback.index = 0
                playback.response = result
            } catch (e: CancellationException) {
                throw e
            } catch (e: Exception) {
                message = e.message ?: "步骤加载失败"
            } finally {
                busy = false
            }
        }
    }

    Column(verticalArrangement = Arrangement.spacedBy(TesseraSpace.s3)) {
        Row(horizontalArrangement = Arrangement.spacedBy(TesseraSpace.s2)) {
            TesseraButton("运行当前输入", onClick = { start(readParams()) }, enabled = !busy && !saving, size = TesseraButtonSize.Sm)
            if (demo != null) {
                TesseraButton("演示示例", onClick = { start(JSONObject(demo)) }, enabled = !busy && !saving,
                    variant = TesseraButtonVariant.Secondary, size = TesseraButtonSize.Sm)
            }
        }
        TesseraText("字节以十六进制显示。长输入会省略部分重复步骤，最后一步可查看完整结果。",
            style = Tessera.type.caption, color = Tessera.colors.textSecondary)
        if (busy) TesseraText("正在生成步骤", style = Tessera.type.bodySm)
        if (response != null && !response.optBoolean("ok")) {
            TesseraBanner(text = response.optString("error", "步骤加载失败"), tone = TesseraTone.Danger)
        }
        if (message.isNotEmpty()) TesseraText(message, style = Tessera.type.bodySm)

        val index = playback.index
        val current = steps.getOrNull(index)
        if (current != null) {
            LaunchedEffect(steps, index) {
                if (rail.layoutInfo.visibleItemsInfo.none { it.index == index }) rail.scrollToItem(index)
            }
            LazyRow(state = rail, horizontalArrangement = Arrangement.spacedBy(TesseraSpace.s2)) {
                items(steps.size) { i ->
                    TesseraButton(steps[i].title, onClick = { playback.index = i }, enabled = !saving,
                        variant = if (i == index) TesseraButtonVariant.Primary else TesseraButtonVariant.Secondary,
                        size = TesseraButtonSize.Sm)
                }
            }
            Row(verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(TesseraSpace.s2)) {
                TesseraButton("上一步", onClick = { playback.index-- }, enabled = index > 0 && !saving,
                    variant = TesseraButtonVariant.Secondary, size = TesseraButtonSize.Sm)
                TesseraButton("下一步", onClick = { playback.index++ }, enabled = index < steps.lastIndex && !saving,
                    variant = TesseraButtonVariant.Secondary, size = TesseraButtonSize.Sm)
            }

            val previous = steps.getOrNull(index - 1)?.variables.orEmpty().toMap()
            val position = "第 ${index + 1} / ${steps.size} 步"
            val mono = Tessera.type.bodySm.copy(fontFamily = FontFamily.Monospace)
            Column(
                Modifier.fillMaxWidth().drawWithContent {
                    layer.record { this@drawWithContent.drawContent() }
                    drawLayer(layer)
                }.background(Tessera.colors.bgSurface).padding(TesseraSpace.s3),
                verticalArrangement = Arrangement.spacedBy(TesseraSpace.s2),
            ) {
                TesseraText("${tool.title} · $position", style = Tessera.type.caption, color = Tessera.colors.textSecondary)
                TesseraText(current.title, style = Tessera.type.title3)
                Column(Modifier.fillMaxWidth().background(Tessera.colors.fillDefault, RoundedCornerShape(TesseraRadius.sm))
                    .padding(TesseraSpace.s2)) {
                    TesseraText("算法", style = Tessera.type.caption, color = Tessera.colors.textSecondary)
                    TesseraText(current.algorithm, style = mono)
                }
                current.variables.forEach { (name, value) ->
                    val color = if (name in previous && previous[name] != value) Tessera.colors.accentText else Tessera.colors.textPrimary
                    Column {
                        TesseraText(name, style = Tessera.type.caption, color = Tessera.colors.textSecondary)
                        TesseraText(value, style = mono, color = color)
                    }
                }
            }
            TesseraButton("保存步骤截图", onClick = {
                saving = true
                message = ""
                scope.launch {
                    try {
                        withFrameNanos { }
                        image = layer.toImageBitmap().asAndroidBitmap()
                        chooseFile.launch("ctfkit-${tool.id}-step-${index + 1}.png")
                    } catch (e: CancellationException) {
                        throw e
                    } catch (e: Exception) {
                        image = null
                        saving = false
                        message = "保存步骤截图失败"
                    }
                }
            }, enabled = !saving, variant = TesseraButtonVariant.Text, size = TesseraButtonSize.Sm)

            if (index == steps.lastIndex) {
                TesseraButton(if (showOutput) "收起完整结果" else "查看完整结果", onClick = { showOutput = !showOutput },
                    variant = TesseraButtonVariant.Text, size = TesseraButtonSize.Sm)
                if (showOutput) response?.optJSONObject("output")?.let { RenderOutput(it) }
            }
        }
    }
}
