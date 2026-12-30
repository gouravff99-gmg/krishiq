package com.krishiq.edge

import com.krishiq.edge.chat.ChatEngine
import com.krishiq.edge.chat.Lang
import com.krishiq.edge.chat.Scan
import com.krishiq.edge.inference.Status
import org.json.JSONArray
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test
import java.io.File

class ChatEngineTest {
    private val assets = File("src/main/assets/chat")
    private val chat = ChatEngine(File(assets, "model.json").readText(), File(assets, "model.bin").readBytes(), File(assets, "answers.json").readText())
    private val questions = JSONArray(javaClass.getResource("/chat.json")!!.readText())

    @Test fun `understands every test question exactly like the Python version`() {
        for (i in 0 until questions.length()) {
            val q = questions.getJSONObject(i)
            val (ask, topic) = chat.understand(q.getString("text"))
            assertEquals(q.getString("text"), "${q.getString("ask")}/${q.getString("topic")}", "$ask/${topic ?: "none"}")
        }
    }

    @Test fun `answers every question in every language without naming a chemical or an amount`() {
        // names farmers use, and any number with a unit
        val forbidden = Regex("carbendazim|mancozeb|propiconazole|hexaconazole|trichoderma|chlorpyri|imidacloprid|coragen|bavistin|[0-9೦-೯०-९] ?(ml|gm?|kg|litre|मिली|ग्राम|लीटर|ಮಿಲಿ|ಗ್ರಾಂ|ಲೀಟರ್)\\b", RegexOption.IGNORE_CASE)
        val scans = listOf(null, Scan(Status.RELIABLE, "red_rot", 91), Scan(Status.UNCERTAIN, "rust", 55), Scan(Status.UNSUPPORTED, null, 0))
        for (lang in Lang.entries) for (scan in scans) for (i in 0 until questions.length()) {
            val r = chat.reply(questions.getJSONObject(i).getString("text"), lang, null, scan)
            assertTrue(r.text.isNotBlank() && '{' !in r.text)
            assertFalse(r.text, forbidden.containsMatchIn(r.text))
        }
        for (lang in Lang.entries) for (d in chat.diseases) for (ask in listOf("what", "cause", "act", "dose")) assertTrue(chat.explain(d, ask, lang).length > 20)
    }

    @Test fun `follow-up questions keep the disease, uncertain photos give no advice`() {
        val first = chat.reply("What is red rot?", Lang.EN, null, null)
        assertEquals("red_rot", first.topic)
        assertTrue(chat.reply("what should i do", Lang.EN, first.topic, null).text.startsWith("Red rot"))
        val sure = Scan(Status.RELIABLE, "smut", 88)
        assertTrue("Smut" in chat.reply("what should i do", Lang.EN, null, sure).text)
        val unsure = Scan(Status.UNCERTAIN, "smut", 40)
        assertNull(chat.reply("explain my last photo", Lang.EN, "rust", unsure).topic)
        assertTrue(chat.reply("what should i do", Lang.EN, null, unsure).choose)
    }

    @Test fun `answers in the language that was written`() {
        assertEquals(Lang.KN, ChatEngine.languageOf("ತುಕ್ಕು ರೋಗ", Lang.EN))
        assertEquals(Lang.HI, ChatEngine.languageOf("रतुआ रोग", Lang.KN))
        assertEquals(Lang.KN, ChatEngine.languageOf("tukku roga", Lang.KN))
        for (t in listOf("", "   ", "???", "😀", "a", "ಕ್ಷ್‌", "x".repeat(300))) chat.reply(t, Lang.EN, null, null) // nothing crashes
    }
}
