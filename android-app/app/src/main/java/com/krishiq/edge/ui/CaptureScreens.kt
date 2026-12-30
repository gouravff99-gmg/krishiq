package com.krishiq.edge.ui

import android.Manifest
import android.app.Activity
import android.content.Intent
import android.content.pm.PackageManager
import android.content.res.Configuration
import android.net.Uri
import android.provider.Settings
import androidx.activity.compose.rememberLauncherForActivityResult
import androidx.activity.result.PickVisualMediaRequest
import androidx.activity.result.contract.ActivityResultContracts
import androidx.camera.core.CameraSelector
import androidx.camera.core.ImageCapture
import androidx.camera.core.ImageCaptureException
import androidx.camera.view.CameraController
import androidx.camera.view.LifecycleCameraController
import androidx.camera.view.PreviewView
import androidx.camera.view.TapToFocusInfo
import androidx.compose.animation.core.Animatable
import androidx.compose.animation.core.FastOutSlowInEasing
import androidx.compose.animation.core.RepeatMode
import androidx.compose.animation.core.animateFloat
import androidx.compose.animation.core.infiniteRepeatable
import androidx.compose.animation.core.rememberInfiniteTransition
import androidx.compose.animation.core.tween
import androidx.compose.foundation.Canvas
import androidx.compose.foundation.Image
import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.clickable
import androidx.compose.foundation.interaction.MutableInteractionSource
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.BoxScope
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.aspectRatio
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.heightIn
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.safeDrawingPadding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.material3.CircularProgressIndicator
import androidx.compose.material3.Icon
import androidx.compose.material3.IconButton
import androidx.compose.material3.LinearProgressIndicator
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.DisposableEffect
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.rememberCoroutineScope
import androidx.compose.runtime.saveable.rememberSaveable
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.draw.drawBehind
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.geometry.Size
import androidx.compose.ui.graphics.Brush
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.StrokeCap
import androidx.compose.ui.graphics.asImageBitmap
import androidx.compose.ui.graphics.drawscope.Stroke
import androidx.compose.ui.layout.ContentScale
import androidx.compose.ui.platform.LocalConfiguration
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.res.painterResource
import androidx.compose.ui.res.stringResource
import androidx.compose.ui.semantics.Role
import androidx.compose.ui.semantics.contentDescription
import androidx.compose.ui.semantics.semantics
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.unit.dp
import androidx.compose.ui.viewinterop.AndroidView
import androidx.core.app.ActivityCompat
import androidx.core.content.ContextCompat
import androidx.lifecycle.compose.LocalLifecycleOwner
import com.krishiq.edge.AppViewModel
import com.krishiq.edge.ModelState
import com.krishiq.edge.PhotoState
import com.krishiq.edge.R
import kotlinx.coroutines.launch
import java.io.File

@Composable
fun CameraScreen(back: () -> Unit, onPhoto: (Uri, File) -> Unit) {
    val context = LocalContext.current
    fun allowed() = ContextCompat.checkSelfPermission(context, Manifest.permission.CAMERA) == PackageManager.PERMISSION_GRANTED
    var granted by remember { mutableStateOf(allowed()) }
    var blocked by rememberSaveable { mutableStateOf(false) }
    val ask = rememberLauncherForActivityResult(ActivityResultContracts.RequestPermission()) { ok ->
        granted = ok
        // refused and Android will not ask again: only the phone's settings can change it
        blocked = !ok && !ActivityCompat.shouldShowRequestPermissionRationale(context as Activity, Manifest.permission.CAMERA)
    }
    val settings = rememberLauncherForActivityResult(ActivityResultContracts.StartActivityForResult()) { granted = allowed() }

    if (granted) return Viewfinder(back, onPhoto)
    Page(stringResource(R.string.camera_title), back) {
        Icon(painterResource(R.drawable.ic_camera), null, Modifier.size(56.dp), tint = MaterialTheme.colorScheme.primary)
        Text(stringResource(R.string.camera_permission), style = MaterialTheme.typography.bodyLarge)
        if (blocked) {
            Text(stringResource(R.string.camera_blocked))
            ActionButton(stringResource(R.string.camera_open_settings), {
                settings.launch(Intent(Settings.ACTION_APPLICATION_DETAILS_SETTINGS, Uri.fromParts("package", context.packageName, null)))
            })
        } else {
            ActionButton(stringResource(R.string.camera_allow), { ask.launch(Manifest.permission.CAMERA) })
        }
    }
}

@Composable
private fun Viewfinder(back: () -> Unit, onPhoto: (Uri, File) -> Unit) {
    val context = LocalContext.current
    val owner = LocalLifecycleOwner.current
    val haptics = LocalHaptics.current
    val calm = LocalCalm.current
    val scope = rememberCoroutineScope()
    val controller = remember { LifecycleCameraController(context) }
    var bound by remember { mutableStateOf(false) }
    var taking by remember { mutableStateOf(false) }
    var error by remember { mutableStateOf<Int?>(null) }
    var front by rememberSaveable { mutableStateOf(false) }
    var flash by rememberSaveable { mutableStateOf(ImageCapture.FLASH_MODE_OFF) }
    var hasFlash by remember { mutableStateOf(false) }
    var canFlip by remember { mutableStateOf(false) }
    var focus by remember { mutableStateOf<TapToFocusInfo?>(null) }
    val shutter = remember { Animatable(0f) }

    DisposableEffect(owner) {
        controller.initializationFuture.addListener({
            try {
                controller.initializationFuture.get()
                controller.bindToLifecycle(owner)
                val hasBack = controller.hasCamera(CameraSelector.DEFAULT_BACK_CAMERA)
                val hasFront = controller.hasCamera(CameraSelector.DEFAULT_FRONT_CAMERA)
                canFlip = hasBack && hasFront
                if (!hasBack && hasFront) front = true
                if (hasBack || hasFront) bound = true else error = R.string.camera_none
            } catch (e: Exception) {
                android.util.Log.e("KRISHIQ", "camera unavailable", e)
                error = R.string.camera_none
            }
        }, ContextCompat.getMainExecutor(context))
        controller.tapToFocusInfoState.observe(owner) {
            if (it.focusState == CameraController.TAP_TO_FOCUS_FOCUSED) haptics.select()
            focus = it
        }
        onDispose { controller.unbind() }
    }
    LaunchedEffect(bound, front, flash) {
        if (!bound) return@LaunchedEffect
        controller.cameraSelector = if (front) CameraSelector.DEFAULT_FRONT_CAMERA else CameraSelector.DEFAULT_BACK_CAMERA
        hasFlash = controller.cameraInfo?.hasFlashUnit() == true
        controller.imageCaptureFlashMode = if (hasFlash) flash else ImageCapture.FLASH_MODE_OFF
    }

    fun take() {
        taking = true
        error = null
        haptics.success()
        if (!calm) scope.launch { shutter.snapTo(.8f); shutter.animateTo(0f, tween(220)) }
        val file = File.createTempFile("capture", ".jpg", context.cacheDir)
        controller.takePicture(ImageCapture.OutputFileOptions.Builder(file).build(), ContextCompat.getMainExecutor(context),
            object : ImageCapture.OnImageSavedCallback {
                override fun onImageSaved(output: ImageCapture.OutputFileResults) = onPhoto(Uri.fromFile(file), file)
                override fun onError(e: ImageCaptureException) {
                    file.delete()
                    haptics.error()
                    taking = false
                    error = R.string.camera_failed
                }
            })
    }

    val finder: @Composable (Modifier) -> Unit = { modifier ->
        Box(modifier, Alignment.Center) {
            Box(Modifier.aspectRatio(if (LocalConfiguration.current.orientation == Configuration.ORIENTATION_LANDSCAPE) 4f / 3 else 3f / 4)) {
                AndroidView({ PreviewView(it).apply { this.controller = controller } }, Modifier.fillMaxSize())
                FrameGuide()
                focus?.let { FocusRing(it) }
                Canvas(Modifier.fillMaxSize()) { if (shutter.value > 0f) drawRect(Color.Black, alpha = shutter.value) }
            }
        }
    }
    val buttons: @Composable () -> Unit = {
        if (hasFlash) {
            val (icon, label) = when (flash) {
                ImageCapture.FLASH_MODE_ON -> R.drawable.ic_flash_on to R.string.flash_on
                ImageCapture.FLASH_MODE_AUTO -> R.drawable.ic_flash_auto to R.string.flash_auto
                else -> R.drawable.ic_flash_off to R.string.flash_off
            }
            RoundButton(icon, stringResource(label)) {
                haptics.select()
                flash = when (flash) {
                    ImageCapture.FLASH_MODE_OFF -> ImageCapture.FLASH_MODE_AUTO
                    ImageCapture.FLASH_MODE_AUTO -> ImageCapture.FLASH_MODE_ON
                    else -> ImageCapture.FLASH_MODE_OFF
                }
            }
        } else Box(Modifier.size(56.dp))
        ShutterButton(enabled = bound && !taking, busy = taking, onClick = ::take)
        if (canFlip) RoundButton(R.drawable.ic_flip, stringResource(R.string.camera_flip)) { haptics.select(); front = !front }
        else Box(Modifier.size(56.dp))
    }
    val hint: @Composable (Modifier) -> Unit = { modifier ->
        Text(stringResource(error ?: R.string.camera_hint), modifier.padding(horizontal = 24.dp, vertical = 12.dp),
            if (error != null) Color(0xFFFFB4A6) else Color.White, textAlign = TextAlign.Center)
    }

    Box(Modifier.fillMaxSize().background(Color.Black).safeDrawingPadding()) {
        if (LocalConfiguration.current.orientation == Configuration.ORIENTATION_LANDSCAPE) {
            Row(Modifier.fillMaxSize(), verticalAlignment = Alignment.CenterVertically) {
                Column(Modifier.weight(1f).padding(start = 56.dp)) { hint(Modifier.fillMaxWidth()); finder(Modifier.weight(1f).fillMaxWidth()) }
                Column(Modifier.padding(20.dp), Arrangement.spacedBy(28.dp), Alignment.CenterHorizontally) { buttons() }
            }
        } else {
            Column(Modifier.fillMaxSize(), horizontalAlignment = Alignment.CenterHorizontally) {
                hint(Modifier.fillMaxWidth().padding(start = 40.dp, end = 40.dp).heightIn(min = 56.dp))
                finder(Modifier.weight(1f).fillMaxWidth())
                Row(Modifier.fillMaxWidth().padding(vertical = 24.dp), Arrangement.SpaceEvenly, Alignment.CenterVertically) { buttons() }
            }
        }
        RoundButton(R.drawable.ic_close, stringResource(R.string.back), Modifier.align(Alignment.TopStart).padding(4.dp)) { haptics.tap(); back() }
    }
}

@Composable
private fun RoundButton(icon: Int, label: String, modifier: Modifier = Modifier, onClick: () -> Unit) =
    IconButton(onClick, modifier.size(56.dp)) { Icon(painterResource(icon), label, tint = Color.White) }

@Composable
private fun ShutterButton(enabled: Boolean, busy: Boolean, onClick: () -> Unit) {
    val source = remember { MutableInteractionSource() }
    val label = stringResource(R.string.capture)
    Box(
        Modifier.size(80.dp).pressScale(source).border(4.dp, Color.White.copy(alpha = if (enabled) 1f else .4f), CircleShape).clip(CircleShape)
            .clickable(source, null, enabled, role = Role.Button, onClick = onClick).semantics { contentDescription = label }.padding(10.dp),
        Alignment.Center,
    ) {
        if (busy) CircularProgressIndicator(color = Color.White) else Box(Modifier.fillMaxSize().background(Color.White.copy(alpha = if (enabled) 1f else .4f), CircleShape))
    }
}

/** Corner marks that show where the leaf should be. */
@Composable
private fun BoxScope.FrameGuide() = Canvas(Modifier.matchParentSize().padding(28.dp)) {
    val arm = 28.dp.toPx()
    val pen = 3.dp.toPx()
    for (x in listOf(0f, size.width)) for (y in listOf(0f, size.height)) {
        val dx = if (x == 0f) arm else -arm
        val dy = if (y == 0f) arm else -arm
        drawLine(Color.White, Offset(x, y), Offset(x + dx, y), pen, StrokeCap.Round, alpha = .85f)
        drawLine(Color.White, Offset(x, y), Offset(x, y + dy), pen, StrokeCap.Round, alpha = .85f)
    }
}

@Composable
private fun FocusRing(info: TapToFocusInfo) {
    val point = info.tapPoint ?: return
    val done = info.focusState != CameraController.TAP_TO_FOCUS_STARTED
    val color = if (info.focusState == CameraController.TAP_TO_FOCUS_FOCUSED) Color(0xFF9FDB95) else Color.White
    val alpha = remember(point) { Animatable(1f) }
    val radius = remember(point) { Animatable(44f) }
    val calm = LocalCalm.current
    LaunchedEffect(point) { if (calm) radius.snapTo(32f) else radius.animateTo(32f, tween(250, easing = EaseOut)) }
    LaunchedEffect(point, done) { if (done) alpha.animateTo(0f, tween(300, delayMillis = 700)) }
    Canvas(Modifier.fillMaxSize()) {
        drawCircle(color, radius.value.dp.toPx(), Offset(point.x, point.y), alpha.value, Stroke(2.dp.toPx()))
    }
}

@Composable
fun PreviewScreen(vm: AppViewModel, fromCamera: Boolean, back: () -> Unit, onResult: () -> Unit) {
    val haptics = LocalHaptics.current
    val picker = rememberLauncherForActivityResult(ActivityResultContracts.PickVisualMedia()) { uri ->
        if (uri != null) { haptics.select(); vm.open(uri) }
    }
    LaunchedEffect(vm.finished) {
        if (vm.finished) {
            vm.shown?.let { haptics.result(it.analysis.status) }
            vm.resultSeen()
            onResult()
        }
    }
    val photo = vm.photo
    LaunchedEffect(photo, vm.analysisFailed) {
        if (photo is PhotoState.Unreadable || photo is PhotoState.Ready && photo.issues.isNotEmpty() || vm.analysisFailed) haptics.error()
    }

    Page(stringResource(R.string.preview_title), back) {
        when (photo) {
            PhotoState.None -> Unit
            PhotoState.Opening -> Row(Modifier.heightIn(min = 120.dp), Arrangement.spacedBy(12.dp), Alignment.CenterVertically) {
                CircularProgressIndicator()
                Text(stringResource(R.string.preview_opening))
            }
            PhotoState.Unreadable -> Section(stringResource(R.string.status_invalid_image), container = MaterialTheme.colorScheme.errorContainer, icon = R.drawable.ic_alert) {
                Text(stringResource(R.string.issue_unreadable))
            }
            is PhotoState.Ready -> {
                val image = remember(photo.bitmap) { photo.bitmap.asImageBitmap() }
                val appear = remember(photo.bitmap) { Animatable(0f) }
                val spec = motion<Float>(300)
                LaunchedEffect(photo.bitmap) { appear.animateTo(1f, spec) }
                Box(Modifier.fillMaxWidth().heightIn(max = 440.dp), Alignment.Center) {
                    Box(Modifier.aspectRatio(image.width.toFloat() / image.height).clip(MaterialTheme.shapes.medium)) {
                        Image(image, stringResource(R.string.leaf_photo), Modifier.matchParentSize(), contentScale = ContentScale.FillBounds, alpha = appear.value)
                        if (vm.busy && !LocalCalm.current) ScanLine()
                    }
                }
                if (photo.issues.isNotEmpty()) {
                    Section(stringResource(R.string.status_invalid_image), container = MaterialTheme.colorScheme.errorContainer, icon = R.drawable.ic_alert) {
                        photo.issues.forEach { Text(stringResource(it.text())) }
                    }
                } else if (vm.busy) {
                    // the model reports no progress, so none is invented
                    if (LocalCalm.current) Text(stringResource(R.string.analysing)) else {
                        LinearProgressIndicator(Modifier.fillMaxWidth())
                        Note(stringResource(R.string.analysing))
                    }
                } else {
                    Row(horizontalArrangement = Arrangement.spacedBy(8.dp), verticalAlignment = Alignment.CenterVertically) {
                        Icon(painterResource(R.drawable.ic_check), null, tint = MaterialTheme.colorScheme.primary)
                        Text(stringResource(R.string.preview_ok))
                    }
                }
                if (vm.analysisFailed) Text(stringResource(R.string.analysis_failed), color = MaterialTheme.colorScheme.error)
                if (photo.issues.isEmpty()) ActionButton(stringResource(if (vm.busy) R.string.analysing_short else R.string.use_photo), vm::analyse,
                    busy = vm.busy, enabled = vm.model is ModelState.Ready)
            }
        }
        ActionButton(
            stringResource(if (fromCamera) R.string.retake else R.string.choose_another),
            { if (fromCamera) back() else picker.launch(PickVisualMediaRequest(ActivityResultContracts.PickVisualMedia.ImageOnly)) },
            icon = if (fromCamera) R.drawable.ic_camera else R.drawable.ic_photo, filled = false, enabled = !vm.busy,
        )
    }
}

/** A band of light moving over the photo while the model works; it stands for "busy", not for progress. */
@Composable
private fun BoxScope.ScanLine() {
    val y = rememberInfiniteTransition(label = "scan").animateFloat(0f, 1f, infiniteRepeatable(tween(1100, easing = FastOutSlowInEasing), RepeatMode.Reverse), label = "y")
    Box(Modifier.matchParentSize().drawBehind {
        val band = size.height * .22f
        val top = y.value * (size.height + band) - band
        drawRect(Color.Black, alpha = .18f)
        drawRect(Brush.verticalGradient(listOf(Color.Transparent, Color(0x99BFE8B8), Color.Transparent), top, top + band), Offset(0f, top), Size(size.width, band))
    })
}
