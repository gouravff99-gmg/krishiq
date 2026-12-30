package com.krishiq.edge.chat

import com.krishiq.edge.inference.Status
import org.json.JSONArray
import org.json.JSONObject
import java.text.Normalizer
import kotlin.math.exp
import kotlin.math.sqrt

enum class Lang(val code: String, val label: String, val speech: String) {
    EN("en", "English", "en-IN"), KN("kn", "ಕನ್ನಡ", "kn-IN"), HI("hi", "हिन्दी", "hi-IN")
}

/** The last photo's result, as far as the assistant needs it. */
class Scan(val status: Status, val disease: String?, val percent: Int)

/** [choose]: the farmer has to say which disease is meant. [topic]: the disease this answer is about. */
class Reply(val text: String, val topic: String? = null, val choose: Boolean = false)

/**
 * Understands a question in Kannada, Hindi or English and picks a prepared answer. It never writes text of its own, so it cannot
 * invent a treatment. Twin of ml/chat/engine.py and train.py; ChatEngineTest compares both.
 */
class ChatEngine(modelJson: String, private val weights: ByteArray, answersJson: String) {
    private class Head(j: JSONObject, val offset: Int) {
        val labels = j.getJSONArray("labels").strings()
        val scale = j.getDouble("scale")
        val bias = j.getJSONArray("bias").let { a -> DoubleArray(a.length(), a::getDouble) }
    }

    private val meta = JSONObject(modelJson)
    private val texts = JSONObject(answersJson)
    private val dim = meta.getInt("dim")
    private val topics = Head(meta.getJSONObject("topic"), 0)
    private val asks = Head(meta.getJSONObject("ask"), topics.labels.size * dim)
    private val aboutDisease = meta.getJSONArray("about_disease").strings().toSet()
    private val otherCrops = meta.getJSONArray("other_crops").strings().toSet()
    private val sugarcane = meta.getJSONArray("sugarcane").strings().toSet()
    val diseases = texts.getJSONObject("diseases").keys().asSequence().toList()

    init { require(weights.size == (topics.labels.size + asks.labels.size) * dim) { "chat model size" } }

    fun name(disease: String, lang: Lang): String = disease(disease, lang).getString("name")

    fun phrase(id: String, lang: Lang): String = texts.getJSONObject("phrases").getJSONObject(id).getString(lang.code)

    /** What is asked, and about which disease (null: none named). */
    fun understand(text: String): Pair<String, String?> {
        val t = normalise(text)
        val words = t.trim().split(' ').toSet()
        if (words.any(otherCrops::contains) && words.none(sugarcane::contains)) return "other" to null
        val f = features(t)
        var (ask, pAsk) = best(asks, f)
        val (topic, pTopic) = best(topics, f)
        val sure = topic != "none" && pTopic >= meta.getDouble("sure_topic")
        if (pAsk < meta.getDouble("min_ask") && !sure) return "unsure" to null
        if (sure && ask !in aboutDisease) ask = "act"
        return ask to topic.takeIf { it != "none" && ask in aboutDisease && pTopic >= meta.getDouble("min_topic") }
    }

    /** [before]: the disease the conversation was about, so "what should I do?" needs no name. */
    fun reply(text: String, lang: Lang, before: String?, scan: Scan?): Reply {
        val (ask, named) = understand(text)
        if (ask == "unsure") return Reply(phrase("unsure", lang), before)
        if (ask == "result") return about(scan, lang)
        if (ask !in aboutDisease) return Reply(texts.getJSONObject("answers").getJSONObject(ask).getString(lang.code), before)
        val fromScan = scan?.disease.takeIf { scan?.status == Status.RELIABLE }
        val topic = named ?: before ?: fromScan
        if (topic == null) return if (ask == "dose") Reply(answer("dose", lang)) else Reply(phrase("which", lang), choose = true)
        val body = explain(topic, ask, lang)
        return Reply(if (named == null && before == null) phrase("about_scan", lang) + "\n" + body else body, topic)
    }

    fun explain(topic: String, ask: String, lang: Lang): String {
        val d = disease(topic, lang)
        val steps = d.getJSONArray("act").strings().joinToString("\n") { "• $it" }
        val confirm = if (topic == "healthy") "" else "\n\n" + phrase("confirm", lang)
        return d.getString("name") + "\n" + when (ask) {
            "cause" -> d.getString("cause").ifEmpty { phrase("no_cause", lang) }
            "act" -> steps + confirm
            "dose" -> answer("dose", lang) + "\n\n" + steps
            else -> d.getString("what")
        }
    }

    private fun about(scan: Scan?, lang: Lang): Reply {
        val name = scan?.disease?.let { name(it, lang) }
        return when {
            scan == null -> Reply(phrase("no_scan", lang))
            name != null && scan.status == Status.RELIABLE ->
                Reply(phrase("scan_reliable", lang).replace("{name}", name).replace("{percent}", "${scan.percent}"), scan.disease)
            // an uncertain guess is not kept as the topic: no advice may follow from it
            name != null && scan.status == Status.UNCERTAIN -> Reply(phrase("scan_uncertain", lang).replace("{name}", name))
            else -> Reply(phrase("scan_other", lang))
        }
    }

    private fun answer(id: String, lang: Lang) = texts.getJSONObject("answers").getJSONObject(id).getString(lang.code)
    private fun disease(id: String, lang: Lang) = texts.getJSONObject("diseases").getJSONObject(id).getJSONObject(lang.code)

    private fun best(h: Head, f: Map<Int, Double>): Pair<String, Double> {
        val z = DoubleArray(h.labels.size) { c -> f.entries.sumOf { (i, v) -> weights[h.offset + c * dim + i] * v } * h.scale + h.bias[c] }
        val top = z.max()
        val e = z.map { exp(it - top) }
        val i = z.indexOfFirst { it == top }
        return h.labels[i] to e[i] / e.sum()
    }

    private fun features(t: String): Map<Int, Double> {
        val v = HashMap<Int, Double>()
        fun add(s: String, n: Int) = v.merge(bucket(s), n.toDouble(), Double::plus)
        for (n in 2..4) for (i in 0..t.length - n) add(t.substring(i, i + n), 1)
        val words = t.trim().split(' ').filter { it.isNotEmpty() }
        words.forEachIndexed { i, w ->
            add("#$w", WORD)
            if (i > 0) add("#${words[i - 1]} $w", WORD)
        }
        val norm = sqrt(v.values.sum()) // the values are counts; their square roots are used below
        return v.mapValues { sqrt(it.value) / norm }
    }

    private fun bucket(s: String): Int {
        var h = -2128831035 // FNV-1a, 32 bit
        for (c in s) h = (h xor c.code) * 16777619
        return (h.toLong() and 0xFFFFFFFFL).rem(dim).toInt()
    }

    companion object {
        private const val WORD = 4

        fun normalise(text: String): String = buildString {
            for (c in Normalizer.normalize(text.lowercase(java.util.Locale.ROOT), Normalizer.Form.NFC)) when (Character.getType(c).toByte()) {
                Character.UPPERCASE_LETTER, Character.LOWERCASE_LETTER, Character.TITLECASE_LETTER, Character.MODIFIER_LETTER, Character.OTHER_LETTER,
                Character.NON_SPACING_MARK, Character.ENCLOSING_MARK, Character.COMBINING_SPACING_MARK,
                Character.DECIMAL_DIGIT_NUMBER, Character.LETTER_NUMBER, Character.OTHER_NUMBER -> append(c)
                Character.FORMAT -> Unit // joiners inside Indian scripts
                else -> append(' ')
            }
        }.split(' ').filter { it.isNotEmpty() }.joinToString(" ", " ", " ")

        /** Kannada or Hindi letters decide the language of the answer; English letters say nothing, so the chosen language stays. */
        fun languageOf(text: String, chosen: Lang): Lang = when {
            text.any { it in '\u0C80'..'\u0CFF' } -> Lang.KN
            text.any { it in '\u0900'..'\u097F' } -> Lang.HI
            else -> chosen
        }

        private fun JSONArray.strings() = List(length(), ::getString)
    }
}
