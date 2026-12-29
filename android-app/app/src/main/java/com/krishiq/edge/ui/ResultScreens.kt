package com.krishiq.edge.ui

import android.graphics.Bitmap
import android.graphics.Color as AndroidColor
import androidx.compose.foundation.Image
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.aspectRatio
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.heightIn
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.foundation.selection.toggleable
import androidx.compose.material3.AlertDialog
import androidx.compose.material3.Card
import androidx.compose.material3.HorizontalDivider
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.OutlinedButton
import androidx.compose.material3.Switch
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.saveable.rememberSaveable
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.asImageBitmap
import androidx.compose.ui.layout.ContentScale
import androidx.compose.ui.res.stringResource
import androidx.compose.ui.semantics.Role
import androidx.compose.ui.unit.dp
import androidx.lifecycle.compose.collectAsStateWithLifecycle
import com.krishiq.edge.AppViewModel
import com.krishiq.edge.BuildConfig
import com.krishiq.edge.ModelState
import com.krishiq.edge.R
import com.krishiq.edge.data.Disease
import com.krishiq.edge.inference.Match
import com.krishiq.edge.inference.Status
import java.text.DateFormat
import java.util.Date
import kotlin.math.abs
import kotlin.math.roundToInt
import kotlin.math.sqrt

private fun percent(p: Double) = (p * 100).toInt().coerceIn(0, 99) // never show a rounded-up 100%

/** Coarse map -> smooth translucent colours, blue (low) to red (high). */
private fun heatmapBitmap(map: FloatArray, size: Int = 224): Bitmap {
    val n = sqrt(map.size.toDouble()).roundToInt()
    fun at(v: Int) = ((v + 0.5f) * n / size - 0.5f).coerceIn(0f, n - 1f)
    val px = IntArray(size * size) { i ->
        val y = at(i / size); val x = at(i % size)
        val y0 = y.toInt(); val x0 = x.toInt()
        val y1 = minOf(y0 + 1, n - 1); val x1 = minOf(x0 + 1, n - 1)
        val fy = y - y0; val fx = x - x0
        val v = (map[y0 * n + x0] * (1 - fx) + map[y0 * n + x1] * fx) * (1 - fy) + (map[y1 * n + x0] * (1 - fx) + map[y1 * n + x1] * fx) * fy
        fun ramp(centre: Float) = (255 * (1.5f - abs(4 * v - centre)).coerceIn(0f, 1f)).toInt()
        AndroidColor.argb(115, ramp(3f), ramp(2f), ramp(1f))
    }
    return Bitmap.createBitmap(px, size, size, Bitmap.Config.ARGB_8888)
}

@Composable
fun ResultScreen(vm: AppViewModel, back: () -> Unit, go: (String) -> Unit) {
    val shown = vm.shown ?: return
    val a = shown.analysis
    var overlay by rememberSaveable { mutableStateOf(false) }
    Page(stringResource(R.string.result_title), back) {
        val container = when (a.status) {
            Status.RELIABLE -> MaterialTheme.colorScheme.primaryContainer
            Status.INVALID_IMAGE -> MaterialTheme.colorScheme.errorContainer
            else -> MaterialTheme.colorScheme.tertiaryContainer
        }
        val best = a.matches.firstOrNull()?.let { vm.diseases[it.classId] }
        Section(stringResource(a.status.title()), container) {
            when (a.status) {
                Status.RELIABLE -> {
                    Text(best?.name.orEmpty(), style = MaterialTheme.typography.headlineMedium)
                    Text(stringResource(R.string.confidence, percent(a.matches[0].probability)))
                    // measured on independent sources; missing when it was never measured
                    val right = (vm.model as? ModelState.Ready)?.classifier?.bundle?.metrics?.optJSONObject("external")
                        ?.optJSONObject("selective")?.optDouble("accuracy_on_accepted") ?: Double.NaN
                    if (!right.isNaN()) Text(stringResource(R.string.track_record, percent(right)), style = MaterialTheme.typography.bodySmall)
                    Text(stringResource(R.string.confidence_note), style = MaterialTheme.typography.bodySmall)
                }
                Status.UNCERTAIN -> {
                    Text(stringResource(R.string.most_likely), style = MaterialTheme.typography.bodySmall)
                    Text(best?.name.orEmpty(), style = MaterialTheme.typography.headlineMedium)
                    Text(stringResource(R.string.confidence, percent(a.matches[0].probability)))
                    Text(stringResource(R.string.explain_uncertain))
                }
                Status.UNSUPPORTED -> Text(stringResource(R.string.explain_unsupported))
                Status.INVALID_IMAGE -> {
                    Text(stringResource(R.string.explain_invalid_image))
                    a.issues.forEach { Text(stringResource(it.text())) }
                }
            }
        }
        if (shown.storageLow) Text(stringResource(R.string.storage_low), color = MaterialTheme.colorScheme.error)

        if (shown.photo == null) {
            Text(stringResource(R.string.photo_not_saved))
        } else {
            val photo = remember(shown.photo) { shown.photo.asImageBitmap() }
            Box(Modifier.fillMaxWidth().aspectRatio(photo.width.toFloat() / photo.height)) {
                Image(photo, stringResource(R.string.leaf_photo), Modifier.matchParentSize(), contentScale = ContentScale.FillBounds)
                // the model saw the whole photo squashed to a square, so stretching the map back is exact
                if (overlay && a.heatmap != null) {
                    val map = remember(a.heatmap) { heatmapBitmap(a.heatmap).asImageBitmap() }
                    Image(map, null, Modifier.matchParentSize(), contentScale = ContentScale.FillBounds)
                }
            }
            if (a.heatmap != null) {
                SwitchRow(stringResource(R.string.heatmap_show), stringResource(R.string.heatmap_note), overlay) { overlay = it }
            } else if (a.status == Status.RELIABLE || a.status == Status.UNCERTAIN) {
                Text(stringResource(R.string.heatmap_none))
            }
        }

        if (a.status == Status.RELIABLE && best != null) DiseaseBody(best)
        val others = if (a.status == Status.RELIABLE) a.matches.drop(1).filter { it.probability >= 0.01 } else a.matches
        if (others.isNotEmpty()) {
            Section(stringResource(if (a.status == Status.RELIABLE) R.string.other_matches else R.string.closest_matches)) {
                others.forEach { MatchRow(it, vm.diseases[it.classId], a.status == Status.UNCERTAIN) { go("disease:${it.classId}") } }
            }
        }
        Text(stringResource(R.string.disclaimer), style = MaterialTheme.typography.bodySmall)
        shown.row?.let { row ->
            Text(DateFormat.getDateTimeInstance(DateFormat.MEDIUM, DateFormat.SHORT).format(Date(row.timestamp)) + " · " + stringResource(R.string.model_line, row.modelVersion),
                style = MaterialTheme.typography.bodySmall)
            OutlinedButton({ vm.delete(row); back() }, Modifier.heightIn(min = 48.dp)) { Text(stringResource(R.string.delete)) }
        }
    }
}

@Composable
private fun MatchRow(m: Match, disease: Disease?, symptoms: Boolean, onClick: () -> Unit) {
    Row(Modifier.fillMaxWidth().clickable(onClick = onClick).heightIn(min = 48.dp), Arrangement.SpaceBetween, Alignment.CenterVertically) {
        Column(Modifier.weight(1f)) {
            Text(disease?.name ?: m.classId)
            if (symptoms && disease != null) Text(disease.summary, style = MaterialTheme.typography.bodySmall, color = MaterialTheme.colorScheme.onSurfaceVariant)
        }
        Text("${percent(m.probability)}%")
    }
}

@Composable
private fun SwitchRow(title: String, note: String, on: Boolean, change: (Boolean) -> Unit) {
    Row(Modifier.fillMaxWidth().toggleable(on, role = Role.Switch, onValueChange = change).heightIn(min = 48.dp), Arrangement.spacedBy(12.dp), Alignment.CenterVertically) {
        Column(Modifier.weight(1f)) {
            Text(title)
            Text(note, style = MaterialTheme.typography.bodySmall, color = MaterialTheme.colorScheme.onSurfaceVariant)
        }
        Switch(on, onCheckedChange = null)
    }
}

@Composable
private fun DiseaseBody(d: Disease) {
    Section(stringResource(R.string.symptoms)) {
        Text(d.summary)
        Text(stringResource(R.string.photo_view, d.view), color = MaterialTheme.colorScheme.onSurfaceVariant)
    }
    Section(stringResource(R.string.next_steps)) { d.steps.forEachIndexed { i, s -> Text("${i + 1}. $s") } }
    if (d.sources.isNotEmpty()) Section(stringResource(R.string.sources)) {
        d.sources.forEach { Text(it, style = MaterialTheme.typography.bodySmall) }
    }
}

@Composable
fun DiseaseScreen(d: Disease, back: () -> Unit) = Page(d.name, back) { DiseaseBody(d) }

@Composable
fun DiseasesScreen(vm: AppViewModel, back: () -> Unit, go: (String) -> Unit) = Page(stringResource(R.string.diseases), back) {
    // only what the installed model can recognise
    val ids = (vm.model as? ModelState.Ready)?.classifier?.bundle?.labels ?: vm.diseases.keys.toList()
    ids.mapNotNull(vm.diseases::get).forEach { d ->
        Row(Modifier.fillMaxWidth().clickable { go("disease:${d.id}") }.heightIn(min = 52.dp), verticalAlignment = Alignment.CenterVertically) {
            Text(d.name, style = MaterialTheme.typography.bodyLarge)
        }
        HorizontalDivider()
    }
}

@Composable
fun HistoryScreen(vm: AppViewModel, back: () -> Unit, go: (String) -> Unit) {
    val rows by vm.rows.collectAsStateWithLifecycle()
    Page(stringResource(R.string.history), back, scroll = false) {
        if (rows.isEmpty()) Text(stringResource(R.string.history_empty))
        LazyColumn(verticalArrangement = Arrangement.spacedBy(8.dp)) {
            items(rows, key = { it.id }) { row ->
                Card(Modifier.fillMaxWidth().clickable { vm.showSaved(row) { go("result") } }) {
                    Column(Modifier.padding(16.dp)) {
                        Text(row.diseaseClass?.let { vm.diseases[it]?.name } ?: stringResource(Status.valueOf(row.status).title()),
                            style = MaterialTheme.typography.titleMedium)
                        Text(DateFormat.getDateTimeInstance(DateFormat.MEDIUM, DateFormat.SHORT).format(Date(row.timestamp)),
                            color = MaterialTheme.colorScheme.onSurfaceVariant)
                    }
                }
            }
        }
    }
}

@Composable
fun ModelScreen(vm: AppViewModel, back: () -> Unit, go: (String) -> Unit) = Page(stringResource(R.string.model_info), back) {
    when (val m = vm.model) {
        is ModelState.Ready -> {
            val b = m.classifier.bundle
            OutlinedButton({ go("performance") }, Modifier.fillMaxWidth().heightIn(min = 48.dp)) { Text(stringResource(R.string.performance)) }
            Section(stringResource(R.string.model_limits), MaterialTheme.colorScheme.tertiaryContainer) { Text(stringResource(R.string.model_limits_body)) }
            Text(stringResource(R.string.model_line, b.modelVersion), style = MaterialTheme.typography.bodySmall)
        }
        is ModelState.Failed -> Text(stringResource(m.problem.text()))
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
    for ((key, title) in listOf("test" to R.string.performance_test, "external" to R.string.performance_external)) {
        val m = b.metrics.optJSONObject(key) ?: continue
        Section(stringResource(title, m.getInt("n"))) {
            for ((label, field) in listOf(R.string.metric_accuracy to "accuracy", R.string.metric_precision to "macro_precision",
                R.string.metric_recall to "macro_recall", R.string.metric_f1 to "macro_f1")) ValueRow(stringResource(label), share(m.getDouble(field)))
            HorizontalDivider()
            Text(stringResource(R.string.model_recall), style = MaterialTheme.typography.titleSmall)
            val recall = m.getJSONObject("recall")
            b.labels.filter(recall::has).forEach { ValueRow(name(it), share(recall.getDouble(it))) }
            HorizontalDivider()
            Text(stringResource(R.string.performance_confusion), style = MaterialTheme.typography.titleSmall)
            // a full matrix is unreadable on a phone: list each true condition with the answers it got
            val ids = m.getJSONArray("labels_present")
            val rows = m.getJSONArray("confusion_matrix")
            for (i in 0 until ids.length()) {
                val row = rows.getJSONArray(i)
                val got = (0 until ids.length()).filter { row.getInt(it) > 0 }.sortedByDescending(row::getInt)
                if (got.isNotEmpty()) Text(name(ids.getString(i)) + " → " + got.joinToString { "${name(ids.getString(it))} ${row.getInt(it)}" },
                    style = MaterialTheme.typography.bodySmall)
            }
        }
    }
    Text(stringResource(R.string.model_line, b.modelVersion), style = MaterialTheme.typography.bodySmall)
}

@Composable
private fun ValueRow(label: String, value: String) = Row(Modifier.fillMaxWidth(), Arrangement.SpaceBetween) {
    Text(label, Modifier.weight(1f))
    Text(value)
}

@Composable
fun SettingsScreen(vm: AppViewModel, back: () -> Unit) {
    val save by vm.saveResults.collectAsStateWithLifecycle()
    var confirm by rememberSaveable { mutableStateOf(false) }
    Page(stringResource(R.string.settings), back) {
        SwitchRow(stringResource(R.string.save_results), stringResource(R.string.save_results_note), save) { vm.setSaveResults(it) }
        OutlinedButton({ confirm = true }, Modifier.heightIn(min = 48.dp)) { Text(stringResource(R.string.delete_all)) }
        Text(stringResource(R.string.offline_ready))
        Text(stringResource(R.string.version, BuildConfig.VERSION_NAME), style = MaterialTheme.typography.bodySmall)
    }
    if (confirm) AlertDialog(
        onDismissRequest = { confirm = false },
        text = { Text(stringResource(R.string.delete_all_confirm)) },
        confirmButton = { TextButton({ vm.deleteAll(); confirm = false }) { Text(stringResource(R.string.delete)) } },
        dismissButton = { TextButton({ confirm = false }) { Text(stringResource(R.string.cancel)) } },
    )
}
