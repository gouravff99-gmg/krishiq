package com.krishiq.edge

import android.util.Log
import androidx.test.ext.junit.runners.AndroidJUnit4
import androidx.test.platform.app.InstrumentationRegistry
import com.krishiq.edge.chat.ChatEngine
import com.krishiq.edge.chat.Gender
import com.krishiq.edge.chat.Lang
import com.krishiq.edge.chat.Rate
import com.krishiq.edge.chat.SpeakProblem
import com.krishiq.edge.chat.SpeakState
import com.krishiq.edge.chat.Speaker
import com.krishiq.edge.chat.genderOf
import com.krishiq.edge.chat.pickVoice
import com.krishiq.edge.chat.voicesOf
import org.junit.Assert.assertEquals
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test
import org.junit.runner.RunWith

/** Speaks with every voice this phone has. Run it in airplane mode; the log (tag KRISHIQ) lists what was spoken. */
@RunWith(AndroidJUnit4::class)
class SpeakerTest {
    private val instrumentation = InstrumentationRegistry.getInstrumentation()
    private val app = instrumentation.targetContext.applicationContext
    private fun <T> onMain(what: () -> T): T { var v: T? = null; instrumentation.runOnMainSync { v = what() }; @Suppress("UNCHECKED_CAST") return v as T }
    private fun waitFor(what: () -> Boolean): Boolean {
        val end = System.currentTimeMillis() + 25_000
        while (System.currentTimeMillis() < end) { if (onMain(what)) return true; Thread.sleep(40) }
        return false
    }

    @Test fun everyInstalledVoiceSpeaksAndAMissingOneIsReported() {
        fun asset(name: String) = app.assets.open("chat/$name").use { it.readBytes() }
        val chat = ChatEngine(asset("model.json").decodeToString(), asset("model.bin"), asset("answers.json").decodeToString())
        var problem: SpeakProblem? = null
        val speaker = onMain { Speaker(app) { p, _ -> problem = p } }
        assertTrue("engine started", waitFor { speaker.voices != null })
        for (lang in Lang.entries) Log.i("KRISHIQ", "$lang: " + voicesOf(onMain { speaker.voices!! }, lang).joinToString { it.name })
        for (lang in Lang.entries) for (gender in Gender.entries) {
            val voices = onMain { speaker.voices!! }
            val voice = pickVoice(voices, lang, gender)
            problem = null
            onMain { speaker.toggle("test", chat.phrase("preview_text", lang), lang, gender, Rate.FAST) }
            if (voice == null) {
                assertTrue(waitFor { problem != null })
                assertEquals(SpeakProblem.NO_VOICE, problem)
                Log.i("KRISHIQ", "$lang $gender: no voice, reported")
                continue
            }
            assertTrue("$lang $gender starts", waitFor { speaker.state == SpeakState.SPEAKING })
            assertTrue("$lang $gender ends", waitFor { speaker.state == null })
            assertNull(problem)
            Log.i("KRISHIQ", "$lang $gender: spoken by ${voice.name} (${genderOf(voice.name)}), ${voicesOf(voices, lang).size} voices installed")
        }
        onMain { speaker.close(); speaker.toggle("late", "x", Lang.EN, Gender.MALE, Rate.FAST) } // after closing: no crash
    }
}
