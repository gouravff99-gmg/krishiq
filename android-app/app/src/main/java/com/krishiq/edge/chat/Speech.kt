package com.krishiq.edge.chat

import android.content.Context
import android.content.Intent
import android.os.Build
import android.os.Bundle
import android.speech.RecognitionListener
import android.speech.RecognizerIntent
import android.speech.SpeechRecognizer

enum class SpeechProblem { NOT_ON_THIS_PHONE, LANGUAGE_MISSING, NOT_HEARD, FAILED }

/**
 * Speech to text that stays on the phone. Only Android's on-device recogniser is used (Android 12 and later): the ordinary one may
 * send the recording to a server. Must be used on the main thread.
 */
class Speech(private val context: Context, private val onText: (String, Boolean) -> Unit, private val onEnd: (SpeechProblem?) -> Unit) : RecognitionListener {
    private var recogniser: SpeechRecognizer? = null

    fun start(lang: Lang) {
        if (Build.VERSION.SDK_INT < Build.VERSION_CODES.S || !SpeechRecognizer.isOnDeviceRecognitionAvailable(context)) return onEnd(SpeechProblem.NOT_ON_THIS_PHONE)
        stop()
        recogniser = SpeechRecognizer.createOnDeviceSpeechRecognizer(context).also {
            it.setRecognitionListener(this)
            it.startListening(Intent(RecognizerIntent.ACTION_RECOGNIZE_SPEECH)
                .putExtra(RecognizerIntent.EXTRA_LANGUAGE_MODEL, RecognizerIntent.LANGUAGE_MODEL_FREE_FORM)
                .putExtra(RecognizerIntent.EXTRA_LANGUAGE, lang.speech)
                .putExtra(RecognizerIntent.EXTRA_PARTIAL_RESULTS, true)
                .putExtra(RecognizerIntent.EXTRA_PREFER_OFFLINE, true))
        }
    }

    fun stop() {
        recogniser?.destroy()
        recogniser = null
    }

    private fun Bundle?.text() = this?.getStringArrayList(SpeechRecognizer.RESULTS_RECOGNITION)?.firstOrNull().orEmpty()

    override fun onPartialResults(results: Bundle?) { results.text().takeIf { it.isNotEmpty() }?.let { onText(it, false) } }

    override fun onResults(results: Bundle?) {
        val text = results.text()
        stop()
        if (text.isNotEmpty()) onText(text, true)
        onEnd(if (text.isEmpty()) SpeechProblem.NOT_HEARD else null)
    }

    override fun onError(error: Int) {
        android.util.Log.w("KRISHIQ", "speech error $error")
        stop()
        onEnd(when (error) {
            SpeechRecognizer.ERROR_LANGUAGE_NOT_SUPPORTED, SpeechRecognizer.ERROR_LANGUAGE_UNAVAILABLE -> SpeechProblem.LANGUAGE_MISSING
            SpeechRecognizer.ERROR_NO_MATCH, SpeechRecognizer.ERROR_SPEECH_TIMEOUT -> SpeechProblem.NOT_HEARD
            else -> SpeechProblem.FAILED
        })
    }

    override fun onReadyForSpeech(params: Bundle?) = Unit
    override fun onBeginningOfSpeech() = Unit
    override fun onRmsChanged(rmsdB: Float) = Unit
    override fun onBufferReceived(buffer: ByteArray?) = Unit
    override fun onEndOfSpeech() = Unit
    override fun onEvent(eventType: Int, params: Bundle?) = Unit
}
