package com.ctfkit.app.ui

import android.content.Context
import android.content.Intent
import android.graphics.BitmapFactory
import android.util.Base64
import androidx.activity.compose.rememberLauncherForActivityResult
import androidx.activity.result.contract.ActivityResultContracts
import androidx.compose.foundation.Image
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.heightIn
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.produceState
import androidx.compose.runtime.remember
import androidx.compose.runtime.rememberCoroutineScope
import androidx.compose.runtime.setValue
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.ImageBitmap
import androidx.compose.ui.graphics.asImageBitmap
import androidx.compose.ui.layout.ContentScale
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.unit.dp
import androidx.core.content.FileProvider
import com.tesseraui.Tessera
import com.tesseraui.TesseraSpace
import com.tesseraui.TesseraText
import com.tesseraui.components.TesseraButton
import com.tesseraui.components.TesseraButtonSize
import com.tesseraui.components.TesseraButtonVariant
import java.io.ByteArrayOutputStream
import java.io.File
import kotlinx.coroutines.CancellationException
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.launch
import kotlinx.coroutines.withContext
import org.json.JSONObject

private const val MAX_INPUT = 50 * 1024 * 1024

@Composable
internal fun FileField(label: String, value: Any?, onChange: (JSONObject) -> Unit) {
    val context = LocalContext.current
    val scope = rememberCoroutineScope()
    var reading by remember { mutableStateOf(false) }
    var error by remember { mutableStateOf("") }
    val picker = rememberLauncherForActivityResult(ActivityResultContracts.OpenDocument()) { uri ->
        if (uri == null) return@rememberLauncherForActivityResult
        reading = true
        error = ""
        scope.launch {
            try {
                val result = withContext(Dispatchers.IO) {
                    val data = context.contentResolver.openInputStream(uri)?.use { stream ->
                        val output = ByteArrayOutputStream()
                        val chunk = ByteArray(8192)
                        while (true) {
                            val count = stream.read(chunk)
                            if (count < 0) break
                            if (output.size() + count > MAX_INPUT) error("手机端可读取不超过 50 MB 的文件")
                            output.write(chunk, 0, count)
                        }
                        output.toByteArray()
                    } ?: error("无法读取所选文件")
                    val name = context.contentResolver.query(uri, arrayOf("_display_name"), null, null, null)?.use { cursor ->
                        if (cursor.moveToFirst()) cursor.getString(0) else null
                    } ?: "所选文件"
                    JSONObject().put("\$b64", Base64.encodeToString(data, Base64.NO_WRAP)).put("name", name)
                }
                onChange(result)
            } catch (e: CancellationException) {
                throw e
            } catch (e: Exception) {
                error = e.message ?: "文件读取失败"
            } finally {
                reading = false
            }
        }
    }
    Column(verticalArrangement = Arrangement.spacedBy(TesseraSpace.s1)) {
        TesseraText(label, style = Tessera.type.label)
        TesseraText((value as? JSONObject)?.optString("name") ?: "尚未选择文件",
            style = Tessera.type.caption, color = Tessera.colors.textSecondary)
        TesseraButton("选择文件", onClick = { picker.launch(arrayOf("*/*")) },
            enabled = !reading, loading = reading, variant = TesseraButtonVariant.Secondary)
        if (error.isNotEmpty()) TesseraText(error, style = Tessera.type.caption, color = Tessera.colors.dangerText)
    }
}

private fun bytes(output: JSONObject): ByteArray = Base64.decode(output.getString("data"), Base64.DEFAULT)

@Composable
internal fun BinaryOutput(output: JSONObject) {
    val context = LocalContext.current
    val scope = rememberCoroutineScope()
    val image = output.optString("type") == "image"
    val mime = output.optString("mime", "application/octet-stream")
    val filename = output.optString("name", if (image) "ctfkit.png" else "ctfkit.bin").substringAfterLast('/')
    var status by remember(output) { mutableStateOf("") }
    val saver = rememberLauncherForActivityResult(ActivityResultContracts.CreateDocument(mime)) { uri ->
        if (uri == null) return@rememberLauncherForActivityResult
        scope.launch {
            try {
                withContext(Dispatchers.IO) {
                    context.contentResolver.openOutputStream(uri)?.use { it.write(bytes(output)) } ?: error("保存文件失败")
                }
                status = "已保存"
            } catch (e: CancellationException) {
                throw e
            } catch (e: Exception) {
                status = e.message ?: "保存文件失败"
            }
        }
    }
    Column(verticalArrangement = Arrangement.spacedBy(TesseraSpace.s2)) {
        if (image) {
            val bitmap by produceState<ImageBitmap?>(null, output) {
                value = withContext(Dispatchers.Default) {
                    val data = bytes(output)
                    BitmapFactory.decodeByteArray(data, 0, data.size)?.asImageBitmap()
                }
            }
            bitmap?.let {
                Image(it, output.optString("caption", "结果图片"),
                    Modifier.fillMaxWidth().heightIn(max = 360.dp), contentScale = ContentScale.Fit)
            }
        }
        TesseraText(output.optString("caption").ifEmpty { filename }, style = Tessera.type.bodySm)
        Row(horizontalArrangement = Arrangement.spacedBy(TesseraSpace.s2)) {
            TesseraButton("保存文件", onClick = { saver.launch(filename) }, size = TesseraButtonSize.Sm)
            TesseraButton("分享", onClick = {
                scope.launch {
                    try {
                        val uri = withContext(Dispatchers.IO) {
                            val parent = File(context.cacheDir, "ctfkit-exports").apply { mkdirs() }
                            val folder = File(parent, java.util.UUID.randomUUID().toString()).apply { mkdirs() }
                            val target = File(folder, filename).apply { writeBytes(bytes(output)) }
                            FileProvider.getUriForFile(context, context.packageName + ".exports", target)
                        }
                        context.startActivity(Intent.createChooser(Intent(Intent.ACTION_SEND).apply {
                            type = mime
                            putExtra(Intent.EXTRA_STREAM, uri)
                            addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION)
                        }, "分享结果"))
                    } catch (e: CancellationException) {
                        throw e
                    } catch (e: Exception) {
                        status = e.message ?: "不能分享此文件"
                    }
                }
            }, variant = TesseraButtonVariant.Secondary, size = TesseraButtonSize.Sm)
        }
        if (status.isNotEmpty()) TesseraText(status, style = Tessera.type.caption)
    }
}

internal fun shareText(context: Context, text: String) {
    context.startActivity(Intent.createChooser(Intent(Intent.ACTION_SEND).apply {
        type = "text/plain"
        putExtra(Intent.EXTRA_TEXT, text)
    }, "分享结果"))
}
