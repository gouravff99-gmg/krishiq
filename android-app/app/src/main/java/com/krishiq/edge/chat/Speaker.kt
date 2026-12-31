package com.krishiq.edge.chat

import android.content.Context
import android.content.Intent
import android.os.Handler
import android.os.Looper
import android.speech.tts.TextToSpeech
import android.speech.tts.UtteranceProgressListener
import android.speech.tts.Voice
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.setValue
import java.util.concurrent.Executors

enum class SpeakState { LOADING, SPEAKING, PAUSED }

/** [phrase]: the text of the assistant that explains it. */
enum class SpeakProblem(val phrase: String) { NO_ENGINE("speak_no_engine"), NO_VOICE("speak_missing"), FAILED("speak_failed") }

/**
 * Reads one text at a time aloud with the phone's text-to-speech engine. Only installed voices that need no internet are used, so
 * the text stays on the phone. Android cannot pause speech: pausing stops, and resuming starts again at the same sentence.
 * Must be used on the main thread; the engine itself is called on a worker thread, because loading a voice can take a while.
 */
class Speaker(context: Context, private val onProblem: (SpeakProblem, Lang) -> Unit) : UtteranceProgressListener() {
    private class Job(val id: Any, val lang: Lang, val gender: Gender, val rate: Rate, val parts: List<String>) { var at = 0 }

    /** Null until the engine has started. */
    var voices by mutableStateOf<List<PhoneVoice>?>(null)
        private set
    /** What is being read, as given to [toggle]. */
    var id by mutableStateOf<Any?>(null)
        private set
    var state by mutableStateOf<SpeakState?>(null)
        private set

    private val main = Handler(Looper.getMainLooper())
    private val worker = Executors.newSingleThreadExecutor()
    private var installed = emptyMap<String, Voice>() // worker thread only
    @Volatile private var run = 0 // events and work of an older run are ignored
    private var job: Job? = null
    private var working: Boolean? = null // null: the engine is still starting
    private var closed = false
    private val tts: TextToSpeech = TextToSpeech(context) { status -> main.post { started(status == TextToSpeech.SUCCESS) } }

    private fun started(ok: Boolean) {
        if (closed) return
        working = ok
        if (ok) {
            tts.setOnUtteranceProgressListener(this)
            refresh()
        } else arrived(emptyList())
    }

    /** Looks again which voices are installed, for example after the farmer added one in the phone settings. */
    fun refresh() {
        if (working == true) onWorker { // before that the list would be empty
            installed = runCatching { tts.voices }.getOrNull().orEmpty()
                .filter { !it.isNetworkConnectionRequired && TextToSpeech.Engine.KEY_FEATURE_NOT_INSTALLED !in it.features.orEmpty() }
                .associateBy { it.name }
            val found = installed.values.sortedWith(compareByDescending(Voice::getQuality).thenBy(Voice::getName)) // the most natural first
                .map { PhoneVoice(it.name, it.locale) }
            main.post { arrived(found) }
        }
    }

    private fun arrived(found: List<PhoneVoice>) {
        val waiting = voices == null && state == SpeakState.LOADING
        voices = found
        if (waiting) job?.let(::say)
    }

    /** Play, pause or resume. A tap while the voice is still starting changes nothing. */
    fun toggle(id: Any, text: String, lang: Lang, gender: Gender, rate: Rate) {
        val j = job
        if (j == null || j.id != id) {
            stop()
            say(Job(id, lang, gender, rate, spoken(text, lang)))
        } else if (state == SpeakState.SPEAKING) pause()
        else if (state == SpeakState.PAUSED) say(j)
    }

    fun pause() {
        if (state == null || state == SpeakState.PAUSED) return
        halt()
        state = SpeakState.PAUSED
    }

    fun stop() {
        if (job != null) halt()
        job = null
        id = null
        state = null
    }

    fun close() {
        stop()
        onWorker { tts.shutdown() }
        closed = true
        worker.shutdown() // what is queued still runs
    }

    /** Opens the engine's own page for installing voices. */
    fun installIntent(): Intent = Intent(TextToSpeech.Engine.ACTION_INSTALL_TTS_DATA).setPackage(tts.defaultEngine)

    private fun halt() {
        run++
        onWorker { tts.stop() }
    }

    private fun say(j: Job) {
        val mine = ++run
        job = j
        id = j.id
        state = SpeakState.LOADING
        main.postDelayed({ if (mine == run && state == SpeakState.LOADING) fail(SpeakProblem.FAILED) }, START_LIMIT_MS)
        val known = voices ?: return // continues in arrived()
        if (working == false) return fail(SpeakProblem.NO_ENGINE)
        val voice = pickVoice(known, j.lang, j.gender) ?: return fail(SpeakProblem.NO_VOICE)
        val from = j.at
        onWorker {
            if (mine != run) return@onWorker
            tts.setSpeechRate(j.rate.value)
            tts.setPitch(1f) // a changed pitch would not make a real male or female voice
            val ok = installed[voice.name]?.let(tts::setVoice) == TextToSpeech.SUCCESS &&
                (from..j.parts.lastIndex).all {
                    if (it > from) tts.playSilentUtterance(BREATH_MS, TextToSpeech.QUEUE_ADD, "$mine/${it - 1}")
                    tts.speak(j.parts[it], TextToSpeech.QUEUE_ADD, null, "$mine/$it") == TextToSpeech.SUCCESS
                }
            if (!ok) main.post { if (mine == run) fail(SpeakProblem.FAILED) }
        }
    }

    private fun fail(problem: SpeakProblem) {
        val lang = job?.lang ?: return
        stop()
        onProblem(problem, lang)
    }

    private fun onWorker(task: () -> Unit) { if (!closed) worker.execute(task) }

    private fun event(utterance: String, what: (Job, Int) -> Unit) = main.post {
        val (r, at) = utterance.split('/').map(String::toInt)
        if (r == run) job?.let { what(it, at) }
    }

    override fun onStart(utteranceId: String) { event(utteranceId) { j, at -> j.at = at; state = SpeakState.SPEAKING } }
    override fun onDone(utteranceId: String) { event(utteranceId) { j, at -> if (at == j.parts.lastIndex) stop() } }
    override fun onError(utteranceId: String, errorCode: Int) {
        android.util.Log.w("KRISHIQ", "text to speech error $errorCode")
        event(utteranceId) { _, _ -> fail(if (errorCode == TextToSpeech.ERROR_NOT_INSTALLED_YET) SpeakProblem.NO_VOICE else SpeakProblem.FAILED) }
    }
    @Deprecated("Required by the base class") override fun onError(utteranceId: String) = onError(utteranceId, TextToSpeech.ERROR)

    private companion object {
        const val START_LIMIT_MS = 15_000L
        const val BREATH_MS = 300L // between sentences, as a person would
    }
}
