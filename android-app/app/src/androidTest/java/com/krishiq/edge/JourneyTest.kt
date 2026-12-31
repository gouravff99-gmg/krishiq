package com.krishiq.edge

import android.graphics.Bitmap
import android.net.Uri
import androidx.compose.ui.test.assertIsDisplayed
import androidx.compose.ui.test.assertIsOff
import androidx.compose.ui.test.hasClickAction
import androidx.compose.ui.test.hasScrollAction
import androidx.compose.ui.test.hasText
import androidx.compose.ui.test.isToggleable
import androidx.compose.ui.test.junit4.createAndroidComposeRule
import androidx.compose.ui.test.onAllNodesWithContentDescription
import androidx.compose.ui.test.onAllNodesWithText
import androidx.compose.ui.test.onFirst
import androidx.compose.ui.test.onNodeWithContentDescription
import androidx.compose.ui.test.onNodeWithText
import androidx.compose.ui.test.performClick
import androidx.compose.ui.test.performScrollTo
import androidx.compose.ui.test.performTextInput
import androidx.compose.ui.test.onNodeWithTag
import androidx.lifecycle.ViewModelProvider
import androidx.test.espresso.Espresso.pressBack
import androidx.test.ext.junit.runners.AndroidJUnit4
import androidx.test.platform.app.InstrumentationRegistry
import com.krishiq.edge.chat.Lang
import com.krishiq.edge.chat.Rate
import com.krishiq.edge.inference.Status
import kotlinx.coroutines.flow.first
import kotlinx.coroutines.runBlocking
import org.json.JSONArray
import org.junit.After
import org.junit.Assert.assertEquals
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Before
import org.junit.Rule
import org.junit.Test
import org.junit.runner.RunWith
import java.io.File

/**
 * Uses the real app, with the real model and real held-out photos, the way a farmer would.
 * Screenshots go to the app's external files folder; `-e tag dark` puts "dark" in their names.
 */
@RunWith(AndroidJUnit4::class)
class JourneyTest {
    @get:Rule val ui = createAndroidComposeRule<MainActivity>()
    private val instrumentation = InstrumentationRegistry.getInstrumentation()
    private val app = instrumentation.targetContext
    private val testAssets = instrumentation.context.assets
    private val tag = InstrumentationRegistry.getArguments().getString("tag") ?: "light"
    private val vm get() = onUi { ViewModelProvider(ui.activity)[AppViewModel::class.java] }
    private val history = (app.applicationContext as KrishiqApp).history
    /** Read from the database, not from the screen's state, which starts empty: results that were here before must survive. */
    private fun saved() = runBlocking { history.rows.first() }
    private lateinit var kept: Set<String>

    private fun <T> onUi(get: () -> T): T { var v: T? = null; ui.runOnUiThread { v = get() }; return v!! }
    private fun s(id: Int, vararg args: Any) = app.getString(id, *args)
    private fun waitFor(what: () -> Boolean) = ui.waitUntil(20_000) { what() }
    private fun waitForText(id: Int) = waitFor { ui.onAllNodesWithText(s(id)).fetchSemanticsNodes().isNotEmpty() }

    private fun shot(name: String) {
        ui.waitForIdle()
        Thread.sleep(300) // the test clock runs ahead of what is on the display
        val dir = File(app.getExternalFilesDir(null), "shots").apply { mkdirs() }
        val b = instrumentation.uiAutomation.takeScreenshot() ?: return
        File(dir, "$tag-$name.jpg").outputStream().use { b.compress(Bitmap.CompressFormat.JPEG, 85, it) }
    }

    private fun scrollDown() = ui.onAllNodes(hasScrollAction()).onFirst().let { node ->
        node.performSemanticsScroll(ui.activity.window.decorView.height * .75f)
    }

    private fun androidx.compose.ui.test.SemanticsNodeInteraction.performSemanticsScroll(by: Float) {
        val scroll = fetchSemanticsNode().config[androidx.compose.ui.semantics.SemanticsActions.ScrollBy].action!!
        ui.runOnUiThread { scroll(0f, by) }
        ui.waitForIdle()
    }

    private fun photo(status: String, skip: Int = 0): File {
        val all = JSONArray(testAssets.open("photos/expected.json").use { it.readBytes().decodeToString() })
        val e = (0 until all.length()).map(all::getJSONObject).filter { it.getString("status") == status }[skip]
        return File(app.cacheDir, "journey.jpg").apply { writeBytes(testAssets.open("photos/${e.getString("file")}").use { it.readBytes() }) }
    }

    /** The system photo picker is another app, so the photo is handed over directly, exactly as the picker's answer would be. */
    private fun openFromHome(file: File) {
        ui.onNodeWithText(s(R.string.home)).performClick()
        waitFor { vm.model is ModelState.Ready }
        ui.activityRule.scenario.onActivity { vm.open(Uri.fromFile(file)) }
        waitFor { vm.photo !is PhotoState.Opening }
    }

    @Before fun ready() {
        kept = saved().map { it.id }.toSet()
        waitFor { vm.settings.value != null }
        ui.runOnUiThread { vm.set(WELCOMED, true) }
        waitForText(R.string.home)
    }

    @After fun restore() {
        ui.runOnUiThread {
            vm.set(HAPTICS, true); vm.set(REDUCED_MOTION, false); vm.set(THEME, Theme.SYSTEM.name); vm.set(CHAT_LANG, "EN"); vm.set(VOICE_GENDER, "FEMALE"); vm.set(SPEECH_RATE, "NORMAL"); vm.set(SAVE_RESULTS, true)
        }
        waitFor { !vm.busy }
        if (::kept.isInitialized) runBlocking { saved().filter { it.id !in kept }.forEach { history.delete(it) } }
    }

    private fun analyse(status: Status) {
        ui.runOnUiThread { vm.analyse() }
        waitFor { vm.finished || vm.analysisFailed }
        assertEquals(status, vm.shown!!.analysis.status)
    }

    @Test fun assistantAnswersInThreeLanguagesAndKeepsTheDisease() {
        ui.runOnUiThread { vm.set(CHAT_LANG, "EN") }
        ui.onNodeWithText(s(R.string.chat)).performClick()
        shot("chat")
        fun ask(q: String): String {
            val before = vm.messages.size
            ui.onNodeWithTag("question").performTextInput(q)
            ui.onNodeWithContentDescription(s(R.string.chat_send)).performClick()
            waitFor { vm.messages.size == before + 2 }
            return onUi { vm.messages.last().text }
        }
        assertTrue(ask("What is red rot?").startsWith("Red rot"))
        assertTrue(ask("what should i do").startsWith("Red rot")) // no name needed the second time
        shot("chat_en")
        assertTrue(ask("ತುಕ್ಕು ರೋಗಕ್ಕೆ ಯಾವ ಔಷಧಿ").startsWith("ತುಕ್ಕು ರೋಗ"))
        shot("chat_kn")
        assertTrue(ask("कंडुआ रोग के लक्षण").startsWith("कंडुआ रोग"))
        shot("chat_hi")
        ui.onNodeWithContentDescription(s(R.string.chat_mic)).assertIsDisplayed()
    }

    private fun phrase(id: String, lang: Lang = Lang.EN) = vm.chatEngine.phrase(id, lang)
    private fun waitForPhrase(id: String, lang: Lang = Lang.EN) = waitFor { ui.onAllNodesWithText(phrase(id, lang)).fetchSemanticsNodes().isNotEmpty() }

    /** Uses the phone's real text-to-speech engine, which must have an English voice. */
    @Test fun answersAreReadPausedResumedAndStopped() {
        ui.runOnUiThread { vm.set(CHAT_LANG, "EN"); vm.set(SPEECH_RATE, "SLOW") }
        ui.onNodeWithText(s(R.string.chat)).performClick()
        waitForPhrase("speak")
        ui.onNodeWithText(phrase("speak")).performClick()
        waitForPhrase("pause")
        shot("speak")
        ui.onNodeWithText(phrase("pause")).performClick()
        ui.onNodeWithText(phrase("resume")).performClick()
        waitForPhrase("pause")
        ui.onNodeWithText(phrase("stop")).performClick()
        waitForPhrase("speak")
        repeat(7) { ui.onNodeWithTag("speak").performClick() } // an impatient farmer
        ui.onAllNodesWithText(phrase("stop")).fetchSemanticsNodes().let { if (it.isNotEmpty()) ui.onNodeWithText(phrase("stop")).performClick() }
        waitForPhrase("speak")

        ui.onNodeWithText(phrase("speak")).performClick()
        waitForPhrase("pause")
        ui.activityRule.scenario.moveToState(androidx.lifecycle.Lifecycle.State.CREATED) // the app goes to the background
        ui.activityRule.scenario.moveToState(androidx.lifecycle.Lifecycle.State.RESUMED)
        waitForPhrase("resume")
        ui.onNodeWithText(phrase("resume")).performClick()
        waitForPhrase("pause")
        waitForPhrase("speak") // read to the end
    }

    @Test fun voiceSettingsAreStoredAndSayWhatIsMissing() {
        ui.runOnUiThread { vm.set(CHAT_LANG, "EN") }
        ui.onNodeWithText(s(R.string.chat)).performClick()
        for (lang in Lang.entries) {
            ui.runOnUiThread { vm.set(CHAT_LANG, lang.name) }
            waitFor { ui.onAllNodesWithContentDescription(phrase("voice_settings", lang)).fetchSemanticsNodes().isNotEmpty() }
            ui.onNodeWithContentDescription(phrase("voice_settings", lang)).performClick()
            waitForPhrase("female", lang)
            shot("voice_${lang.code}")
            ui.onNodeWithText(phrase("fast", lang)).performScrollTo().performClick()
            waitFor { vm.settings.value!!.rate == Rate.FAST }
            instrumentation.sendKeyDownUpSync(android.view.KeyEvent.KEYCODE_BACK) // Espresso looks for the focus in the window below the sheet
            waitFor { ui.onAllNodesWithText(phrase("female", lang)).fetchSemanticsNodes().isEmpty() }
        }
        ui.activityRule.scenario.recreate()
        waitFor { vm.settings.value?.rate == Rate.FAST }
    }

    @Test fun welcomeTabsAndInformationPages() {
        shot("home")
        ui.onNodeWithText(s(R.string.diseases)).performClick()
        shot("diseases")
        ui.onNodeWithText(vm.diseases.getValue("red_rot").name).performScrollTo().performClick()
        ui.onNodeWithText(s(R.string.facts)).assertIsDisplayed()
        shot("disease")
        pressBack()
        ui.onNodeWithText(s(R.string.settings)).performClick()
        shot("settings")
        scrollDown()
        shot("settings2")
        ui.onNodeWithText(s(R.string.model_info)).performScrollTo().performClick()
        shot("model")
        ui.onNodeWithText(s(R.string.performance)).performScrollTo().performClick()
        ui.onNodeWithText(s(R.string.performance_external)).assertIsDisplayed()
        shot("performance")
        pressBack(); pressBack()
        ui.onNodeWithText(s(R.string.about)).performScrollTo().performClick()
        ui.onNodeWithText(s(R.string.privacy)).assertExists()
        shot("about")
        pressBack(); pressBack()
        ui.onNodeWithText(s(R.string.scan_leaf)).assertIsDisplayed() // Back from any tab leads home

        ui.runOnUiThread { vm.set(WELCOMED, false) }
        waitForText(R.string.welcome_1)
        shot("welcome")
        repeat(2) { ui.onNodeWithText(s(R.string.welcome_next)).performClick() }
        ui.onNodeWithText(s(R.string.welcome_start)).performClick()
        waitForText(R.string.scan_leaf)
    }

    @Test fun settingsAreStoredAndUsed() {
        ui.onNodeWithText(s(R.string.settings)).performClick()
        ui.onNode(hasText(s(R.string.set_haptics)) and isToggleable()).performScrollTo().performClick()
        ui.onNode(hasText(s(R.string.set_motion)) and isToggleable()).performScrollTo().performClick()
        waitFor { vm.settings.value!!.let { !it.haptics && it.reducedMotion } }
        ui.activityRule.scenario.recreate()
        waitForText(R.string.set_haptics)
        ui.onNode(hasText(s(R.string.set_haptics)) and isToggleable()).performScrollTo().assertIsOff()
    }

    @Test fun rotatingDuringAnalysisKeepsTheResult() {
        openFromHome(photo("RELIABLE"))
        ui.runOnUiThread { vm.analyse() }
        ui.activityRule.scenario.recreate()
        waitFor { vm.finished }
        assertEquals(Status.RELIABLE, vm.shown!!.analysis.status)
    }

    @Test fun anAbandonedAnalysisNeverShowsUp() {
        openFromHome(photo("RELIABLE"))
        ui.runOnUiThread { vm.analyse(); vm.cancelAnalysis() }
        waitFor { !vm.busy }
        assertTrue(!vm.finished)
        openFromHome(photo("UNSUPPORTED"))
        analyse(Status.UNSUPPORTED)
    }

    @Test fun everyResultStateIsShownAndSaved() {
        for ((status, title) in listOf("RELIABLE" to R.string.status_reliable, "UNCERTAIN" to R.string.status_uncertain, "UNSUPPORTED" to R.string.status_unsupported)) {
            openFromHome(photo(status))
            analyse(Status.valueOf(status))
            waitFor { vm.rows.value.any { it.id == vm.shown!!.row!!.id } }
            ui.waitForIdle()
            // open it from the saved list: same screen, and it proves that saving works
            ui.onNodeWithText(s(R.string.history)).performClick()
            waitFor { ui.onAllNodesWithText(vm.shown!!.row!!.let { r -> r.diseaseClass?.let { vm.diseases[it]!!.name } ?: s(title) }).fetchSemanticsNodes().isNotEmpty() }
            shot("history-$status")
            ui.onAllNodes(hasClickAction() and hasText(vm.shown!!.row!!.let { r -> r.diseaseClass?.let { vm.diseases[it]!!.name } ?: s(title) })).onFirst().performClick()
            waitForText(title)
            shot("result-$status")
            if (status != "UNSUPPORTED") {
                ui.onNodeWithText(s(R.string.photo_attention)).performScrollTo().performClick()
                shot("heatmap-$status")
                ui.onNodeWithContentDescription(s(R.string.leaf_photo_heatmap)).performClick()
                waitFor { ui.onAllNodesWithText(s(title)).fetchSemanticsNodes().isEmpty() }
                shot("viewer-$status")
                pressBack()
                waitForText(title)
                ui.onNodeWithText(s(R.string.score_title)).performScrollTo().performClick()
                shot("score-$status")
                val advice = ui.onAllNodesWithText(s(R.string.next_steps)).fetchSemanticsNodes().isNotEmpty()
                assertEquals("treatment advice only for reliable results", status == "RELIABLE", advice)
            }
            ui.onNodeWithText(s(R.string.delete_result)).performScrollTo()
            shot("end-$status")
            ui.onNodeWithText(s(R.string.delete_result)).performClick()
            val id = vm.shown!!.row!!.id
            ui.onNodeWithText(s(R.string.delete)).performClick()
            waitFor { vm.rows.value.none { it.id == id } }
        }
    }

    @Test fun unusablePhotosAreNotAnalysed() {
        val black = File(app.cacheDir, "black.jpg")
        Bitmap.createBitmap(800, 600, Bitmap.Config.ARGB_8888).let { b -> black.outputStream().use { b.compress(Bitmap.CompressFormat.JPEG, 90, it) } }
        openFromHome(black)
        assertTrue((vm.photo as PhotoState.Ready).issues.isNotEmpty())
        openFromHome(File(app.cacheDir, "broken.jpg").apply { writeText("not a photo") })
        assertTrue(vm.photo is PhotoState.Unreadable)
        assertNull(vm.shown)
    }
}
