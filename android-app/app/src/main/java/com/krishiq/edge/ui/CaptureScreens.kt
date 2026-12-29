package com.krishiq.edge.ui

import android.Manifest
import android.app.Activity
import android.content.Intent
import android.content.pm.PackageManager
import android.net.Uri
import android.provider.Settings
import androidx.activity.compose.rememberLauncherForActivityResult
import androidx.activity.result.PickVisualMediaRequest
import androidx.activity.result.contract.ActivityResultContracts
import androidx.camera.core.ImageCapture
import androidx.camera.core.ImageCaptureException
import androidx.camera.view.LifecycleCameraController
import androidx.camera.view.PreviewView
import androidx.compose.foundation.Image
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.heightIn
import androidx.compose.material3.Button
import androidx.compose.material3.CircularProgressIndicator
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.OutlinedButton
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.DisposableEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.saveable.rememberSaveable
import androidx.compose.runtime.setValue
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.asImageBitmap
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.res.stringResource
import androidx.compose.ui.unit.dp
import androidx.compose.ui.viewinterop.AndroidView
import androidx.core.app.ActivityCompat
import androidx.core.content.ContextCompat
import androidx.lifecycle.compose.LocalLifecycleOwner
import com.krishiq.edge.AppViewModel
import com.krishiq.edge.ModelState
import com.krishiq.edge.PhotoState
import com.krishiq.edge.R
import java.io.File

@Composable
fun HomeScreen(vm: AppViewModel, go: (String) -> Unit) {
    val picker = rememberLauncherForActivityResult(ActivityResultContracts.PickVisualMedia()) { uri ->
        if (uri != null) { vm.open(uri); go("preview") }
    }
    Page(stringResource(R.string.app_name), onBack = null) {
        Text(stringResource(R.string.tagline), style = MaterialTheme.typography.headlineSmall)
        val ready = vm.model is ModelState.Ready
        Button({ go("camera") }, Modifier.fillMaxWidth().heightIn(min = 64.dp), enabled = ready) {
            Text(stringResource(R.string.scan_leaf), style = MaterialTheme.typography.titleMedium)
        }
        OutlinedButton({ picker.launch(PickVisualMediaRequest(ActivityResultContracts.PickVisualMedia.ImageOnly)) },
            Modifier.fillMaxWidth().heightIn(min = 56.dp), enabled = ready) { Text(stringResource(R.string.upload_image)) }
        Text(stringResource(R.string.photo_tip), color = MaterialTheme.colorScheme.onSurfaceVariant)
        when (val m = vm.model) {
            ModelState.Loading -> Section(stringResource(R.string.model_loading)) { CircularProgressIndicator() }
            is ModelState.Ready -> Section(stringResource(R.string.model_ready), MaterialTheme.colorScheme.primaryContainer) {
                Text(stringResource(R.string.offline_ready))
            }
            is ModelState.Failed -> Section(stringResource(R.string.model_failed), MaterialTheme.colorScheme.errorContainer) {
                Text(stringResource(m.problem.text()))
                Button(vm::loadModel) { Text(stringResource(R.string.retry)) }
            }
        }
        for ((route, label) in listOf("history" to R.string.history, "diseases" to R.string.diseases, "model" to R.string.model_info, "settings" to R.string.settings)) {
            OutlinedButton({ go(route) }, Modifier.fillMaxWidth().heightIn(min = 48.dp)) { Text(stringResource(label)) }
        }
    }
}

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

    Page(stringResource(R.string.camera_title), back, scroll = false) {
        if (!granted) {
            Text(stringResource(R.string.camera_permission))
            if (blocked) {
                Button({ settings.launch(Intent(Settings.ACTION_APPLICATION_DETAILS_SETTINGS, Uri.fromParts("package", context.packageName, null))) }) {
                    Text(stringResource(R.string.camera_open_settings))
                }
            } else {
                Button({ ask.launch(Manifest.permission.CAMERA) }) { Text(stringResource(R.string.camera_allow)) }
            }
            return@Page
        }
        val owner = LocalLifecycleOwner.current
        val controller = remember { LifecycleCameraController(context) }
        var taking by remember { mutableStateOf(false) }
        var error by remember { mutableStateOf<Int?>(null) }
        DisposableEffect(owner) {
            controller.initializationFuture.addListener({
                try {
                    controller.initializationFuture.get()
                    controller.bindToLifecycle(owner)
                    if (!controller.hasCamera(controller.cameraSelector)) error = R.string.camera_none
                } catch (e: Exception) {
                    android.util.Log.e("KRISHIQ", "camera unavailable", e)
                    error = R.string.camera_none
                }
            }, ContextCompat.getMainExecutor(context))
            onDispose { controller.unbind() }
        }
        AndroidView({ PreviewView(it).apply { this.controller = controller } }, Modifier.weight(1f).fillMaxWidth())
        error?.let { Text(stringResource(it), color = MaterialTheme.colorScheme.error) }
        Button({
            taking = true
            error = null
            val file = File.createTempFile("capture", ".jpg", context.cacheDir)
            controller.takePicture(ImageCapture.OutputFileOptions.Builder(file).build(), ContextCompat.getMainExecutor(context),
                object : ImageCapture.OnImageSavedCallback {
                    override fun onImageSaved(output: ImageCapture.OutputFileResults) = onPhoto(Uri.fromFile(file), file)
                    override fun onError(e: ImageCaptureException) {
                        file.delete()
                        taking = false
                        error = R.string.camera_failed
                    }
                })
        }, Modifier.fillMaxWidth().heightIn(min = 64.dp), enabled = !taking && error != R.string.camera_none) {
            Text(stringResource(R.string.capture), style = MaterialTheme.typography.titleMedium)
        }
    }
}

@Composable
fun PreviewScreen(vm: AppViewModel, back: () -> Unit, onResult: () -> Unit) {
    Page(stringResource(R.string.preview_title), back) {
        when (val p = vm.photo) {
            PhotoState.None -> Unit
            PhotoState.Opening -> { CircularProgressIndicator(); Text(stringResource(R.string.preview_opening)) }
            PhotoState.Unreadable -> Section(stringResource(R.string.status_invalid_image), MaterialTheme.colorScheme.errorContainer) {
                Text(stringResource(R.string.issue_unreadable))
            }
            is PhotoState.Ready -> {
                val image = remember(p.bitmap) { p.bitmap.asImageBitmap() }
                Image(image, stringResource(R.string.leaf_photo), Modifier.fillMaxWidth().heightIn(max = 420.dp))
                if (p.issues.isEmpty()) {
                    Text(stringResource(R.string.preview_ok))
                } else {
                    Section(stringResource(R.string.status_invalid_image), MaterialTheme.colorScheme.tertiaryContainer) {
                        p.issues.forEach { Text(stringResource(it.text())) }
                    }
                }
                if (vm.analysisFailed) Text(stringResource(R.string.analysis_failed), color = MaterialTheme.colorScheme.error)
                if (p.issues.isEmpty()) Button({ vm.analyse(onResult) }, Modifier.fillMaxWidth().heightIn(min = 56.dp), enabled = !vm.busy) {
                    Text(stringResource(if (vm.busy) R.string.analysing else R.string.analyse))
                }
            }
        }
        OutlinedButton(back, Modifier.fillMaxWidth().heightIn(min = 48.dp), enabled = !vm.busy) { Text(stringResource(R.string.retake)) }
    }
}
