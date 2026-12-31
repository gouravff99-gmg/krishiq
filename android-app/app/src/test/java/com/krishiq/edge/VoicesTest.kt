package com.krishiq.edge

import com.krishiq.edge.chat.Gender
import com.krishiq.edge.chat.Lang
import com.krishiq.edge.chat.PhoneVoice
import com.krishiq.edge.chat.genderOf
import com.krishiq.edge.chat.pickVoice
import com.krishiq.edge.chat.spoken
import org.junit.Assert.assertEquals
import org.junit.Assert.assertNull
import org.junit.Test
import java.util.Locale

class VoicesTest {
    private val female = PhoneVoice("kn-in-x-knc-local", Locale.forLanguageTag("kn-IN"))
    private val male = PhoneVoice("kn-in-x-knd-local", Locale.forLanguageTag("kn-IN"))
    private val alias = PhoneVoice("kn-IN-language", Locale.forLanguageTag("kn-IN"))
    private val samsung = PhoneVoice("hin-IND-default", Locale.Builder().setLanguage("hin").setRegion("IN").build()) // some engines use three-letter codes
    private val american = PhoneVoice("en-us-x-iom-local", Locale.US)
    private val indian = PhoneVoice("en-in-x-ene-local", Locale.forLanguageTag("en-IN"))

    @Test fun `a voice is labelled male or female only when the list knows it`() {
        assertEquals(listOf(Gender.FEMALE, Gender.MALE, null, null), listOf(female, male, alias, samsung).map { genderOf(it.name) })
        assertNull(genderOf("kn-in-x-new-local"))
    }

    @Test fun `the wanted voice, else another one of the same language, never another language`() {
        val all = listOf(alias, american, indian, female, male, samsung)
        assertEquals(male, pickVoice(all, Lang.KN, Gender.MALE))
        assertEquals(female, pickVoice(all - male, Lang.KN, Gender.MALE))
        assertEquals(alias, pickVoice(listOf(alias), Lang.KN, Gender.MALE))
        assertEquals(samsung, pickVoice(all, Lang.HI, Gender.FEMALE))
        assertEquals(indian, pickVoice(all, Lang.EN, Gender.MALE))
        assertNull(pickVoice(listOf(american, samsung, PhoneVoice("odd", Locale.forLanguageTag("zz-QQ"))), Lang.KN, Gender.MALE))
    }

    @Test fun `abbreviations, brackets and phone numbers are said the way a person would`() {
        assertEquals(listOf("Ask your Krishi Vigyan Kendra, or call 1 8 0 0, 1 8 0, 1 5 5 1."), spoken("Ask your KVK, or call 1800-180-1551.", Lang.EN))
        assertEquals(listOf("your Krishi Vigyan Kendra, or seed, for example heat-treated."), spoken("your Krishi Vigyan Kendra (KVK), or seed (e.g. heat-treated).", Lang.EN))
        assertEquals(listOf("ಶಿಲೀಂಧ್ರ.", "ನಿಮ್ಮ ಕೃಷಿ ವಿಜ್ಞಾನ ಕೇಂದ್ರ ಕೇಳಿ"), spoken("ಶಿಲೀಂಧ್ರ (F. sacchari, F. proliferatum ಸೇರಿ). ನಿಮ್ಮ KVK ಕೇಳಿ", Lang.KN))
        assertEquals(listOf("सूखी पत्ती, अक्सर सामान्य"), spoken("सूखी पत्ती (अक्सर सामान्य)", Lang.HI))
    }

    @Test fun `an answer is split at sentences and lines, without bullets`() =
        assertEquals(listOf("Red rot", "Dig it out.", "Burn it.", "यह करें।", "फिर देखें"), spoken("Red rot\n• Dig it out. Burn it.\n\n• यह करें। फिर देखें", Lang.EN))
}
