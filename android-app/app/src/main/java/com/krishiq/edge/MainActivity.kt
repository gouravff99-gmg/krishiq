package com.krishiq.edge

import android.os.Bundle
import androidx.activity.ComponentActivity
import androidx.activity.compose.BackHandler
import androidx.activity.compose.setContent
import androidx.activity.enableEdgeToEdge
import androidx.activity.viewModels
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.saveable.rememberSaveable
import androidx.compose.runtime.setValue
import androidx.core.splashscreen.SplashScreen.Companion.installSplashScreen
import com.krishiq.edge.ui.CameraScreen
import com.krishiq.edge.ui.DiseaseScreen
import com.krishiq.edge.ui.DiseasesScreen
import com.krishiq.edge.ui.HistoryScreen
import com.krishiq.edge.ui.HomeScreen
import com.krishiq.edge.ui.KrishiqTheme
import com.krishiq.edge.ui.ModelScreen
import com.krishiq.edge.ui.PerformanceScreen
import com.krishiq.edge.ui.PreviewScreen
import com.krishiq.edge.ui.ResultScreen
import com.krishiq.edge.ui.SettingsScreen

class MainActivity : ComponentActivity() {
    private val vm: AppViewModel by viewModels()

    override fun onCreate(savedInstanceState: Bundle?) {
        installSplashScreen()
        super.onCreate(savedInstanceState)
        enableEdgeToEdge()
        setContent { KrishiqTheme { App(vm) } }
    }
}

/** Screens as a "/"-separated back stack, so it survives rotation and process death without a navigation library. */
@Composable
private fun App(vm: AppViewModel) {
    var stack by rememberSaveable { mutableStateOf("home") }
    val current = stack.substringAfterLast('/')
    val go = { route: String -> stack = "$stack/$route" }
    val back = { stack = stack.substringBeforeLast('/') }
    BackHandler(enabled = stack != "home") { back() }

    // photos live in memory only: if Android killed the app meanwhile, start again from home
    val lost = (current == "preview" && vm.photo is PhotoState.None) || (current == "result" && vm.shown == null)
    LaunchedEffect(lost) { if (lost) stack = "home" }
    if (lost) return

    when {
        current == "home" -> HomeScreen(vm, go)
        current == "camera" -> CameraScreen(back) { uri, file -> vm.open(uri, file); stack = "home/preview" }
        current == "preview" -> PreviewScreen(vm, back) { stack = "home/result" }
        current == "result" -> ResultScreen(vm, back, go)
        current == "history" -> HistoryScreen(vm, back, go)
        current == "diseases" -> DiseasesScreen(vm, back, go)
        current.startsWith("disease:") -> DiseaseScreen(vm.diseases.getValue(current.substringAfter(':')), back)
        current == "model" -> ModelScreen(vm, back, go)
        current == "performance" -> PerformanceScreen(vm, back)
        current == "settings" -> SettingsScreen(vm, back)
    }
}
