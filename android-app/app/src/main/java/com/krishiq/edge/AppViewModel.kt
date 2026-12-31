package com.krishiq.edge

import android.app.Application
import android.graphics.Bitmap
import android.net.Uri
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateListOf
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.setValue
import androidx.datastore.preferences.core.Preferences
import androidx.datastore.preferences.core.booleanPreferencesKey
import androidx.datastore.preferences.core.edit
import androidx.datastore.preferences.core.emptyPreferences
import androidx.datastore.preferences.core.stringPreferencesKey
import androidx.datastore.preferences.preferencesDataStore
import androidx.lifecycle.AndroidViewModel
import androidx.lifecycle.viewModelScope
import com.krishiq.edge.chat.ChatEngine
import com.krishiq.edge.chat.Gender
import com.krishiq.edge.chat.Lang
import com.krishiq.edge.chat.Rate
import com.krishiq.edge.chat.Scan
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
import kotlinx.coroutines.flow.catch
import kotlinx.coroutines.flow.filterNotNull
import kotlinx.coroutines.flow.first
import kotlinx.coroutines.flow.flowOn
import kotlinx.coroutines.flow.map
import kotlinx.coroutines.flow.stateIn
import kotlinx.coroutines.launch
import kotlinx.coroutines.withContext
import java.io.File
import java.io.IOException

private val Application.store by preferencesDataStore("settings")

val SAVE_RESULTS = booleanPreferencesKey("save_results")
val HAPTICS = booleanPreferencesKey("haptics")
val REDUCED_MOTION = booleanPreferencesKey("reduced_motion")
val WELCOMED = booleanPreferencesKey("welcomed")
val THEME = stringPreferencesKey("theme")
val CHAT_LANG = stringPreferencesKey("chat_language")
val VOICE_GENDER = stringPreferencesKey("preferred_voice_gender")
val SPEECH_RATE = stringPreferencesKey("speech_rate")

enum class Theme { SYSTEM, LIGHT, DARK }

class Settings(p: Preferences) {
    val saveResults = p[SAVE_RESULTS] ?: true
    val haptics = p[HAPTICS] ?: true
    val reducedMotion = p[REDUCED_MOTION] ?: false
    val welcomed = p[WELCOMED] ?: false
    val theme = Theme.entries.find { it.name == p[THEME] } ?: Theme.SYSTEM
    /** Until one is chosen, the phone's own language if the assistant speaks it. */
    val chatLang = Lang.entries.find { it.name == p[CHAT_LANG] } ?: Lang.entries.find { it.code == java.util.Locale.getDefault().language } ?: Lang.EN
    val voice = Gender.entries.find { it.name == p[VOICE_GENDER] } ?: Gender.FEMALE
    val rate = Rate.entries.find { it.name == p[SPEECH_RATE] } ?: Rate.NORMAL
}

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
class Shown(val analysis: Analysis, val photo: Bitmap?, val row: PredictionRow?, val storageLow: Boolean = false) {
    /** The entrance animation plays once per result, not on every return to the screen. */
    var revealed = false
}

class Message(val text: String, val mine: Boolean, val lang: Lang, val choose: Boolean = false)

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
    /** A new result is waiting to be shown. State instead of a callback, so rotating the phone cannot lose it. */
    var finished by mutableStateOf(false)
        private set
    var showHeatmap by mutableStateOf(false)
    private var opening: Job? = null
    private var analysing: Job? = null

    val diseases = loadDiseases(app)

    val chatEngine by lazy {
        fun asset(name: String) = getApplication<Application>().assets.open("chat/$name").use { it.readBytes() }
        ChatEngine(asset("model.json").decodeToString(), asset("model.bin"), asset("answers.json").decodeToString())
    }
    /** The conversation lives in memory only and is gone when the app closes. */
    val messages = mutableStateListOf<Message>()
    private var topic: String? = null
    private var pending = "what"
    val rows = history.rows.stateIn(viewModelScope, SharingStarted.WhileSubscribed(5_000), emptyList())
    val storageBytes = history.rows.map { history.size() }.flowOn(Dispatchers.IO).stateIn(viewModelScope, SharingStarted.WhileSubscribed(5_000), 0L)
    /** Null until read from disk; an unreadable file falls back to the defaults. */
    val settings = app.store.data.catch { if (it is IOException) emit(emptyPreferences()) else throw it }
        .map(::Settings).stateIn(viewModelScope, SharingStarted.Eagerly, null)

    init { loadModel() }

    fun loadModel() {
        model = ModelState.Loading
        viewModelScope.launch {
            model = try {
                withContext(worker) {
                    ModelState.Ready(getApplication<KrishiqApp>().classifier())
                }
            } catch (e: ModelException) {
                android.util.Log.e("KRISHIQ", "model not loaded: ${e.problem}", e)
                ModelState.Failed(e.problem)
            }
        }
    }

    fun open(uri: Uri, deleteAfter: File? = null) {
        opening?.cancel()
        cancelAnalysis()
        photo = PhotoState.Opening
        analysisFailed = false
        opening = viewModelScope.launch {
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

    fun cancelAnalysis() {
        analysing?.cancel()
        finished = false
    }

    fun resultSeen() { finished = false }

    fun analyse() {
        val ready = photo as? PhotoState.Ready ?: return
        val classifier = (model as? ModelState.Ready)?.classifier ?: return
        if (busy) return
        busy = true
        analysisFailed = false
        analysing = viewModelScope.launch {
            try {
                val analysis = withContext(worker) { classifier.analyse(ready.pixels) }
                var row: PredictionRow? = null
                var storageLow = false
                if (settings.filterNotNull().first().saveResults) {
                    try {
                        row = withContext(Dispatchers.IO) { history.save(analysis, ready.bitmap, classifier.bundle.modelVersion) }
                    } catch (e: IOException) {
                        storageLow = true
                    } catch (e: android.database.sqlite.SQLiteException) {
                        storageLow = true
                    }
                }
                showHeatmap = false
                shown = Shown(analysis, ready.bitmap, row, storageLow)
                finished = true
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
            showHeatmap = false
            shown = Shown(row.toAnalysis(), bitmap, row)
            onDone()
        }
    }

    fun ask(question: String, chosen: Lang, last: PredictionRow?) {
        val lang = ChatEngine.languageOf(question, chosen)
        val scan = last?.toAnalysis()?.let { a -> Scan(a.status, a.matches.firstOrNull()?.classId, ((a.matches.firstOrNull()?.probability ?: 0.0) * 100).toInt().coerceIn(0, 99)) }
        val reply = chatEngine.reply(question, lang, topic, scan)
        topic = reply.topic
        if (reply.choose) pending = chatEngine.understand(question).first
        messages += Message(question, true, lang)
        messages += Message(reply.text, false, lang, reply.choose)
    }

    /** A disease chosen from the list after "which disease do you mean?". */
    fun pickTopic(disease: String, lang: Lang) {
        topic = disease
        messages += Message(chatEngine.name(disease, lang), true, lang)
        messages += Message(chatEngine.explain(disease, pending, lang), false, lang)
    }

    fun delete(row: PredictionRow) = viewModelScope.launch(Dispatchers.IO) { history.delete(row) }

    fun deleteAll() = viewModelScope.launch(Dispatchers.IO) { history.deleteAll() }

    suspend fun thumbnail(row: PredictionRow): Bitmap? = withContext(Dispatchers.IO) {
        try {
            openPhoto(getApplication<Application>().contentResolver, Uri.fromFile(history.photoFile(row)), side = 160)
        } catch (e: IOException) {
            null
        }
    }

    fun <T> set(key: Preferences.Key<T>, value: T) = viewModelScope.launch { getApplication<Application>().store.edit { it[key] = value } }
}
