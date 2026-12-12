package com.ctfkit.app

import android.annotation.SuppressLint
import android.content.Context
import android.content.Intent
import android.graphics.Color
import android.net.Uri
import android.os.Bundle
import android.util.Base64
import android.webkit.*
import android.widget.FrameLayout
import android.widget.Toast
import androidx.activity.ComponentActivity
import androidx.activity.addCallback
import androidx.activity.enableEdgeToEdge
import androidx.activity.result.contract.ActivityResultContracts
import androidx.core.view.ViewCompat
import androidx.core.view.WindowInsetsCompat
import java.io.ByteArrayInputStream
import org.json.JSONObject

/** Only the bundled HTML is served. The app has no INTERNET permission or JS-to-Java interface. */
class WorkspaceActivity : ComponentActivity() {
    private lateinit var view: WebView
    private var input: ValueCallback<Array<Uri>>? = null
    private var output: ByteArray? = null
    private var port: WebMessagePort? = null

    private val choose = registerForActivityResult(ActivityResultContracts.StartActivityForResult()) { result ->
        val uris = WebChromeClient.FileChooserParams.parseResult(result.resultCode, result.data)
        input?.onReceiveValue(uris?.filter { it.scheme == "content" && it.authority != "$packageName.exports" }
            ?.takeIf { it.isNotEmpty() }?.toTypedArray())
        input = null
    }

    private val save = registerForActivityResult(ActivityResultContracts.CreateDocument("application/octet-stream")) { uri ->
        val bytes = output
        output = null
        if (uri != null && bytes != null) Thread {
            val success = runCatching {
                checkNotNull(contentResolver.openOutputStream(uri)).use { it.write(bytes) }
            }.isSuccess
            runOnUiThread { toast(if (success) "文件已保存" else "保存失败，请重新选择位置") }
        }.start()
    }
    private fun toast(msg: String) = Toast.makeText(this, msg, Toast.LENGTH_LONG).show()

    @SuppressLint("SetJavaScriptEnabled")
    override fun onCreate(state: Bundle?) {
        super.onCreate(state)
        enableEdgeToEdge()
        view = WebView(this)
        // WebView ignores view padding on some releases. Inset its parent so
        // the entire document, including fixed navigation, clears system bars.
        val frame = FrameLayout(this)
        val dark = (resources.configuration.uiMode and android.content.res.Configuration.UI_MODE_NIGHT_MASK) ==
            android.content.res.Configuration.UI_MODE_NIGHT_YES
        frame.setBackgroundColor(if (dark) Color.rgb(23, 26, 28) else Color.rgb(242, 237, 228))
        frame.addView(view, FrameLayout.LayoutParams.MATCH_PARENT, FrameLayout.LayoutParams.MATCH_PARENT)
        ViewCompat.setOnApplyWindowInsetsListener(frame) { v, insets ->
            val bars = insets.getInsets(WindowInsetsCompat.Type.systemBars() or
                WindowInsetsCompat.Type.displayCutout() or WindowInsetsCompat.Type.ime())
            v.setPadding(bars.left, bars.top, bars.right, bars.bottom)
            WindowInsetsCompat.CONSUMED
        }
        setContentView(frame)
        view.settings.apply {
            javaScriptEnabled = true
            domStorageEnabled = true
            allowFileAccess = false
            allowContentAccess = false
            blockNetworkLoads = true
            setSupportZoom(true)
            builtInZoomControls = true
            displayZoomControls = false
        }
        view.webViewClient = object : WebViewClient() {
            override fun shouldInterceptRequest(web: WebView, request: WebResourceRequest): WebResourceResponse {
                if (request.url.toString().substringBefore('#') == DOCUMENT && request.method == "GET") {
                    return WebResourceResponse("text/html", "utf-8", 200, "OK",
                        mapOf("Cache-Control" to "no-store"), assets.open("CTFKit.html"))
                }
                return WebResourceResponse("text/plain", "utf-8", 404, "Not Found",
                    emptyMap(), ByteArrayInputStream(byteArrayOf()))
            }
            override fun shouldOverrideUrlLoading(web: WebView, request: WebResourceRequest): Boolean {
                if (request.url.toString().substringBefore('#') == DOCUMENT) return false
                if (request.isForMainFrame && request.hasGesture() && request.url.scheme == "https") {
                    runCatching { startActivity(Intent(Intent.ACTION_VIEW, request.url)) }
                }
                return true
            }
            override fun onPageFinished(web: WebView, url: String) {
                if (url.substringBefore('#') == DOCUMENT && port == null) connectDownloads()
            }
        }
        view.webChromeClient = object : WebChromeClient() {
            override fun onShowFileChooser(web: WebView, callback: ValueCallback<Array<Uri>>, params: FileChooserParams): Boolean {
                input?.onReceiveValue(null)
                input = callback
                val picker = Intent(Intent.ACTION_OPEN_DOCUMENT).addCategory(Intent.CATEGORY_OPENABLE)
                    .setType("*/*").putExtra(Intent.EXTRA_ALLOW_MULTIPLE, params.mode == FileChooserParams.MODE_OPEN_MULTIPLE)
                choose.launch(picker)
                return true
            }
        }
        onBackPressedDispatcher.addCallback(this) {
            if (view.canGoBack()) view.goBack() else finish()
        }
        view.loadUrl(DOCUMENT + "#/" + intent.getStringExtra("page").orEmpty())
    }

    private fun connectDownloads() {
        val ports = view.createWebMessageChannel()
        port = ports[0]
        ports[0].setWebMessageCallback(object : WebMessagePort.WebMessageCallback() {
            override fun onMessage(port: WebMessagePort, message: WebMessage) {
                if (output != null) return
                try {
                    val info = JSONObject(message.data ?: return)
                    val name = info.getString("name").substringAfterLast('/').substringAfterLast('\\').take(120)
                    val data = info.getString("data")
                    require(name.isNotBlank() && data.length <= 24 * 1024 * 1024)
                    output = Base64.decode(data, Base64.DEFAULT)
                    save.launch(name)
                } catch (_: Exception) {
                    output = null
                    toast("无法导出，请将文件控制在 16 MB 以内。")
                }
            }
        })
        val script = assets.open("save-file.js").bufferedReader().use { it.readText() }
        view.evaluateJavascript(script) {
            view.postWebMessage(WebMessage("files", arrayOf(ports[1])), Uri.parse(ORIGIN))
        }
    }

    override fun onDestroy() {
        input?.onReceiveValue(null)
        port?.close()
        view.destroy()
        super.onDestroy()
    }

    companion object {
        private const val ORIGIN = "https://appassets.androidplatform.net"
        private const val DOCUMENT = "$ORIGIN/CTFKit.html"
        fun open(context: Context, page: String) {
            context.startActivity(Intent(context, WorkspaceActivity::class.java).putExtra("page", page))
        }
    }
}
