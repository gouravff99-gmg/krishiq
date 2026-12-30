package com.krishiq.edge.ui

import android.content.Intent
import android.provider.Settings
import android.text.format.Formatter
import androidx.compose.foundation.Image
import androidx.compose.foundation.background
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.PaddingValues
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.heightIn
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.material3.HorizontalDivider
import androidx.compose.material3.Icon
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.SegmentedButton
import androidx.compose.material3.SegmentedButtonDefaults
import androidx.compose.material3.SingleChoiceSegmentedButtonRow
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.produceState
import androidx.compose.runtime.saveable.rememberSaveable
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.graphics.ImageBitmap
import androidx.compose.ui.graphics.asImageBitmap
import androidx.compose.ui.layout.ContentScale
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.res.painterResource
import androidx.compose.ui.res.pluralStringResource
import androidx.compose.ui.res.stringResource
import androidx.compose.ui.semantics.Role
import androidx.compose.ui.unit.dp
import androidx.lifecycle.compose.collectAsStateWithLifecycle
import com.krishiq.edge.AppViewModel
import com.krishiq.edge.BuildConfig
import com.krishiq.edge.HAPTICS
import com.krishiq.edge.ModelState
import com.krishiq.edge.R
import com.krishiq.edge.REDUCED_MOTION
import com.krishiq.edge.SAVE_RESULTS
import com.krishiq.edge.THEME
import com.krishiq.edge.Theme
import com.krishiq.edge.data.Disease
import com.krishiq.edge.data.PredictionRow
import com.krishiq.edge.inference.Status
import java.text.DateFormat
import java.util.Date

private val ARCHITECTURES = mapOf("convnext" to "ConvNeXt-Tiny", "mobilenetv3" to "MobileNetV3-Large", "efficientnet_b0" to "EfficientNet-B0")

fun PredictionRow.date(): String = DateFormat.getDateTimeInstance(DateFormat.MEDIUM, DateFormat.SHORT).format(Date(timestamp))

@Composable
fun ResultRow(vm: AppViewModel, row: PredictionRow, modifier: Modifier = Modifier, onClick: () -> Unit) {
    val haptics = LocalHaptics.current
    val status = Status.valueOf(row.status)
    val image by produceState<ImageBitmap?>(null, row.id) { value = vm.thumbnail(row)?.asImageBitmap() }
    Row(
        modifier.fillMaxWidth().clip(MaterialTheme.shapes.medium).clickable(role = Role.Button) { haptics.tap(); onClick() }.padding(vertical = 8.dp),
        Arrangement.spacedBy(12.dp), Alignment.CenterVertically,
    ) {
        Box(Modifier.size(64.dp).clip(MaterialTheme.shapes.small).background(MaterialTheme.colorScheme.surfaceVariant)) {
            image?.let { Image(it, null, Modifier.fillMaxSize(), contentScale = ContentScale.Crop) }
        }
        Column(Modifier.weight(1f), Arrangement.spacedBy(2.dp)) {
            Text(row.diseaseClass?.let { vm.diseases[it]?.name } ?: stringResource(status.title()), style = MaterialTheme.typography.titleMedium)
            Note(row.date())
        }
        Icon(painterResource(status.icon()), stringResource(status.title()), tint = when (status) {
            Status.RELIABLE -> MaterialTheme.colorScheme.primary
            Status.UNCERTAIN -> MaterialTheme.colorScheme.tertiary
            Status.UNSUPPORTED -> MaterialTheme.colorScheme.onSurfaceVariant
            Status.INVALID_IMAGE -> MaterialTheme.colorScheme.error
        })
    }
}

@Composable
fun HistoryScreen(vm: AppViewModel, go: (String) -> Unit) {
    val rows by vm.rows.collectAsStateWithLifecycle()
    Page(stringResource(R.string.history), onBack = null, scroll = false) {
        if (rows.isEmpty()) {
            Icon(painterResource(R.drawable.ic_history), null, Modifier.padding(top = 32.dp).size(56.dp), tint = MaterialTheme.colorScheme.primary)
            Text(stringResource(R.string.history_empty), style = MaterialTheme.typography.titleLarge)
            Note(stringResource(R.string.history_empty_note))
            ActionButton(stringResource(R.string.scan_leaf), { go("camera") }, icon = R.drawable.ic_camera, enabled = vm.model is ModelState.Ready)
        } else LazyColumn(contentPadding = PaddingValues(bottom = 24.dp)) {
            items(rows, key = { it.id }) { row ->
                ResultRow(vm, row, if (LocalCalm.current) Modifier else Modifier.animateItem()) { vm.showSaved(row) { go("result") } }
                HorizontalDivider(color = MaterialTheme.colorScheme.outlineVariant)
            }
        }
    }
}

@Composable
fun DiseaseBody(d: Disease, modifier: Modifier = Modifier) = Column(modifier, Arrangement.spacedBy(12.dp)) {
    Expandable(stringResource(R.string.next_steps), startOpen = true) { d.steps.forEachIndexed { i, s -> Text("${i + 1}. $s") } }
    Expandable(stringResource(R.string.symptoms)) {
        Text(d.summary)
        Note(stringResource(R.string.plant_part, d.view))
    }
    if (d.cause != null) Expandable(stringResource(R.string.cause)) { Text(d.cause) }
    if (d.sources.isNotEmpty()) Expandable(stringResource(R.string.sources)) { d.sources.forEach { Note(it) } }
}

@Composable
fun DiseaseScreen(d: Disease, back: () -> Unit) = Page(d.name, back) {
    Text(d.summary, style = MaterialTheme.typography.bodyLarge)
    Section(stringResource(R.string.facts)) {
        ValueRow(stringResource(R.string.part_label), d.view)
        if (d.cause != null) Text(stringResource(R.string.cause_line, d.cause))
    }
    Section(stringResource(R.string.next_steps)) { d.steps.forEachIndexed { i, s -> Text("${i + 1}. $s") } }
    if (d.sources.isNotEmpty()) Expandable(stringResource(R.string.sources)) { d.sources.forEach { Note(it) } }
    Note(stringResource(R.string.disclaimer))
}

@Composable
fun DiseasesScreen(vm: AppViewModel, go: (String) -> Unit) = Page(stringResource(R.string.diseases), onBack = null) {
    // only what the installed model can recognise
    val ids = (vm.model as? ModelState.Ready)?.classifier?.bundle?.labels ?: vm.diseases.keys.toList()
    Note(stringResource(R.string.diseases_note))
    Column {
        ids.mapNotNull(vm.diseases::get).forEach { d ->
            LinkRow(d.name, { go("disease:${d.id}") }, d.view)
            HorizontalDivider(color = MaterialTheme.colorScheme.outlineVariant)
        }
    }
}

@Composable
fun ModelScreen(vm: AppViewModel, back: () -> Unit, go: (String) -> Unit) = Page(stringResource(R.string.model_info), back) {
    when (val m = vm.model) {
        is ModelState.Ready -> {
            val b = m.classifier.bundle
            Section(stringResource(R.string.model_ready), container = MaterialTheme.colorScheme.primaryContainer, icon = R.drawable.ic_check) { Text(stringResource(R.string.offline_ready)) }
            Section(stringResource(R.string.model_facts)) {
                ValueRow(stringResource(R.string.model_architecture), ARCHITECTURES[b.architecture] ?: b.architecture)
                ValueRow(stringResource(R.string.model_classes), "${b.labels.size}")
                b.metrics.optJSONObject("train")?.let { ValueRow(stringResource(R.string.model_photos), "%,d".format(it.getInt("n"))) }
                b.evaluatedOn?.let { ValueRow(stringResource(R.string.model_evaluated), it) }
                ValueRow(stringResource(R.string.model_dataset), b.datasetVersion)
                ValueRow(stringResource(R.string.model_version), b.modelVersion)
                Note(stringResource(R.string.model_sources))
                LinkRow(stringResource(R.string.performance), { go("performance") }, stringResource(R.string.performance_link))
            }
            Section(stringResource(R.string.model_limits), container = MaterialTheme.colorScheme.tertiaryContainer, icon = R.drawable.ic_alert) { Text(stringResource(R.string.model_limits_body)) }
        }
        is ModelState.Failed -> Section(stringResource(R.string.model_failed), container = MaterialTheme.colorScheme.errorContainer, icon = R.drawable.ic_alert) { Text(stringResource(m.problem.text())) }
        ModelState.Loading -> Text(stringResource(R.string.model_loading))
    }
}

/** Measured results of the installed model; every number comes from metrics.json, written by the evaluation. */
@Composable
fun PerformanceScreen(vm: AppViewModel, back: () -> Unit) = Page(stringResource(R.string.performance), back) {
    val b = (vm.model as? ModelState.Ready)?.classifier?.bundle ?: return@Page
    fun name(id: String) = vm.diseases[id]?.name ?: id
    fun share(p: Double) = "%.1f%%".format(p * 100)
    Text(stringResource(R.string.performance_note))
    for ((key, title) in listOf("external" to R.string.performance_external, "test" to R.string.performance_test)) {
        val m = b.metrics.optJSONObject(key) ?: continue
        Section(stringResource(title)) {
            Note(stringResource(if (key == "external") R.string.performance_external_note else R.string.performance_test_note, m.getInt("n")))
            for ((label, field) in listOf(R.string.metric_accuracy to "accuracy", R.string.metric_precision to "macro_precision",
                R.string.metric_recall to "macro_recall", R.string.metric_f1 to "macro_f1")) ValueRow(stringResource(label), share(m.getDouble(field)))
        }
        Expandable(stringResource(R.string.model_recall)) {
            val recall = m.getJSONObject("recall")
            b.labels.filter(recall::has).forEach { ValueRow(name(it), share(recall.getDouble(it))) }
            val untested = b.labels.filterNot(recall::has)
            if (untested.isNotEmpty()) Note(stringResource(R.string.recall_untested, untested.joinToString(transform = ::name)))
        }
        Expandable(stringResource(R.string.performance_confusion)) {
            // a full matrix is unreadable on a phone: list each true condition with the answers it got
            val ids = m.getJSONArray("labels_present")
            val rows = m.getJSONArray("confusion_matrix")
            for (i in 0 until ids.length()) {
                val row = rows.getJSONArray(i)
                val got = (0 until ids.length()).filter { row.getInt(it) > 0 }.sortedByDescending(row::getInt)
                if (got.isNotEmpty()) Column {
                    Text(name(ids.getString(i)), style = MaterialTheme.typography.titleSmall)
                    Note(got.joinToString { "${name(ids.getString(it))} ${row.getInt(it)}" })
                }
            }
        }
    }
    Note(stringResource(R.string.model_line, b.modelVersion))
}

@Composable
fun SettingsScreen(vm: AppViewModel, go: (String) -> Unit) {
    val settings by vm.settings.collectAsStateWithLifecycle()
    val rows by vm.rows.collectAsStateWithLifecycle()
    val bytes by vm.storageBytes.collectAsStateWithLifecycle()
    var confirm by rememberSaveable { mutableStateOf(false) }
    val context = LocalContext.current
    val haptics = LocalHaptics.current
    val s = settings ?: return
    Page(stringResource(R.string.settings), onBack = null) {
        Section(stringResource(R.string.set_look)) {
            Text(stringResource(R.string.set_theme))
            SingleChoiceSegmentedButtonRow(Modifier.fillMaxWidth()) {
                listOf(Theme.SYSTEM to R.string.theme_system, Theme.LIGHT to R.string.theme_light, Theme.DARK to R.string.theme_dark).forEachIndexed { i, (theme, label) ->
                    SegmentedButton(s.theme == theme, { haptics.select(); vm.set(THEME, theme.name) }, SegmentedButtonDefaults.itemShape(i, 3), Modifier.heightIn(min = 48.dp)) {
                        Text(stringResource(label), maxLines = 1)
                    }
                }
            }
            SwitchRow(stringResource(R.string.set_haptics), stringResource(R.string.set_haptics_note), s.haptics) { vm.set(HAPTICS, it) }
            SwitchRow(stringResource(R.string.set_motion), stringResource(R.string.set_motion_note), s.reducedMotion) { vm.set(REDUCED_MOTION, it) }
            LinkRow(stringResource(R.string.set_accessibility), { context.startActivity(Intent(Settings.ACTION_ACCESSIBILITY_SETTINGS)) }, stringResource(R.string.set_accessibility_note))
        }
        Section(stringResource(R.string.set_storage)) {
            SwitchRow(stringResource(R.string.save_results), stringResource(R.string.save_results_note), s.saveResults) { vm.set(SAVE_RESULTS, it) }
            ValueRow(stringResource(R.string.set_saved), pluralStringResource(R.plurals.saved_results, rows.size, rows.size, Formatter.formatShortFileSize(context, bytes)))
            ActionButton(stringResource(R.string.delete_all), { confirm = true }, filled = false, enabled = rows.isNotEmpty())
        }
        Section(stringResource(R.string.set_about)) {
            LinkRow(stringResource(R.string.model_info), { go("model") }, stringResource(if (vm.model is ModelState.Ready) R.string.model_ready_offline else R.string.model_failed))
            LinkRow(stringResource(R.string.about), { go("about") }, stringResource(R.string.version, BuildConfig.VERSION_NAME))
        }
    }
    if (confirm) ConfirmDelete(stringResource(R.string.delete_all_confirm), { confirm = false }) { vm.deleteAll(); confirm = false }
}

@Composable
fun AboutScreen(back: () -> Unit) = Page(stringResource(R.string.about), back) {
    Text(stringResource(R.string.about_body), style = MaterialTheme.typography.bodyLarge)
    Section(stringResource(R.string.privacy)) { Text(stringResource(R.string.privacy_body)) }
    Section(stringResource(R.string.credits)) { Text(stringResource(R.string.credits_body)) }
    Note(stringResource(R.string.version, BuildConfig.VERSION_NAME))
}
