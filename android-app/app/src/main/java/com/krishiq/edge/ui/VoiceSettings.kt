package com.krishiq.edge.ui

import android.content.Intent
import androidx.compose.animation.core.RepeatMode
import androidx.compose.animation.core.animateFloat
import androidx.compose.animation.core.infiniteRepeatable
import androidx.compose.animation.core.rememberInfiniteTransition
import androidx.compose.animation.core.tween
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.FlowRow
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.heightIn
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.selection.selectable
import androidx.compose.foundation.selection.selectableGroup
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.ExperimentalMaterial3Api
import androidx.compose.material3.Icon
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.ModalBottomSheet
import androidx.compose.material3.RadioButton
import androidx.compose.material3.SegmentedButton
import androidx.compose.material3.SegmentedButtonDefaults
import androidx.compose.material3.SingleChoiceSegmentedButtonRow
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.material3.rememberModalBottomSheetState
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.alpha
import androidx.compose.ui.graphics.graphicsLayer
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.platform.testTag
import androidx.compose.ui.res.painterResource
import androidx.compose.ui.semantics.LiveRegionMode
import androidx.compose.ui.semantics.Role
import androidx.compose.ui.semantics.heading
import androidx.compose.ui.semantics.liveRegion
import androidx.compose.ui.semantics.semantics
import androidx.compose.ui.unit.dp
import com.krishiq.edge.R
import com.krishiq.edge.Settings
import com.krishiq.edge.chat.ChatEngine
import com.krishiq.edge.chat.Gender
import com.krishiq.edge.chat.Lang
import com.krishiq.edge.chat.Rate
import com.krishiq.edge.chat.SpeakState
import com.krishiq.edge.chat.Speaker
import com.krishiq.edge.chat.genderOf
import com.krishiq.edge.chat.pickVoice
import com.krishiq.edge.chat.voicesOf

/** Reads a text aloud; while it is read, the same button pauses and resumes, and a second one stops. */
@Composable
fun SpeakButton(speaker: Speaker, chat: ChatEngine, settings: Settings, id: Any, text: String, lang: Lang, gender: Gender = settings.voice, label: String = "speak") {
    val haptics = LocalHaptics.current
    val state = if (speaker.id == id) speaker.state else null
    FlowRow {
        TextButton({ haptics.tap(); speaker.toggle(id, text, lang, gender, settings.rate) }, Modifier.heightIn(min = 48.dp).testTag("speak")) {
            val icon = when (state) { SpeakState.SPEAKING -> R.drawable.ic_pause; SpeakState.PAUSED -> R.drawable.ic_play; else -> R.drawable.ic_speaker }
            Icon(painterResource(icon), null, if (state == SpeakState.SPEAKING || state == SpeakState.LOADING) Modifier.pulse() else Modifier)
            Text(chat.phrase(when (state) { SpeakState.SPEAKING -> "pause"; SpeakState.PAUSED -> "resume"; SpeakState.LOADING -> "speak_wait"; null -> label }, lang),
                Modifier.padding(start = 6.dp))
        }
        if (state != null) TextButton({ haptics.tap(); speaker.stop() }, Modifier.heightIn(min = 48.dp)) {
            Icon(painterResource(R.drawable.ic_stop), null)
            Text(chat.phrase("stop", lang), Modifier.padding(start = 6.dp))
        }
    }
}

@Composable
private fun Modifier.pulse(): Modifier {
    if (LocalCalm.current) return this
    val strength = rememberInfiniteTransition(label = "speaking").animateFloat(1f, .35f, infiniteRepeatable(tween(600), RepeatMode.Reverse), label = "speaking")
    return graphicsLayer { alpha = strength.value }
}

@Composable
fun <T> ChoiceRow(options: List<T>, chosen: T, label: (T) -> String, choose: (T) -> Unit) = SingleChoiceSegmentedButtonRow(Modifier.fillMaxWidth()) {
    val haptics = LocalHaptics.current
    options.forEachIndexed { i, o ->
        SegmentedButton(o == chosen, { haptics.select(); choose(o) }, SegmentedButtonDefaults.itemShape(i, options.size), Modifier.heightIn(min = 48.dp)) { Text(label(o), maxLines = 1) }
    }
}

@OptIn(ExperimentalMaterial3Api::class)
@Composable
fun VoiceSettings(speaker: Speaker, chat: ChatEngine, settings: Settings, problem: String?, onLang: (Lang) -> Unit, onVoice: (Gender) -> Unit, onRate: (Rate) -> Unit, onClose: () -> Unit) =
    ModalBottomSheet(onClose, sheetState = rememberModalBottomSheetState(skipPartiallyExpanded = true)) {
        val lang = settings.chatLang
        val context = LocalContext.current
        val haptics = LocalHaptics.current
        val voices = speaker.voices
        val own = voicesOf(voices.orEmpty(), lang)
        val used = pickVoice(voices.orEmpty(), lang, settings.voice)
        val usedGender = used?.let { genderOf(it.name) }
        @Composable fun title(id: String) = Text(chat.phrase(id, lang), Modifier.semantics { heading() }, style = MaterialTheme.typography.titleMedium)
        @Composable fun preview(g: Gender) = SpeakButton(speaker, chat, settings, "preview $g", chat.phrase("preview_text", lang), lang, g, "preview")

        Column(Modifier.verticalScroll(rememberScrollState()).padding(horizontal = 20.dp).padding(bottom = 24.dp), Arrangement.spacedBy(12.dp)) {
            title("language")
            ChoiceRow(Lang.entries, lang, { it.label }, onLang)
            title("voice")
            if (voices == null) Note(chat.phrase("speak_wait", lang))
            else Column(Modifier.selectableGroup()) {
                for (g in Gender.entries) {
                    val there = own.any { genderOf(it.name) == g }
                    FlowRow(Modifier.fillMaxWidth(), Arrangement.SpaceBetween, itemVerticalAlignment = Alignment.CenterVertically) {
                        Row(Modifier.selectable(usedGender == g, there, Role.RadioButton) { haptics.select(); onVoice(g) }.heightIn(min = 48.dp).padding(end = 12.dp),
                            Arrangement.spacedBy(10.dp), Alignment.CenterVertically) {
                            RadioButton(usedGender == g, null, enabled = there)
                            Text(chat.phrase(g.name.lowercase(), lang), if (there) Modifier else Modifier.alpha(.6f))
                        }
                        if (there) preview(g) else Note(chat.phrase("voice_absent", lang))
                    }
                }
                if (used != null && usedGender == null) {
                    FlowRow(Modifier.fillMaxWidth(), Arrangement.SpaceBetween, itemVerticalAlignment = Alignment.CenterVertically) {
                        Text(chat.phrase("voice_unnamed", lang))
                        preview(settings.voice)
                    }
                    Note(chat.phrase("voice_unnamed_note", lang))
                }
            }
            if (voices != null && used == null && problem == null) Note(chat.phrase("speak_missing", lang), color = MaterialTheme.colorScheme.error)
            problem?.let { Note(it, Modifier.semantics { liveRegion = LiveRegionMode.Polite }, MaterialTheme.colorScheme.error) }
            // the second one is the phone's own settings page, for engines without an install page
            if (voices != null && Gender.entries.any { g -> own.none { genderOf(it.name) == g } }) LinkRow(chat.phrase("install_voice", lang), {
                listOf(speaker.installIntent(), Intent("com.android.settings.TTS_SETTINGS")).firstOrNull { runCatching { context.startActivity(it) }.isSuccess }
            })
            title("speed")
            ChoiceRow(Rate.entries, settings.rate, { chat.phrase(it.name.lowercase(), lang) }, onRate)
        }
    }
