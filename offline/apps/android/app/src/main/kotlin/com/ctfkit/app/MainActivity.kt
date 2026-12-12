package com.ctfkit.app

import android.content.Context
import android.os.Bundle
import androidx.activity.ComponentActivity
import androidx.activity.compose.BackHandler
import androidx.activity.compose.setContent
import androidx.activity.enableEdgeToEdge
import androidx.compose.foundation.layout.*
import androidx.compose.runtime.*
import androidx.compose.runtime.saveable.rememberSaveableStateHolder
import androidx.compose.runtime.saveable.rememberSaveable
import androidx.compose.ui.Modifier
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.unit.dp
import com.chaquo.python.Python
import com.chaquo.python.android.AndroidPlatform
import com.ctfkit.app.ui.HomeScreen
import com.ctfkit.app.ui.ToolScreen
import com.ctfkit.app.ui.StudyScreen
import com.tesseraui.TesseraTheme
import com.tesseraui.Tessera
import com.tesseraui.foundation.TesseraShape
import com.tesseraui.components.TesseraSpinner
import com.tesseraui.components.TesseraSegmentedControl
import com.tesseraui.TesseraText
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.withContext
import org.json.JSONObject

class MainActivity : ComponentActivity() {
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        if (!Python.isStarted()) Python.start(AndroidPlatform(this))
        enableEdgeToEdge()
        setContent { App() }
    }
}

@Composable
fun App() {
    val context = LocalContext.current
    val prefs = remember(context) { context.getSharedPreferences("ctfkit-study", Context.MODE_PRIVATE) }
    var shape by remember {
        mutableStateOf(TesseraShape.values().firstOrNull { it.name == prefs.getString("shape", "") } ?: TesseraShape.Tile)
    }
    var favorites by remember { mutableStateOf(prefs.getStringSet("favorites", emptySet()).orEmpty().toSet()) }
    var history by remember { mutableStateOf(prefs.getString("history", "").orEmpty().split('|').filter { it.isNotEmpty() }) }
    var current by remember { mutableStateOf<String?>(null) }
    var initial by remember { mutableStateOf<Map<String, Any?>>(emptyMap()) }
    var section by rememberSaveable { mutableIntStateOf(0) }
    val screenState = rememberSaveableStateHolder()
    val pages = listOf("工具", "学习", "代码库", "Kali", "我的")
    var study by remember { mutableStateOf<JSONObject?>(null) }
    BackHandler(current != null || section != 0) {
        if (current != null) current = null else section = 0
    }
    LaunchedEffect(Unit) {
        study = withContext(Dispatchers.IO) {
            Ctfkit.categories
            context.assets.open("study.json").bufferedReader().use { JSONObject(it.readText()) }
        }
    }

    TesseraTheme(shape = shape) {
        val data = study
        if (data == null) {
            Box(Modifier.fillMaxSize(), contentAlignment = androidx.compose.ui.Alignment.Center) {
                Column(horizontalAlignment = androidx.compose.ui.Alignment.CenterHorizontally,
                    verticalArrangement = Arrangement.spacedBy(12.dp)) {
                    TesseraSpinner()
                    TesseraText("正在启动 Python…", style = Tessera.type.bodySm, color = Tessera.colors.textSecondary)
                }
            }
            return@TesseraTheme
        }
        val toolId = current
        if (toolId != null) {
            ToolScreen(toolId, onBack = { current = null }, initialParams = initial, favorite = toolId in favorites,
                onFavorite = {
                    favorites = if (toolId in favorites) favorites - toolId else favorites + toolId
                    prefs.edit().putStringSet("favorites", favorites).apply()
                }, onResult = {
                    history = (listOf(toolId) + history.filter { it != toolId }).take(30)
                    prefs.edit().putString("history", history.joinToString("|")).apply()
                })
            return@TesseraTheme
        }
        Column(Modifier.fillMaxSize().windowInsetsPadding(WindowInsets.safeDrawing)) {
            TesseraSegmentedControl(pages, section, { section = it },
                modifier = Modifier.fillMaxWidth().padding(horizontal = 12.dp, vertical = 8.dp), small = true)
            Box(Modifier.weight(1f)) {
                screenState.SaveableStateProvider(pages[section]) {
                    if (section == 0) HomeScreen(onOpen = { initial = emptyMap(); current = it }, shape = shape,
                        onShape = { shape = it; prefs.edit().putString("shape", it.name).apply() })
                    else StudyScreen(pages[section], data, favorites, history,
                        onOpen = { id, params -> initial = params; current = id })
                }
            }
        }
    }
}
