package com.krishiq.edge.ui

import android.Manifest
import android.content.pm.PackageManager
import androidx.activity.compose.rememberLauncherForActivityResult
import androidx.activity.result.contract.ActivityResultContracts
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.FlowRow
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.heightIn
import androidx.compose.foundation.layout.imePadding
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.widthIn
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.foundation.lazy.rememberLazyListState
import androidx.compose.foundation.text.KeyboardActions
import androidx.compose.foundation.text.KeyboardOptions
import androidx.compose.material3.Icon
import androidx.compose.material3.IconButton
import androidx.compose.material3.IconButtonDefaults
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.OutlinedTextField
import androidx.compose.material3.SegmentedButton
import androidx.compose.material3.SegmentedButtonDefaults
import androidx.compose.material3.SingleChoiceSegmentedButtonRow
import androidx.compose.material3.SuggestionChip
import androidx.compose.material3.Surface
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.DisposableEffect
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.rememberUpdatedState
import androidx.compose.runtime.saveable.rememberSaveable
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.platform.testTag
import androidx.compose.ui.res.painterResource
import androidx.compose.ui.res.stringResource
import androidx.compose.ui.semantics.LiveRegionMode
import androidx.compose.ui.semantics.liveRegion
import androidx.compose.ui.semantics.semantics
import androidx.compose.ui.text.input.ImeAction
import androidx.compose.ui.unit.dp
import androidx.core.content.ContextCompat
import androidx.lifecycle.compose.collectAsStateWithLifecycle
import com.krishiq.edge.AppViewModel
import com.krishiq.edge.CHAT_LANG
import com.krishiq.edge.R
import com.krishiq.edge.chat.Lang
import com.krishiq.edge.chat.Speech
import com.krishiq.edge.chat.SpeechProblem

private const val MAX_QUESTION = 300

@Composable
fun ChatScreen(vm: AppViewModel) {
    val settings by vm.settings.collectAsStateWithLifecycle()
    val rows by vm.rows.collectAsStateWithLifecycle()
    val lang = settings?.chatLang ?: return
    val chat = vm.chatEngine
    val haptics = LocalHaptics.current
    val context = LocalContext.current
    val list = rememberLazyListState()
    var text by rememberSaveable { mutableStateOf("") }
    var listening by remember { mutableStateOf(false) }
    var problem by remember { mutableStateOf<String?>(null) }

    val send = { question: String ->
        if (question.isNotBlank()) {
            haptics.tap()
            vm.ask(question.trim().take(MAX_QUESTION), lang, rows.firstOrNull())
            text = ""
            problem = null
        }
    }
    val latest by rememberUpdatedState(lang)
    val speech = remember {
        Speech(context.applicationContext, { heard, done -> text = heard.take(MAX_QUESTION); if (done) haptics.success() }, { p ->
            listening = false
            problem = when (p) {
                null -> null
                SpeechProblem.NOT_ON_THIS_PHONE, SpeechProblem.LANGUAGE_MISSING -> chat.phrase("voice_missing", latest)
                SpeechProblem.NOT_HEARD -> chat.phrase("voice_not_heard", latest)
                SpeechProblem.FAILED -> chat.phrase("voice_failed", latest)
            }
            if (p != null) haptics.error()
        })
    }
    DisposableEffect(Unit) { onDispose(speech::stop) }
    val listen = { problem = null; listening = true; haptics.select(); speech.start(latest) }
    val permission = rememberLauncherForActivityResult(ActivityResultContracts.RequestPermission()) { ok ->
        if (ok) listen() else problem = chat.phrase("voice_permission", latest)
    }

    val messages = vm.messages
    LaunchedEffect(messages.size) { if (messages.isNotEmpty()) list.animateScrollToItem(messages.size) }

    Page(stringResource(R.string.chat), onBack = null, scroll = false) {
        SingleChoiceSegmentedButtonRow(Modifier.fillMaxWidth()) {
            Lang.entries.forEachIndexed { i, l ->
                SegmentedButton(l == lang, { haptics.select(); speech.stop(); listening = false; problem = null; vm.set(CHAT_LANG, l.name) },
                    SegmentedButtonDefaults.itemShape(i, Lang.entries.size), Modifier.heightIn(min = 48.dp)) { Text(l.label, maxLines = 1) }
            }
        }
        LazyColumn(Modifier.weight(1f).fillMaxWidth(), list, verticalArrangement = Arrangement.spacedBy(10.dp)) {
            item { Bubble(chat.phrase("welcome", lang), mine = false) }
            items(messages) { m ->
                Bubble(m.text, m.mine)
                if (m.choose) FlowRow(Modifier.padding(top = 6.dp), Arrangement.spacedBy(8.dp)) {
                    chat.diseases.filter { it != "healthy" }.forEach { d -> SuggestionChip({ haptics.tap(); vm.pickTopic(d, m.lang) }, { Text(chat.name(d, m.lang)) }) }
                }
            }
            if (messages.isEmpty()) item {
                FlowRow(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                    listOf("try_1", "try_2", "try_3").map { chat.phrase(it, lang) }.forEach { q -> SuggestionChip({ send(q) }, { Text(q) }) }
                }
            }
        }
        problem?.let { Text(it, Modifier.semantics { liveRegion = LiveRegionMode.Polite }, MaterialTheme.colorScheme.error, style = MaterialTheme.typography.bodyMedium) }
        Row(Modifier.fillMaxWidth().imePadding().padding(bottom = 12.dp), Arrangement.spacedBy(4.dp), Alignment.CenterVertically) {
            OutlinedTextField(text, { text = it.take(MAX_QUESTION) }, Modifier.weight(1f).testTag("question"), shape = MaterialTheme.shapes.large, maxLines = 4,
                placeholder = { Text(chat.phrase(if (listening) "listening" else "hint", lang)) },
                keyboardOptions = KeyboardOptions(imeAction = ImeAction.Send), keyboardActions = KeyboardActions(onSend = { send(text) }))
            IconButton({
                when {
                    listening -> { speech.stop(); listening = false }
                    ContextCompat.checkSelfPermission(context, Manifest.permission.RECORD_AUDIO) == PackageManager.PERMISSION_GRANTED -> listen()
                    else -> permission.launch(Manifest.permission.RECORD_AUDIO)
                }
            }, Modifier.size(52.dp), colors = if (listening) IconButtonDefaults.filledIconButtonColors() else IconButtonDefaults.iconButtonColors()) {
                Icon(painterResource(if (listening) R.drawable.ic_close else R.drawable.ic_mic), stringResource(if (listening) R.string.chat_mic_stop else R.string.chat_mic))
            }
            IconButton({ send(text) }, Modifier.size(52.dp), enabled = text.isNotBlank(), colors = IconButtonDefaults.filledIconButtonColors()) {
                Icon(painterResource(R.drawable.ic_send), stringResource(R.string.chat_send))
            }
        }
    }
}

@Composable
private fun Bubble(text: String, mine: Boolean) = Box(Modifier.fillMaxWidth(), if (mine) Alignment.CenterEnd else Alignment.CenterStart) {
    val c = MaterialTheme.colorScheme
    Surface(Modifier.widthIn(max = 520.dp).padding(start = if (mine) 40.dp else 0.dp, end = if (mine) 0.dp else 24.dp), MaterialTheme.shapes.medium,
        if (mine) c.primary else c.surfaceContainerHighest, if (mine) c.onPrimary else c.onSurface) {
        Text(text, Modifier.padding(horizontal = 14.dp, vertical = 10.dp), style = MaterialTheme.typography.bodyLarge)
    }
}
