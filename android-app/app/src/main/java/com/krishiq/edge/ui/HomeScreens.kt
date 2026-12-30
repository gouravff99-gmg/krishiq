package com.krishiq.edge.ui

import androidx.activity.compose.rememberLauncherForActivityResult
import androidx.activity.result.PickVisualMediaRequest
import androidx.activity.result.contract.ActivityResultContracts
import androidx.compose.animation.animateColorAsState
import androidx.compose.animation.core.animateDpAsState
import androidx.compose.foundation.background
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.safeDrawingPadding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.widthIn
import androidx.compose.foundation.pager.HorizontalPager
import androidx.compose.foundation.pager.rememberPagerState
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.ButtonDefaults
import androidx.compose.material3.Card
import androidx.compose.material3.CardDefaults
import androidx.compose.material3.CircularProgressIndicator
import androidx.compose.material3.Icon
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.rememberCoroutineScope
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.res.painterResource
import androidx.compose.ui.res.stringResource
import androidx.compose.ui.semantics.heading
import androidx.compose.ui.semantics.semantics
import androidx.compose.ui.unit.dp
import androidx.lifecycle.compose.collectAsStateWithLifecycle
import com.krishiq.edge.AppViewModel
import com.krishiq.edge.ModelState
import com.krishiq.edge.R
import kotlinx.coroutines.launch

// The brand panel keeps these colours in both themes.
private val Field = Color(0xFF1D4528)
private val OnField = Color(0xFFEDF5EB)
private val OnFieldSoft = Color(0xFFC4DBBF)

@Composable
fun WelcomeScreen(onDone: () -> Unit) {
    val pages = listOf(
        Triple(R.drawable.ic_mark, R.string.welcome_1, R.string.welcome_1_body),
        Triple(R.drawable.ic_camera, R.string.welcome_2, R.string.welcome_2_body),
        Triple(R.drawable.ic_question, R.string.welcome_3, R.string.welcome_3_body),
    )
    val pager = rememberPagerState { pages.size }
    val scope = rememberCoroutineScope()
    val calm = LocalCalm.current
    val haptics = LocalHaptics.current
    val last = pager.currentPage == pages.lastIndex
    Box(Modifier.fillMaxSize().background(Field).safeDrawingPadding(), Alignment.TopCenter) {
        Column(Modifier.widthIn(max = 560.dp).fillMaxSize()) {
            TextButton({ haptics.tap(); onDone() }, Modifier.align(Alignment.End).padding(8.dp)) { Text(stringResource(R.string.welcome_skip), color = OnFieldSoft) }
            HorizontalPager(pager, Modifier.weight(1f)) { i ->
                val (icon, title, body) = pages[i]
                Column(Modifier.fillMaxSize().verticalScroll(rememberScrollState()).padding(horizontal = 28.dp), Arrangement.spacedBy(16.dp, Alignment.CenterVertically)) {
                    Icon(painterResource(icon), null, Modifier.size(88.dp), tint = if (icon == R.drawable.ic_mark) Color.Unspecified else OnFieldSoft)
                    Text(stringResource(title), Modifier.semantics { heading() }, OnField, style = MaterialTheme.typography.headlineMedium)
                    Text(stringResource(body), color = OnField, style = MaterialTheme.typography.bodyLarge)
                }
            }
            Row(Modifier.align(Alignment.CenterHorizontally).padding(20.dp), Arrangement.spacedBy(8.dp)) {
                pages.indices.forEach { i ->
                    val width by animateDpAsState(if (i == pager.currentPage) 24.dp else 8.dp, motion(200), label = "dot")
                    val color by animateColorAsState(if (i == pager.currentPage) OnField else OnField.copy(alpha = .35f), motion(200), label = "dot colour")
                    Box(Modifier.size(width, 8.dp).background(color, CircleShape))
                }
            }
            ActionButton(
                stringResource(if (last) R.string.welcome_start else R.string.welcome_next),
                {
                    if (last) onDone()
                    else scope.launch { if (calm) pager.scrollToPage(pager.currentPage + 1) else pager.animateScrollToPage(pager.currentPage + 1) }
                },
                Modifier.padding(start = 28.dp, end = 28.dp, bottom = 24.dp),
                colors = ButtonDefaults.buttonColors(containerColor = OnField, contentColor = Field),
            )
        }
    }
}

@Composable
fun HomeScreen(vm: AppViewModel, go: (String) -> Unit, pickTab: (String) -> Unit) {
    val haptics = LocalHaptics.current
    val picker = rememberLauncherForActivityResult(ActivityResultContracts.PickVisualMedia()) { uri ->
        if (uri != null) { haptics.select(); vm.open(uri); go("preview") }
    }
    val rows by vm.rows.collectAsStateWithLifecycle()
    val ready = vm.model is ModelState.Ready
    Page(stringResource(R.string.app_name), onBack = null) {
        Card(colors = CardDefaults.cardColors(containerColor = Field, contentColor = OnField), shape = MaterialTheme.shapes.large) {
            Column(Modifier.padding(20.dp), Arrangement.spacedBy(12.dp)) {
                Row(verticalAlignment = Alignment.CenterVertically) {
                    Text(stringResource(R.string.home_title), Modifier.weight(1f).semantics { heading() }, style = MaterialTheme.typography.headlineMedium)
                    Icon(painterResource(R.drawable.ic_mark), null, Modifier.size(64.dp), tint = Color.Unspecified)
                }
                Text(stringResource(R.string.home_body), color = OnFieldSoft)
                Spacer(Modifier.height(4.dp))
                ActionButton(stringResource(R.string.scan_leaf), { go("camera") }, icon = R.drawable.ic_camera, enabled = ready,
                    colors = ButtonDefaults.buttonColors(OnField, Field, OnField.copy(alpha = .3f), OnField.copy(alpha = .7f)))
                OutlinedAction(stringResource(R.string.upload_image), ready) {
                    picker.launch(PickVisualMediaRequest(ActivityResultContracts.PickVisualMedia.ImageOnly))
                }
            }
        }
        ModelStatus(vm)
        if (rows.isNotEmpty()) Section(stringResource(R.string.recent)) {
            rows.take(3).forEach { row -> ResultRow(vm, row) { vm.showSaved(row) { go("result") } } }
            if (rows.size > 3) TextButton({ pickTab("history") }) { Text(stringResource(R.string.see_all)) }
        }
        Section(stringResource(R.string.tips_title)) {
            listOf(R.string.tip_frame, R.string.tip_light, R.string.tip_plant).forEach { tip ->
                Row(horizontalArrangement = Arrangement.spacedBy(12.dp)) {
                    Icon(painterResource(R.drawable.ic_check), null, tint = MaterialTheme.colorScheme.primary)
                    Text(stringResource(tip), Modifier.weight(1f))
                }
            }
        }
    }
}

@Composable
private fun OutlinedAction(text: String, enabled: Boolean, onClick: () -> Unit) = ActionButton(
    text, onClick, icon = R.drawable.ic_photo, filled = false, enabled = enabled,
    colors = ButtonDefaults.outlinedButtonColors(contentColor = OnField, disabledContentColor = OnField.copy(alpha = .6f)),
)

/** Whether the model on this phone can be used right now. */
@Composable
private fun ModelStatus(vm: AppViewModel) = when (val m = vm.model) {
    ModelState.Loading -> StatusLine(stringResource(R.string.model_loading), stringResource(R.string.offline_ready)) { CircularProgressIndicator(Modifier.size(22.dp), strokeWidth = 2.5.dp) }
    is ModelState.Ready -> StatusLine(stringResource(R.string.model_ready), stringResource(R.string.offline_ready)) {
        Icon(painterResource(R.drawable.ic_phone), null, tint = MaterialTheme.colorScheme.primary)
    }
    is ModelState.Failed -> Section(stringResource(R.string.model_failed), container = MaterialTheme.colorScheme.errorContainer, icon = R.drawable.ic_alert) {
        Text(stringResource(m.problem.text()))
        ActionButton(stringResource(R.string.retry), vm::loadModel)
    }
}

@Composable
private fun StatusLine(title: String, note: String, icon: @Composable () -> Unit) =
    Row(Modifier.fillMaxWidth().padding(horizontal = 4.dp), Arrangement.spacedBy(12.dp), Alignment.CenterVertically) {
        icon()
        Column {
            Text(title, style = MaterialTheme.typography.titleSmall)
            Note(note)
        }
    }
