package com.krishiq.edge.chat

import java.util.Locale

enum class Gender { FEMALE, MALE }

enum class Rate(val value: Float) { SLOW(0.75f), NORMAL(1f), FAST(1.25f) }

/** A voice that is installed on the phone and works without internet. */
data class PhoneVoice(val name: String, val locale: Locale)

/**
 * Android does not say whether a voice is male or female. These are Google's voices as listed by the Readium Foundation
 * (github.com/readium/speech, BSD-3-Clause); any other voice stays unlabelled. "knc" and "knd" are missing there; their
 * recordings were measured on 31 December 2026: 231 Hz and 109 Hz, against 233-270 Hz (female) and 132-173 Hz (male) for eight listed ones. Twin of frontend/src/utils/speech.ts.
 */
private val GOOGLE_VOICES = mapOf(
    Gender.FEMALE to setOf("knf", "knc", "hia", "hic", "ena", "enc", "iob", "iog", "tpc", "tpf", "sfg", "gba", "gbc", "gbg"),
    Gender.MALE to setOf("knm", "knd", "hid", "hie", "end", "ene", "iol", "iom", "tpd", "rjs", "gbb", "gbd"),
)
private val GOOGLE_NAME = Regex("[a-z]{2}-[a-z]{2}-x-([a-z]+)-local")

fun genderOf(name: String): Gender? {
    val id = GOOGLE_NAME.matchEntire(name)?.groupValues?.get(1) ?: return null
    return Gender.entries.find { id in GOOGLE_VOICES.getValue(it) }
}

/** The voices of one language, Indian ones first. Engines write "kn-IN" or "kan-IND", so the three-letter codes are compared. */
fun voicesOf(voices: List<PhoneVoice>, lang: Lang): List<PhoneVoice> {
    val wanted = Locale.forLanguageTag(lang.speech).isO3Language
    return voices.filter { v -> runCatching { v.locale.isO3Language }.getOrNull() == wanted }
        .sortedBy { v -> runCatching { v.locale.isO3Country }.getOrNull() != "IND" }
}

/** The wanted voice, else another one of the same language, never one of another language. */
fun pickVoice(voices: List<PhoneVoice>, lang: Lang, wanted: Gender): PhoneVoice? {
    val own = voicesOf(voices, lang)
    return own.find { genderOf(it.name) == wanted } ?: own.find { genderOf(it.name) != null } ?: own.firstOrNull()
}

private val KVK = mapOf(Lang.EN to "Krishi Vigyan Kendra", Lang.KN to "ಕೃಷಿ ವಿಜ್ಞಾನ ಕೇಂದ್ರ", Lang.HI to "कृषि विज्ञान केंद्र")
private val LATIN = Regex("[A-Za-z]")

/**
 * A written answer the way a person would say it, in sentences; speech pauses and resumes at these. Only the sound changes:
 * abbreviations in full, brackets as a short pause, Latin names in Kannada and Hindi brackets left out, telephone numbers digit by digit.
 */
fun spoken(text: String, lang: Lang): List<String> = text
    .replace(Regex(" ?\\(([^)]*)\\)")) { m -> m.groupValues[1].let { if (it == "KVK" || (lang != Lang.EN && LATIN.containsMatchIn(it))) "" else ", $it," } }
    .replace(Regex(",(?=\\s*([,.;:?!।]|$))", RegexOption.MULTILINE), "")
    .replace("e.g.", "for example")
    .replace("KVK", KVK.getValue(lang))
    .replace(Regex("\\d+(-\\d+)+")) { m -> m.value.split("-").joinToString { it.toList().joinToString(" ") } }
    .split(Regex("\n|(?<=[.?!।])\\s+")).map { it.trim().removePrefix("•").trim() }.filter { it.isNotEmpty() }
