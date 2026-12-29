package com.krishiq.edge.ui

import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.ColumnScope
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.Card
import androidx.compose.material3.CardDefaults
import androidx.compose.material3.ExperimentalMaterial3Api
import androidx.compose.material3.Icon
import androidx.compose.material3.IconButton
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Scaffold
import androidx.compose.material3.Text
import androidx.compose.material3.TopAppBar
import androidx.compose.material3.lightColorScheme
import androidx.compose.runtime.Composable
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.res.painterResource
import androidx.compose.ui.res.stringResource
import androidx.compose.ui.semantics.heading
import androidx.compose.ui.semantics.semantics
import androidx.compose.ui.unit.dp
import com.krishiq.edge.R
import com.krishiq.edge.inference.ModelProblem
import com.krishiq.edge.inference.QualityIssue
import com.krishiq.edge.inference.Status

// Same palette as the web app (frontend/src/styles/index.css). Light only: it is read in sunlight.
private val Palette = lightColorScheme(
    primary = Color(0xFF1D4528), onPrimary = Color.White,
    primaryContainer = Color(0xFFE3EEE1), onPrimaryContainer = Color(0xFF14321D),
    secondary = Color(0xFF285C35), onSecondary = Color.White,
    secondaryContainer = Color(0xFFE3EEE1), onSecondaryContainer = Color(0xFF14321D),
    tertiaryContainer = Color(0xFFFBF0D9), onTertiaryContainer = Color(0xFF6B4506),
    error = Color(0xFF9A2F22), errorContainer = Color(0xFFF9E4DF), onErrorContainer = Color(0xFF7A2015),
    background = Color(0xFFF6F5EF), onBackground = Color(0xFF1B1F19),
    surface = Color(0xFFF6F5EF), onSurface = Color(0xFF1B1F19), onSurfaceVariant = Color(0xFF4A5145),
    surfaceContainerHighest = Color.White, outline = Color(0xFF6B7265), outlineVariant = Color(0xFFE2E0D6),
)

@Composable
fun KrishiqTheme(content: @Composable () -> Unit) = MaterialTheme(colorScheme = Palette, content = content)

@OptIn(ExperimentalMaterial3Api::class)
@Composable
fun Page(title: String, onBack: (() -> Unit)?, scroll: Boolean = true, content: @Composable ColumnScope.() -> Unit) {
    Scaffold(topBar = {
        TopAppBar(title = { Text(title, Modifier.semantics { heading() }) }, navigationIcon = {
            if (onBack != null) IconButton(onClick = onBack) { Icon(painterResource(R.drawable.ic_back), stringResource(R.string.back)) }
        })
    }) { inner ->
        val base = Modifier.fillMaxSize().padding(inner)
        Column(
            (if (scroll) base.verticalScroll(rememberScrollState()) else base).padding(horizontal = 20.dp).padding(bottom = 24.dp),
            verticalArrangement = Arrangement.spacedBy(16.dp),
            content = content,
        )
    }
}

@Composable
fun Section(title: String, container: Color = MaterialTheme.colorScheme.surfaceContainerHighest, content: @Composable ColumnScope.() -> Unit) {
    Card(Modifier.fillMaxWidth(), colors = CardDefaults.cardColors(containerColor = container)) {
        Column(Modifier.padding(16.dp), verticalArrangement = Arrangement.spacedBy(8.dp)) {
            Text(title, Modifier.semantics { heading() }, style = MaterialTheme.typography.titleMedium)
            content()
        }
    }
}

fun Status.title() = when (this) {
    Status.RELIABLE -> R.string.status_reliable
    Status.UNCERTAIN -> R.string.status_uncertain
    Status.UNSUPPORTED -> R.string.status_unsupported
    Status.INVALID_IMAGE -> R.string.status_invalid_image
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
