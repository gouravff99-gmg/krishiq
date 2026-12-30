package com.krishiq.edge

import android.graphics.Color
import android.os.Bundle
import androidx.activity.ComponentActivity
import androidx.activity.SystemBarStyle
import androidx.activity.compose.BackHandler
import androidx.activity.compose.setContent
import androidx.activity.enableEdgeToEdge
import androidx.activity.viewModels
import androidx.compose.animation.AnimatedContent
import androidx.compose.animation.AnimatedVisibility
import androidx.compose.animation.EnterTransition
import androidx.compose.animation.ExitTransition
import androidx.compose.animation.core.tween
import androidx.compose.animation.expandVertically
import androidx.compose.animation.fadeIn
import androidx.compose.animation.fadeOut
import androidx.compose.animation.shrinkVertically
import androidx.compose.animation.slideInHorizontally
import androidx.compose.animation.togetherWith
import androidx.compose.foundation.background
import androidx.compose.foundation.isSystemInDarkTheme
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.consumeWindowInsets
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.material3.Icon
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.NavigationBar
import androidx.compose.material3.NavigationBarDefaults
import androidx.compose.material3.NavigationBarItem
import androidx.compose.material3.NavigationRail
import androidx.compose.material3.NavigationRailItem
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.saveable.rememberSaveable
import androidx.compose.runtime.saveable.rememberSaveableStateHolder
import androidx.compose.runtime.setValue
import androidx.compose.ui.Modifier
import androidx.compose.ui.platform.LocalConfiguration
import androidx.compose.ui.res.painterResource
import androidx.compose.ui.res.stringResource
import androidx.core.splashscreen.SplashScreen.Companion.installSplashScreen
import androidx.lifecycle.compose.collectAsStateWithLifecycle
import com.krishiq.edge.ui.AboutScreen
import com.krishiq.edge.ui.CameraScreen
import com.krishiq.edge.ui.ChatScreen
import com.krishiq.edge.ui.DiseaseScreen
import com.krishiq.edge.ui.DiseasesScreen
import com.krishiq.edge.ui.EaseOut
import com.krishiq.edge.ui.HistoryScreen
import com.krishiq.edge.ui.HomeScreen
import com.krishiq.edge.ui.KrishiqTheme
import com.krishiq.edge.ui.LocalCalm
import com.krishiq.edge.ui.LocalHaptics
import com.krishiq.edge.ui.ModelScreen
import com.krishiq.edge.ui.PerformanceScreen
import com.krishiq.edge.ui.PreviewScreen
import com.krishiq.edge.ui.ResultScreen
import com.krishiq.edge.ui.SettingsScreen
import com.krishiq.edge.ui.ViewerScreen
import com.krishiq.edge.ui.WelcomeScreen

class MainActivity : ComponentActivity() {
    private val vm: AppViewModel by viewModels()

    override fun onCreate(savedInstanceState: Bundle?) {
        installSplashScreen().setKeepOnScreenCondition { vm.settings.value == null }
        super.onCreate(savedInstanceState)
        enableEdgeToEdge()
        setContent {
            val settings by vm.settings.collectAsStateWithLifecycle()
            settings?.let { s ->
                val dark = when (s.theme) {
                    Theme.SYSTEM -> isSystemInDarkTheme()
                    Theme.LIGHT -> false
                    Theme.DARK -> true
                }
                KrishiqTheme(dark, s.haptics, s.reducedMotion) {
                    if (s.welcomed) App(vm, dark, ::barIcons) else {
                        LaunchedEffect(Unit) { barIcons(light = true) }
                        WelcomeScreen { vm.set(WELCOMED, true) }
                    }
                }
            }
        }
    }

    /** Status and navigation bar icons follow the app's own theme, which can differ from the phone's. */
    private fun barIcons(light: Boolean) {
        val style = SystemBarStyle.auto(Color.TRANSPARENT, Color.TRANSPARENT) { light }
        enableEdgeToEdge(style, style)
    }
}

private class Tab(val route: String, val label: Int, val icon: Int)

private val TABS = listOf(
    Tab("home", R.string.home, R.drawable.ic_home),
    Tab("chat", R.string.chat, R.drawable.ic_chat),
    Tab("history", R.string.history, R.drawable.ic_history),
    Tab("diseases", R.string.diseases, R.drawable.ic_guide),
    Tab("settings", R.string.settings, R.drawable.ic_settings),
)

private fun String.screen() = substringAfterLast('/')
private fun String.isTab() = TABS.any { it.route == screen() }

/** Screens as a "/"-separated back stack, so it survives rotation and process death without a navigation library. */
@Composable
private fun App(vm: AppViewModel, dark: Boolean, barIcons: (Boolean) -> Unit) {
    var stack by rememberSaveable { mutableStateOf("home") }
    val current = stack.screen()
    val go = { route: String -> stack = "$stack/$route" }
    val back = {
        if (current == "preview") vm.cancelAnalysis()
        stack = stack.substringBeforeLast('/')
    }
    BackHandler(enabled = stack != "home") { back() }

    // photos live in memory only: if Android killed the app meanwhile, start again from home
    val lost = (current == "preview" && vm.photo is PhotoState.None) || (current in setOf("result", "viewer") && vm.shown == null)
    LaunchedEffect(lost) { if (lost) stack = "home" }
    if (lost) return

    val onBlack = current == "camera" || current == "viewer"
    LaunchedEffect(dark, onBlack) { barIcons(dark || onBlack) }

    val calm = LocalCalm.current
    val haptics = LocalHaptics.current
    val pickTab = { route: String ->
        if (route != current) { haptics.select(); stack = if (route == "home") "home" else "home/$route" }
    }
    val wide = LocalConfiguration.current.screenWidthDp >= 600
    val tabs = stack.isTab()
    val saved = rememberSaveableStateHolder() // keeps each tab's scroll position

    Row(Modifier.fillMaxSize().background(MaterialTheme.colorScheme.background)) {
        if (wide && tabs) NavigationRail(containerColor = MaterialTheme.colorScheme.surfaceContainer) {
            TABS.forEach { t ->
                NavigationRailItem(t.route == current, { pickTab(t.route) }, { Icon(painterResource(t.icon), null) }, label = { Text(stringResource(t.label)) })
            }
        }
        Column(Modifier.weight(1f)) {
            Box(Modifier.weight(1f).then(if (!wide && tabs) Modifier.consumeWindowInsets(NavigationBarDefaults.windowInsets) else Modifier)) {
                AnimatedContent(stack, transitionSpec = {
                    // deeper screens arrive from the right, going back from the left, tabs only fade
                    val from = initialState
                    val to = targetState
                    val side = if (from.isTab() && to.isTab()) 0 else if (to.length > from.length) 1 else -1
                    if (calm) EnterTransition.None togetherWith ExitTransition.None
                    else (fadeIn(tween(180, 40)) + slideInHorizontally(tween(260, easing = EaseOut)) { side * it / 12 }) togetherWith fadeOut(tween(90))
                }, label = "screen") { shown ->
                    val screen = shown.screen()
                    when {
                        shown.isTab() -> saved.SaveableStateProvider(screen) {
                            when (screen) {
                                "home" -> HomeScreen(vm, go, pickTab)
                                "chat" -> ChatScreen(vm)
                                "history" -> HistoryScreen(vm, go)
                                "diseases" -> DiseasesScreen(vm, go)
                                "settings" -> SettingsScreen(vm, go)
                            }
                        }
                        screen == "camera" -> CameraScreen(back) { uri, file -> vm.open(uri, file); go("preview") }
                        screen == "preview" -> PreviewScreen(vm, fromCamera = "/camera/" in shown, back) { stack = "home/result" }
                        screen == "result" -> ResultScreen(vm, back, go)
                        screen == "viewer" -> ViewerScreen(vm, back)
                        screen.startsWith("disease:") -> vm.diseases[screen.substringAfter(':')]?.let { DiseaseScreen(it, back) }
                        screen == "model" -> ModelScreen(vm, back, go)
                        screen == "performance" -> PerformanceScreen(vm, back)
                        screen == "about" -> AboutScreen(back)
                    }
                }
            }
            AnimatedVisibility(!wide && tabs, enter = if (calm) EnterTransition.None else fadeIn() + expandVertically(tween(200, easing = EaseOut)),
                exit = if (calm) ExitTransition.None else fadeOut(tween(90)) + shrinkVertically(tween(150))) {
                NavigationBar(containerColor = MaterialTheme.colorScheme.surfaceContainer) {
                    TABS.forEach { t ->
                        NavigationBarItem(t.route == current, { pickTab(t.route) }, { Icon(painterResource(t.icon), null) }, label = { Text(stringResource(t.label), maxLines = 1) })
                    }
                }
            }
        }
    }
}
