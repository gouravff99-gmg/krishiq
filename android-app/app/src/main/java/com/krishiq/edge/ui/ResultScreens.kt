package com.krishiq.edge.ui

import android.graphics.Bitmap
import android.graphics.Color as AndroidColor
import androidx.compose.animation.core.Animatable
import androidx.compose.animation.core.animateFloatAsState
import androidx.compose.animation.core.tween
import androidx.compose.foundation.Image
import androidx.compose.foundation.background
import androidx.compose.foundation.clickable
import androidx.compose.foundation.gestures.detectTapGestures
import androidx.compose.foundation.gestures.rememberTransformableState
import androidx.compose.foundation.gestures.transformable
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.aspectRatio
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.heightIn
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.safeDrawingPadding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.material3.Icon
import androidx.compose.material3.IconButton
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.SegmentedButton
import androidx.compose.material3.SegmentedButtonDefaults
import androidx.compose.material3.SingleChoiceSegmentedButtonRow
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableFloatStateOf
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.saveable.rememberSaveable
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.draw.clipToBounds
import androidx.compose.ui.draw.drawBehind
import androidx.compose.ui.geometry.CornerRadius
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.geometry.Size
import androidx.compose.ui.graphics.Brush
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.asImageBitmap
import androidx.compose.ui.graphics.graphicsLayer
import androidx.compose.ui.input.pointer.pointerInput
import androidx.compose.ui.layout.ContentScale
import androidx.compose.ui.layout.onSizeChanged
import androidx.compose.ui.res.painterResource
import androidx.compose.ui.res.stringResource
import androidx.compose.ui.semantics.Role
import androidx.compose.ui.semantics.heading
import androidx.compose.ui.semantics.semantics
import androidx.compose.ui.unit.IntSize
import androidx.compose.ui.unit.dp
import com.krishiq.edge.AppViewModel
import com.krishiq.edge.ModelState
import com.krishiq.edge.R
import com.krishiq.edge.inference.Analysis
import com.krishiq.edge.inference.Match
import com.krishiq.edge.inference.ModelBundle
import com.krishiq.edge.inference.Status
import com.krishiq.edge.data.Disease
import kotlin.math.roundToInt
import kotlin.math.sqrt

fun percent(p: Double) = (p * 100).toInt().coerceIn(0, 99) // never show a rounded-up 100%

/** One violet hue, as strong as the influence: no colour of a leaf or a lesion, and the rest of the leaf keeps its own colours. Same as ml/explainability/gradcam.py. */
private fun heatColour(v: Float): Int {
    fun mix(low: Int, high: Int) = (low + (high - low) * v).toInt()
    return AndroidColor.argb((191 * v).toInt(), mix(196, 76), mix(181, 29), mix(253, 149))
}

/** Coarse map -> smooth translucent colours. */
private fun heatmapBitmap(map: FloatArray, size: Int = 224): Bitmap {
    val n = sqrt(map.size.toDouble()).roundToInt()
    fun at(v: Int) = ((v + 0.5f) * n / size - 0.5f).coerceIn(0f, n - 1f)
    val px = IntArray(size * size) { i ->
        val y = at(i / size); val x = at(i % size)
        val y0 = y.toInt(); val x0 = x.toInt()
        val y1 = minOf(y0 + 1, n - 1); val x1 = minOf(x0 + 1, n - 1)
        val fy = y - y0; val fx = x - x0
        heatColour((map[y0 * n + x0] * (1 - fx) + map[y0 * n + x1] * fx) * (1 - fy) + (map[y1 * n + x0] * (1 - fx) + map[y1 * n + x1] * fx) * fy)
    }
    return Bitmap.createBitmap(px, size, size, Bitmap.Config.ARGB_8888)
}

/** Fades and lifts a block in, a little later for each [index]. Only when a new result is shown for the first time. */
@Composable
private fun Modifier.arrive(index: Int, play: Boolean): Modifier {
    val t = remember { Animatable(if (play) 0f else 1f) }
    LaunchedEffect(Unit) { t.animateTo(1f, tween(320, 60 * index, EaseOut)) }
    return graphicsLayer { alpha = t.value; translationY = (1 - t.value) * 16.dp.toPx() }
}

@Composable
fun ResultScreen(vm: AppViewModel, back: () -> Unit, go: (String) -> Unit) {
    val shown = vm.shown ?: return
    val a = shown.analysis
    val calm = LocalCalm.current
    val play = remember(shown) { !shown.revealed && !calm }
    LaunchedEffect(shown) { shown.revealed = true }
    var confirm by rememberSaveable { mutableStateOf(false) }
    // limits and track record belong to the installed model; an older saved result was judged by other limits
    val bundle = (vm.model as? ModelState.Ready)?.classifier?.bundle?.takeIf { shown.row == null || shown.row.modelVersion == it.modelVersion }
    val best = a.matches.firstOrNull()?.let { vm.diseases[it.classId] }

    Page(stringResource(R.string.result_title), back) {
        Verdict(a, best, bundle, play, Modifier.arrive(0, play))
        if (shown.storageLow) Text(stringResource(R.string.storage_low), color = MaterialTheme.colorScheme.error)
        Column(Modifier.arrive(1, play), Arrangement.spacedBy(8.dp)) {
            if (shown.photo == null) Note(stringResource(R.string.photo_not_saved)) else {
                val haptics = LocalHaptics.current
                Box(Modifier.fillMaxWidth().heightIn(max = 400.dp), Alignment.Center) {
                    Box(Modifier.clip(MaterialTheme.shapes.medium).clickable(onClickLabel = stringResource(R.string.view_full), role = Role.Button) { haptics.tap(); go("viewer") }) {
                        Photo(shown.photo, a.heatmap, vm.showHeatmap)
                        Icon(painterResource(R.drawable.ic_expand), null,
                            Modifier.align(Alignment.BottomEnd).padding(12.dp).background(Color.Black.copy(alpha = .55f), CircleShape).padding(8.dp).size(20.dp), Color.White)
                    }
                }
                if (a.heatmap != null) {
                    PhotoToggle(vm)
                    if (vm.showHeatmap) HeatLegend(MaterialTheme.colorScheme.onSurfaceVariant)
                    Note(stringResource(R.string.heatmap_note))
                } else if (a.status == Status.RELIABLE || a.status == Status.UNCERTAIN) Note(stringResource(R.string.heatmap_none))
            }
        }
        if (a.matches.isNotEmpty()) Section(stringResource(R.string.top_three), Modifier.arrive(2, play)) {
            Note(stringResource(R.string.top_three_note))
            a.matches.forEach { MatchRow(it, vm.diseases[it.classId], play) { go("disease:${it.classId}") } }
        }
        if (a.matches.isNotEmpty() && bundle != null) Expandable(stringResource(R.string.score_title), Modifier.arrive(3, play)) {
            ValueRow(stringResource(R.string.score_this), "${percent(a.matches[0].probability)}%")
            val limit = bundle.limitFor(a.matches[0].classId)
            if (limit <= 1) ValueRow(stringResource(R.string.score_limit), "${percent(limit)}%") else Text(stringResource(R.string.one_farm_limit))
            Text(stringResource(R.string.score_calibrated))
            // measured on independent sources; missing when it was never measured
            bundle.trackRecord()?.let { Text(stringResource(R.string.track_record, percent(it))) }
            LinkRow(stringResource(R.string.performance), { go("performance") }, stringResource(R.string.score_not_accuracy))
        }
        // an uncertain result gets no advice on what to do about a disease
        if (a.status == Status.RELIABLE && best != null) DiseaseBody(best, Modifier.arrive(4, play))
        Note(stringResource(R.string.disclaimer))
        shown.row?.let { row ->
            Note(row.date() + " · " + stringResource(R.string.model_line, row.modelVersion))
            ActionButton(stringResource(R.string.delete_result), { confirm = true }, filled = false)
            if (confirm) ConfirmDelete(stringResource(R.string.delete_one_confirm), { confirm = false }) { confirm = false; vm.delete(row); back() }
        }
    }
}

private fun ModelBundle.trackRecord() =
    metrics.optJSONObject("external")?.optJSONObject("selective")?.optDouble("accuracy_on_accepted")?.takeIf { !it.isNaN() }

/** The answer: state, condition, plant part, score against the limit, and what it means. */
@Composable
private fun Verdict(a: Analysis, best: Disease?, bundle: ModelBundle?, play: Boolean, modifier: Modifier) =
    Section(stringResource(a.status.title()), modifier, a.status.container(), a.status.icon()) {
        val soft = androidx.compose.material3.LocalContentColor.current
        when (a.status) {
            Status.RELIABLE, Status.UNCERTAIN -> {
                if (a.status == Status.UNCERTAIN) Text(stringResource(R.string.most_likely))
                Text(best?.name.orEmpty(), Modifier.semantics { heading() }, style = MaterialTheme.typography.headlineMedium)
                if (best != null) Note(stringResource(R.string.plant_part, best.view), color = soft)
                val p = a.matches[0].probability
                Text(stringResource(R.string.confidence, percent(p)), style = MaterialTheme.typography.titleMedium)
                val limit = bundle?.limitFor(a.matches[0].classId)
                Meter(p, limit?.takeIf { it <= 1 }, play, soft)
                if (limit != null) Note(when {
                    limit > 1 -> stringResource(R.string.one_farm_limit)
                    a.status == Status.RELIABLE -> stringResource(R.string.above_limit, percent(limit))
                    else -> stringResource(R.string.below_limit, percent(limit))
                }, color = soft)
                Text(if (a.status == Status.RELIABLE) best?.summary.orEmpty() else stringResource(R.string.explain_uncertain))
            }
            Status.UNSUPPORTED -> Text(stringResource(R.string.explain_unsupported))
            Status.INVALID_IMAGE -> {
                Text(stringResource(R.string.explain_invalid_image))
                a.issues.forEach { Text(stringResource(it.text())) }
            }
        }
    }

/** Bar filled to [value], with a mark at [limit]. The numbers are always written next to it. */
@Composable
private fun Meter(value: Double, limit: Double?, play: Boolean, color: Color, height: Int = 10) {
    val fill = remember { Animatable(if (play) 0f else value.toFloat()) }
    LaunchedEffect(value) { fill.animateTo(value.toFloat(), tween(700, 200, EaseOut)) }
    Box(Modifier.fillMaxWidth().padding(vertical = 4.dp).height(height.dp).drawBehind {
        val round = CornerRadius(size.height / 2)
        drawRoundRect(color, alpha = .18f, cornerRadius = round)
        drawRoundRect(color, size = Size(size.width * fill.value, size.height), cornerRadius = round)
        if (limit != null) {
            val x = size.width * limit.toFloat()
            drawLine(color, Offset(x, -4.dp.toPx()), Offset(x, size.height + 4.dp.toPx()), 2.dp.toPx())
        }
    })
}

@Composable
private fun MatchRow(m: Match, disease: Disease?, play: Boolean, onClick: () -> Unit) {
    val haptics = LocalHaptics.current
    Column(Modifier.fillMaxWidth().clickable(role = Role.Button) { haptics.tap(); onClick() }.heightIn(min = 48.dp).padding(vertical = 8.dp), Arrangement.spacedBy(2.dp)) {
        Row(Modifier.fillMaxWidth(), Arrangement.spacedBy(12.dp)) {
            Text(disease?.name ?: m.classId, Modifier.weight(1f), style = MaterialTheme.typography.titleSmall)
            Text(if (m.probability < 0.01) stringResource(R.string.below_one_percent) else "${percent(m.probability)}%", style = MaterialTheme.typography.titleSmall)
        }
        Meter(m.probability, null, play, MaterialTheme.colorScheme.primary, height = 6)
        if (disease != null) Note(disease.summary)
    }
}

/** The photo with the model's heatmap on top. The model saw the whole photo squashed to a square, so stretching the map back is exact. */
@Composable
private fun Photo(photo: Bitmap, heatmap: FloatArray?, showHeatmap: Boolean, modifier: Modifier = Modifier) {
    val image = remember(photo) { photo.asImageBitmap() }
    val visible = animateFloatAsState(if (showHeatmap) 1f else 0f, motion(250), label = "heatmap")
    Box(modifier.aspectRatio(image.width.toFloat() / image.height)) {
        Image(image, stringResource(if (showHeatmap) R.string.leaf_photo_heatmap else R.string.leaf_photo), Modifier.matchParentSize(), contentScale = ContentScale.FillBounds)
        if (heatmap != null) {
            val map = remember(heatmap) { heatmapBitmap(heatmap).asImageBitmap() }
            Image(map, null, Modifier.matchParentSize().graphicsLayer { alpha = visible.value }, contentScale = ContentScale.FillBounds)
        }
    }
}

@Composable
private fun PhotoToggle(vm: AppViewModel) {
    val haptics = LocalHaptics.current
    SingleChoiceSegmentedButtonRow(Modifier.fillMaxWidth()) {
        listOf(false to R.string.photo_original, true to R.string.photo_attention).forEachIndexed { i, (on, label) ->
            SegmentedButton(vm.showHeatmap == on, { haptics.select(); vm.showHeatmap = on }, SegmentedButtonDefaults.itemShape(i, 2), Modifier.heightIn(min = 48.dp)) {
                Text(stringResource(label))
            }
        }
    }
}

@Composable
private fun HeatLegend(color: Color) = Row(Modifier.fillMaxWidth(), Arrangement.spacedBy(8.dp), Alignment.CenterVertically) {
    Text(stringResource(R.string.heat_low), color = color, style = MaterialTheme.typography.labelMedium)
    Box(Modifier.weight(1f).height(8.dp).clip(CircleShape).background(Brush.horizontalGradient(List(9) { Color(heatColour(it / 8f)) })))
    Text(stringResource(R.string.heat_high), color = color, style = MaterialTheme.typography.labelMedium)
}

@Composable
fun ViewerScreen(vm: AppViewModel, back: () -> Unit) {
    val shown = vm.shown ?: return
    val photo = shown.photo ?: return
    val haptics = LocalHaptics.current
    var zoom by remember { mutableFloatStateOf(1f) }
    var pan by remember { mutableStateOf(Offset.Zero) }
    var area by remember { mutableStateOf(IntSize.Zero) }
    /** Zooms around [at] (a point in the photo area), so what is under the fingers stays there. */
    fun move(newZoom: Float, at: Offset, by: Offset = Offset.Zero) {
        val before = zoom
        zoom = newZoom.coerceIn(1f, 6f)
        val c = at - Offset(area.width / 2f, area.height / 2f)
        val newPan = (pan - c) * (zoom / before) + c + by
        val x = area.width * (zoom - 1) / 2
        val y = area.height * (zoom - 1) / 2
        pan = Offset(newPan.x.coerceIn(-x, x), newPan.y.coerceIn(-y, y))
    }
    val gestures = rememberTransformableState { centroid, scale, by, _ -> move(zoom * scale, centroid, by) }
    Column(Modifier.fillMaxSize().background(Color.Black).safeDrawingPadding()) {
        IconButton({ haptics.tap(); back() }, Modifier.padding(4.dp).size(56.dp)) { Icon(painterResource(R.drawable.ic_close), stringResource(R.string.close), tint = Color.White) }
        Box(
            Modifier.weight(1f).fillMaxWidth().clipToBounds().onSizeChanged { area = it }.transformable(gestures)
                .pointerInput(Unit) { detectTapGestures(onDoubleTap = { move(if (zoom > 1f) 1f else 2.5f, it) }) },
            Alignment.Center,
        ) {
            Photo(photo, shown.analysis.heatmap, vm.showHeatmap, Modifier.graphicsLayer { scaleX = zoom; scaleY = zoom; translationX = pan.x; translationY = pan.y })
        }
        if (shown.analysis.heatmap != null) androidx.compose.material3.Surface(color = MaterialTheme.colorScheme.surfaceContainerHighest, shape = MaterialTheme.shapes.large, modifier = Modifier.padding(16.dp)) {
            Column(Modifier.padding(16.dp), Arrangement.spacedBy(8.dp)) {
                PhotoToggle(vm)
                if (vm.showHeatmap) HeatLegend(MaterialTheme.colorScheme.onSurfaceVariant)
                Note(stringResource(R.string.heatmap_note))
            }
        }
    }
}
