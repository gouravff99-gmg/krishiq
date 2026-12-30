package com.krishiq.edge.ui

import android.provider.Settings
import android.view.View
import androidx.compose.animation.AnimatedVisibility
import androidx.compose.animation.core.CubicBezierEasing
import androidx.compose.animation.core.FiniteAnimationSpec
import androidx.compose.animation.core.animateFloatAsState
import androidx.compose.animation.core.snap
import androidx.compose.animation.core.tween
import androidx.compose.animation.expandVertically
import androidx.compose.animation.fadeIn
import androidx.compose.animation.fadeOut
import androidx.compose.animation.shrinkVertically
import androidx.compose.foundation.clickable
import androidx.compose.foundation.interaction.InteractionSource
import androidx.compose.foundation.interaction.MutableInteractionSource
import androidx.compose.foundation.interaction.collectIsPressedAsState
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.ColumnScope
import androidx.compose.foundation.layout.FlowRow
import androidx.compose.foundation.layout.PaddingValues
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.RowScope
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.heightIn
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.layout.widthIn
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.selection.toggleable
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.AlertDialog
import androidx.compose.material3.Button
import androidx.compose.material3.ButtonColors
import androidx.compose.material3.ButtonDefaults
import androidx.compose.material3.Card
import androidx.compose.material3.CardDefaults
import androidx.compose.material3.CircularProgressIndicator
import androidx.compose.material3.ExperimentalMaterial3Api
import androidx.compose.material3.Icon
import androidx.compose.material3.IconButton
import androidx.compose.material3.LocalContentColor
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.OutlinedButton
import androidx.compose.material3.Scaffold
import androidx.compose.material3.Shapes
import androidx.compose.material3.Switch
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.material3.TopAppBar
import androidx.compose.material3.Typography
import androidx.compose.material3.darkColorScheme
import androidx.compose.material3.lightColorScheme
import androidx.compose.runtime.Composable
import androidx.compose.runtime.CompositionLocalProvider
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.saveable.rememberSaveable
import androidx.compose.runtime.setValue
import androidx.compose.runtime.staticCompositionLocalOf
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.graphicsLayer
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.platform.LocalView
import androidx.compose.ui.res.painterResource
import androidx.compose.ui.res.stringResource
import androidx.compose.ui.semantics.Role
import androidx.compose.ui.semantics.heading
import androidx.compose.ui.semantics.semantics
import androidx.compose.ui.semantics.stateDescription
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.core.view.HapticFeedbackConstantsCompat
import androidx.core.view.ViewCompat
import com.krishiq.edge.R
import com.krishiq.edge.inference.ModelProblem
import com.krishiq.edge.inference.QualityIssue
import com.krishiq.edge.inference.Status

// ---- Design tokens: colour, type, shape. Light palette = web app (frontend/src/styles/index.css).

private val Light = lightColorScheme(
    primary = Color(0xFF1D4528), onPrimary = Color.White,
    primaryContainer = Color(0xFFE3EEE1), onPrimaryContainer = Color(0xFF14321D),
    secondary = Color(0xFF285C35), onSecondary = Color.White,
    secondaryContainer = Color(0xFFD5E6D2), onSecondaryContainer = Color(0xFF14321D),
    tertiary = Color(0xFF8A5A08), onTertiary = Color.White,
    tertiaryContainer = Color(0xFFFBF0D9), onTertiaryContainer = Color(0xFF6B4506),
    error = Color(0xFF9A2F22), errorContainer = Color(0xFFF9E4DF), onErrorContainer = Color(0xFF7A2015),
    background = Color(0xFFF6F5EF), onBackground = Color(0xFF1B1F19),
    surface = Color(0xFFF6F5EF), onSurface = Color(0xFF1B1F19),
    surfaceVariant = Color(0xFFE8E7DD), onSurfaceVariant = Color(0xFF4A5145),
    surfaceContainer = Color(0xFFEEEDE4), surfaceContainerHigh = Color.White, surfaceContainerHighest = Color.White,
    outline = Color(0xFF6B7265), outlineVariant = Color(0xFFDDDBD0),
)

private val Dark = darkColorScheme(
    primary = Color(0xFFA6D0A2), onPrimary = Color(0xFF0F2E18),
    primaryContainer = Color(0xFF1F3F28), onPrimaryContainer = Color(0xFFD3E9CF),
    secondary = Color(0xFFA6D0A2), onSecondary = Color(0xFF0F2E18),
    secondaryContainer = Color(0xFF2B4A32), onSecondaryContainer = Color(0xFFD3E9CF),
    tertiary = Color(0xFFE9BF6B), onTertiary = Color(0xFF3B2700),
    tertiaryContainer = Color(0xFF45330F), onTertiaryContainer = Color(0xFFFBE3B4),
    error = Color(0xFFFFB4A6), onError = Color(0xFF5A1D15), errorContainer = Color(0xFF5A1D15), onErrorContainer = Color(0xFFFFDAD3),
    background = Color(0xFF11140F), onBackground = Color(0xFFE4E6DD),
    surface = Color(0xFF11140F), onSurface = Color(0xFFE4E6DD),
    surfaceVariant = Color(0xFF2C312A), onSurfaceVariant = Color(0xFFBCC3B4),
    surfaceContainer = Color(0xFF191D17), surfaceContainerHigh = Color(0xFF20251D), surfaceContainerHighest = Color(0xFF20251D),
    outline = Color(0xFF8B9384), outlineVariant = Color(0xFF3A4036),
)

private val Type = Typography().run {
    copy(
        headlineMedium = headlineMedium.copy(fontWeight = FontWeight.SemiBold),
        headlineSmall = headlineSmall.copy(fontWeight = FontWeight.SemiBold),
        titleLarge = titleLarge.copy(fontWeight = FontWeight.SemiBold),
        titleMedium = titleMedium.copy(fontWeight = FontWeight.SemiBold),
    )
}

private val Corners = Shapes(small = RoundedCornerShape(10.dp), medium = RoundedCornerShape(16.dp), large = RoundedCornerShape(24.dp))

@Composable
fun KrishiqTheme(dark: Boolean, haptics: Boolean, reducedMotion: Boolean, content: @Composable () -> Unit) {
    val view = LocalView.current
    val resolver = LocalContext.current.contentResolver
    val systemCalm = remember { Settings.Global.getFloat(resolver, Settings.Global.ANIMATOR_DURATION_SCALE, 1f) == 0f }
    CompositionLocalProvider(LocalHaptics provides remember(view, haptics) { Haptics(view, haptics) }, LocalCalm provides (reducedMotion || systemCalm)) {
        MaterialTheme(colorScheme = if (dark) Dark else Light, typography = Type, shapes = Corners, content = content)
    }
}

// ---- Haptics: one short pulse per event, never repeated. The phone's own touch-feedback setting still applies.

class Haptics(private val view: View, private val on: Boolean) {
    // ViewCompat picks a substitute on Android 9 and 10, which lack CONFIRM and REJECT
    private fun play(kind: Int) { if (on) ViewCompat.performHapticFeedback(view, kind) }

    fun tap() = play(HapticFeedbackConstantsCompat.CONTEXT_CLICK)
    fun select() = play(HapticFeedbackConstantsCompat.SEGMENT_TICK)
    fun toggle(on: Boolean) = play(if (on) HapticFeedbackConstantsCompat.TOGGLE_ON else HapticFeedbackConstantsCompat.TOGGLE_OFF)
    fun success() = play(HapticFeedbackConstantsCompat.CONFIRM)
    fun caution() = play(HapticFeedbackConstantsCompat.LONG_PRESS)
    fun error() = play(HapticFeedbackConstantsCompat.REJECT)

    fun result(status: Status) = when (status) {
        Status.RELIABLE -> success()
        Status.UNCERTAIN, Status.UNSUPPORTED -> caution()
        Status.INVALID_IMAGE -> error()
    }
}

val LocalHaptics = staticCompositionLocalOf<Haptics> { error("KrishiqTheme missing") }

// ---- Motion

/** True when the user (or Android's "Remove animations") asked for less motion. */
val LocalCalm = staticCompositionLocalOf { false }

val EaseOut = CubicBezierEasing(0.16f, 1f, 0.3f, 1f)

@Composable
fun <T> motion(ms: Int): FiniteAnimationSpec<T> = if (LocalCalm.current) snap() else tween(ms, easing = EaseOut)

@Composable
fun Modifier.pressScale(source: InteractionSource): Modifier {
    val pressed by source.collectIsPressedAsState()
    val scale = animateFloatAsState(if (pressed && !LocalCalm.current) 0.97f else 1f, motion(120), label = "press")
    return graphicsLayer { scaleX = scale.value; scaleY = scale.value }
}

// ---- Components

@OptIn(ExperimentalMaterial3Api::class)
@Composable
fun Page(
    title: String,
    onBack: (() -> Unit)?,
    scroll: Boolean = true,
    actions: @Composable RowScope.() -> Unit = {},
    content: @Composable ColumnScope.() -> Unit,
) {
    val haptics = LocalHaptics.current
    Scaffold(topBar = {
        TopAppBar(title = { Text(title, Modifier.semantics { heading() }) }, actions = actions, navigationIcon = {
            if (onBack != null) IconButton({ haptics.tap(); onBack() }) { Icon(painterResource(R.drawable.ic_back), stringResource(R.string.back)) }
        })
    }) { inner ->
        val base = Modifier.fillMaxSize().padding(inner)
        Box(if (scroll) base.verticalScroll(rememberScrollState()) else base, Alignment.TopCenter) {
            Column(
                Modifier.widthIn(max = 640.dp).fillMaxWidth().padding(horizontal = 20.dp).padding(top = 4.dp, bottom = if (scroll) 28.dp else 0.dp),
                verticalArrangement = Arrangement.spacedBy(16.dp),
                content = content,
            )
        }
    }
}

@Composable
fun Section(
    title: String,
    modifier: Modifier = Modifier,
    container: Color = MaterialTheme.colorScheme.surfaceContainerHighest,
    icon: Int? = null,
    content: @Composable ColumnScope.() -> Unit,
) {
    Card(modifier.fillMaxWidth(), colors = CardDefaults.cardColors(containerColor = container)) {
        Column(Modifier.padding(16.dp), verticalArrangement = Arrangement.spacedBy(8.dp)) {
            Row(horizontalArrangement = Arrangement.spacedBy(8.dp), verticalAlignment = Alignment.CenterVertically) {
                if (icon != null) Icon(painterResource(icon), null)
                Text(title, Modifier.semantics { heading() }, style = MaterialTheme.typography.titleMedium)
            }
            content()
        }
    }
}

@Composable
fun Expandable(title: String, modifier: Modifier = Modifier, startOpen: Boolean = false, content: @Composable ColumnScope.() -> Unit) {
    var open by rememberSaveable { mutableStateOf(startOpen) }
    val haptics = LocalHaptics.current
    val turn = animateFloatAsState(if (open) 180f else 0f, motion(200), label = "chevron")
    val state = stringResource(if (open) R.string.expanded else R.string.collapsed)
    Card(modifier.fillMaxWidth(), colors = CardDefaults.cardColors(containerColor = MaterialTheme.colorScheme.surfaceContainerHighest)) {
        Row(
            Modifier.fillMaxWidth().clickable(role = Role.Button) { haptics.tap(); open = !open }.semantics { stateDescription = state }
                .heightIn(min = 56.dp).padding(horizontal = 16.dp, vertical = 8.dp),
            verticalAlignment = Alignment.CenterVertically,
        ) {
            Text(title, Modifier.weight(1f), style = MaterialTheme.typography.titleMedium)
            Icon(painterResource(R.drawable.ic_chevron_down), null, Modifier.graphicsLayer { rotationZ = turn.value })
        }
        AnimatedVisibility(open, enter = fadeIn(motion(200)) + expandVertically(motion(250)), exit = fadeOut(motion(100)) + shrinkVertically(motion(200))) {
            Column(Modifier.padding(start = 16.dp, end = 16.dp, bottom = 16.dp), Arrangement.spacedBy(8.dp), content = content)
        }
    }
}

@Composable
fun ActionButton(
    text: String,
    onClick: () -> Unit,
    modifier: Modifier = Modifier,
    icon: Int? = null,
    filled: Boolean = true,
    enabled: Boolean = true,
    busy: Boolean = false,
    colors: ButtonColors = if (filled) ButtonDefaults.buttonColors() else ButtonDefaults.outlinedButtonColors(),
) {
    val haptics = LocalHaptics.current
    val source = remember { MutableInteractionSource() }
    val click = { haptics.tap(); onClick() }
    val shape = MaterialTheme.shapes.medium
    val size = modifier.fillMaxWidth().heightIn(min = 56.dp).pressScale(source)
    val padding = PaddingValues(horizontal = 20.dp, vertical = 12.dp)
    val content: @Composable RowScope.() -> Unit = {
        if (busy) CircularProgressIndicator(Modifier.size(22.dp), LocalContentColor.current, strokeWidth = 2.5.dp)
        else if (icon != null) Icon(painterResource(icon), null, Modifier.size(22.dp))
        if (busy || icon != null) Spacer(Modifier.width(10.dp))
        Text(text, style = MaterialTheme.typography.titleMedium)
    }
    if (filled) Button(click, size, enabled && !busy, shape, colors, contentPadding = padding, interactionSource = source, content = content)
    else OutlinedButton(click, size, enabled && !busy, shape, colors, contentPadding = padding, interactionSource = source, content = content)
}

/** A row that opens another screen. */
@Composable
fun LinkRow(title: String, onClick: () -> Unit, note: String? = null, icon: Int? = null) {
    val haptics = LocalHaptics.current
    Row(
        Modifier.fillMaxWidth().clickable(role = Role.Button) { haptics.tap(); onClick() }.heightIn(min = 56.dp).padding(vertical = 8.dp),
        Arrangement.spacedBy(12.dp), Alignment.CenterVertically,
    ) {
        if (icon != null) Icon(painterResource(icon), null, tint = MaterialTheme.colorScheme.primary)
        Column(Modifier.weight(1f)) {
            Text(title)
            if (note != null) Note(note)
        }
        Icon(painterResource(R.drawable.ic_chevron_right), null, tint = MaterialTheme.colorScheme.onSurfaceVariant)
    }
}

@Composable
fun SwitchRow(title: String, note: String, on: Boolean, change: (Boolean) -> Unit) {
    val haptics = LocalHaptics.current
    Row(
        Modifier.fillMaxWidth().toggleable(on, role = Role.Switch) { haptics.toggle(it); change(it) }.heightIn(min = 56.dp).padding(vertical = 8.dp),
        Arrangement.spacedBy(12.dp), Alignment.CenterVertically,
    ) {
        Column(Modifier.weight(1f)) {
            Text(title)
            Note(note)
        }
        Switch(on, onCheckedChange = null)
    }
}

@Composable
fun ValueRow(label: String, value: String) = FlowRow(Modifier.fillMaxWidth(), Arrangement.SpaceBetween) { // a long value moves below its label
    Text(label, Modifier.padding(end = 12.dp))
    Text(value, fontWeight = FontWeight.SemiBold)
}

@Composable
fun Note(text: String, modifier: Modifier = Modifier, color: Color = MaterialTheme.colorScheme.onSurfaceVariant) =
    Text(text, modifier, color, style = MaterialTheme.typography.bodyMedium)

@Composable
fun ConfirmDelete(text: String, onDismiss: () -> Unit, onDelete: () -> Unit) {
    val haptics = LocalHaptics.current
    AlertDialog(
        onDismissRequest = onDismiss,
        text = { Text(text, style = MaterialTheme.typography.bodyLarge) },
        confirmButton = { TextButton({ haptics.success(); onDelete() }) { Text(stringResource(R.string.delete), color = MaterialTheme.colorScheme.error) } },
        dismissButton = { TextButton({ haptics.tap(); onDismiss() }) { Text(stringResource(R.string.cancel)) } },
    )
}

// ---- Words and looks for engine values

fun Status.title() = when (this) {
    Status.RELIABLE -> R.string.status_reliable
    Status.UNCERTAIN -> R.string.status_uncertain
    Status.UNSUPPORTED -> R.string.status_unsupported
    Status.INVALID_IMAGE -> R.string.status_invalid_image
}

/** Every state has its own icon and words, so it never depends on colour alone. */
fun Status.icon() = when (this) {
    Status.RELIABLE -> R.drawable.ic_check
    Status.UNCERTAIN -> R.drawable.ic_question
    Status.UNSUPPORTED -> R.drawable.ic_not_found
    Status.INVALID_IMAGE -> R.drawable.ic_alert
}

@Composable
fun Status.container() = with(MaterialTheme.colorScheme) {
    when (this@container) {
        Status.RELIABLE -> primaryContainer
        Status.UNCERTAIN -> tertiaryContainer
        Status.UNSUPPORTED -> surfaceVariant
        Status.INVALID_IMAGE -> errorContainer
    }
}

fun QualityIssue.text() = when (this) {
    QualityIssue.TOO_SMALL -> R.string.issue_too_small
    QualityIssue.BLURRY -> R.string.issue_blurry
    QualityIssue.TOO_DARK -> R.string.issue_too_dark
    QualityIssue.TOO_BRIGHT -> R.string.issue_too_bright
    QualityIssue.UNREADABLE -> R.string.issue_unreadable
}

fun ModelProblem.text() = when (this) {
    ModelProblem.MISSING_FILES -> R.string.problem_missing_files
    ModelProblem.INVALID_FILES -> R.string.problem_invalid_files
    ModelProblem.UNSUPPORTED_OPERATORS -> R.string.problem_unsupported_operators
    ModelProblem.INCOMPATIBLE_VERSION -> R.string.problem_incompatible_version
    ModelProblem.OUT_OF_MEMORY -> R.string.problem_out_of_memory
    ModelProblem.RUNTIME_FAILED -> R.string.problem_runtime_failed
}
