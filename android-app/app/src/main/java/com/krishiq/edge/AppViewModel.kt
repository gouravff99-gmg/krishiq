package com.krishiq.edge

import android.app.Application
import android.graphics.Bitmap
import android.net.Uri
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.setValue
import androidx.datastore.preferences.core.booleanPreferencesKey
import androidx.datastore.preferences.core.edit
import androidx.datastore.preferences.preferencesDataStore
import androidx.lifecycle.AndroidViewModel
import androidx.lifecycle.viewModelScope
import com.krishiq.edge.data.PredictionRow
import com.krishiq.edge.data.loadDiseases
import com.krishiq.edge.data.openPhoto
import com.krishiq.edge.data.toPixels
import com.krishiq.edge.inference.Analysis
import com.krishiq.edge.inference.Classifier
import com.krishiq.edge.inference.ImageOps
import com.krishiq.edge.inference.ModelException
import com.krishiq.edge.inference.ModelProblem
import com.krishiq.edge.inference.Pixels
import com.krishiq.edge.inference.QualityIssue
import kotlinx.coroutines.CancellationException
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.Job
import kotlinx.coroutines.flow.SharingStarted
import kotlinx.coroutines.flow.first
import kotlinx.coroutines.flow.map
import kotlinx.coroutines.flow.stateIn
import kotlinx.coroutines.launch
import kotlinx.coroutines.withContext
import java.io.File
import java.io.IOException

private val Application.settings by preferencesDataStore("settings")
private val SAVE_RESULTS = booleanPreferencesKey("save_results")

sealed interface ModelState {
    data object Loading : ModelState
    data class Ready(val classifier: Classifier) : ModelState
    data class Failed(val problem: ModelProblem) : ModelState
}

sealed interface PhotoState {
    data object None : PhotoState
    data object Opening : PhotoState
    data object Unreadable : PhotoState
    data class Ready(val bitmap: Bitmap, val pixels: Pixels, val issues: List<QualityIssue>) : PhotoState
}

/** What the result screen shows; [photo] is null when the picture is gone. */
class Shown(val analysis: Analysis, val photo: Bitmap?, val row: PredictionRow?, val storageLow: Boolean = false)

class AppViewModel(app: Application) : AndroidViewModel(app) {
    private val history = (app as KrishiqApp).history
    private val worker = Dispatchers.Default.limitedParallelism(1) // the ONNX session is used by one thread at a time

    var model by mutableStateOf<ModelState>(ModelState.Loading)
        private set
    var photo by mutableStateOf<PhotoState>(PhotoState.None)
        private set
    var shown by mutableStateOf<Shown?>(null)
        private set
    var busy by mutableStateOf(false)
        private set
    var analysisFailed by mutableStateOf(false)
        private set
    private var job: Job? = null

    val diseases = loadDiseases(app)
    val rows = history.rows.stateIn(viewModelScope, SharingStarted.WhileSubscribed(5_000), emptyList())
    private val saveSetting = app.settings.data.map { it[SAVE_RESULTS] ?: true }
    val saveResults = saveSetting.stateIn(viewModelScope, SharingStarted.WhileSubscribed(5_000), true)

    init { loadModel() }

    fun loadModel() {
        model = ModelState.Loading
        viewModelScope.launch {
            model = try {
                withContext(worker) {
                    ModelState.Ready(Classifier.load { name -> getApplication<Application>().assets.open(name).use { it.readBytes() } })
                }
            } catch (e: ModelException) {
                android.util.Log.e("KRISHIQ", "model not loaded: ${e.problem}", e)
                ModelState.Failed(e.problem)
            }
        }
    }

    fun open(uri: Uri, deleteAfter: File? = null) {
        job?.cancel()
        photo = PhotoState.Opening
        analysisFailed = false
        job = viewModelScope.launch {
            photo = try {
                withContext(Dispatchers.Default) {
                    val bitmap = openPhoto(getApplication<Application>().contentResolver, uri)
                    val pixels = bitmap.toPixels()
                    val rules = (model as? ModelState.Ready)?.classifier?.bundle?.quality
                    PhotoState.Ready(bitmap, pixels, rules?.let { ImageOps.quality(pixels, it).issues }.orEmpty())
                }
            } catch (e: IOException) {
                PhotoState.Unreadable
            } catch (e: SecurityException) {
                PhotoState.Unreadable
            } catch (e: OutOfMemoryError) {
                PhotoState.Unreadable
            } finally {
                deleteAfter?.delete()
            }
        }
    }

    fun analyse(onDone: () -> Unit) {
        val ready = photo as? PhotoState.Ready ?: return
        val classifier = (model as? ModelState.Ready)?.classifier ?: return
        if (busy) return
        busy = true
        analysisFailed = false
        viewModelScope.launch {
            try {
                val analysis = withContext(worker) { classifier.analyse(ready.pixels) }
                var row: PredictionRow? = null
                var storageLow = false
                if (saveSetting.first()) {
                    try {
                        row = withContext(Dispatchers.IO) { history.save(analysis, ready.bitmap, classifier.bundle.modelVersion) }
                    } catch (e: IOException) {
                        storageLow = true
                    } catch (e: android.database.sqlite.SQLiteException) {
                        storageLow = true
                    }
                }
                shown = Shown(analysis, ready.bitmap, row, storageLow)
                onDone()
            } catch (e: CancellationException) {
                throw e
            } catch (e: Exception) {
                android.util.Log.e("KRISHIQ", "analysis failed", e)
                analysisFailed = true
            } catch (e: OutOfMemoryError) {
                analysisFailed = true
            } finally {
                busy = false
            }
        }
    }

    fun showSaved(row: PredictionRow, onDone: () -> Unit) {
        viewModelScope.launch {
            val bitmap = withContext(Dispatchers.IO) {
                try {
                    openPhoto(getApplication<Application>().contentResolver, Uri.fromFile(history.photoFile(row)))
                } catch (e: IOException) {
                    null
                }
            }
            shown = Shown(row.toAnalysis(), bitmap, row)
            onDone()
        }
    }

    fun delete(row: PredictionRow) = viewModelScope.launch(Dispatchers.IO) { history.delete(row) }

    fun deleteAll() = viewModelScope.launch(Dispatchers.IO) { history.deleteAll() }

    fun setSaveResults(on: Boolean) = viewModelScope.launch { getApplication<Application>().settings.edit { it[SAVE_RESULTS] = on } }
}
