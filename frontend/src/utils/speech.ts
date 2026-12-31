// Which installed voice reads an answer. Twin of the app's Voices.kt.
import type { Lang } from "./chat";

export type Gender = "female" | "male";
export const RATES = { slow: 0.75, normal: 1, fast: 1.25 };
export type Rate = keyof typeof RATES;

// Browsers do not say whether a voice is male or female. These are the offline voices the Readium Foundation lists for English, Kannada
// and Hindi (github.com/readium/speech, BSD-3-Clause); any other voice stays unlabelled. "knc" and "knd" are missing there; their
// recordings were measured on 31 December 2026: 231 Hz and 109 Hz, against 233-270 Hz (female) and 132-173 Hz (male) for eight listed ones.
const NAMES: Record<Gender, RegExp> = {
  female: /^(Kiyara|Lekha|Soumya|Tara|Isha|Sangeeta|Veena|Microsoft (Kalpana|Heera|Zira) .*)$/,
  male: /^(Neel|Aman|Rishi|Microsoft (Hemant|Ravi|David|Mark) .*)$/,
};
const GOOGLE_IDS: Record<Gender, string[]> = {
  female: ["knf", "knc", "hia", "hic", "ena", "enc", "iob", "iog", "tpc", "tpf", "sfg", "gba", "gbc", "gbg"],
  male: ["knm", "knd", "hid", "hie", "end", "ene", "iol", "iom", "tpd", "rjs", "gbb", "gbd"],
};

export function genderOf(name: string): Gender | null {
  const id = /-x-([a-z]+)-(local|network)$/.exec(name)?.[1];
  return (["female", "male"] as const).find((g) => (id ? GOOGLE_IDS[g].includes(id) : NAMES[g].test(name))) ?? null;
}

/** The voices of one language that work without internet, Indian ones first. Online voices would send the answer to their maker. */
export const voicesOf = (voices: SpeechSynthesisVoice[], lang: Lang) => {
  const tag = (v: SpeechSynthesisVoice) => v.lang.toLowerCase().split(/[-_]/); // Android writes kn_IN
  const foreign = (v: SpeechSynthesisVoice) => (tag(v).includes("in") ? 0 : 1);
  return voices.filter((v) => v.localService && tag(v)[0] === lang).sort((a, b) => foreign(a) - foreign(b));
};

/** The wanted voice, else another one of the same language, never one of another language. */
export function pickVoice(voices: SpeechSynthesisVoice[], lang: Lang, wanted: Gender): SpeechSynthesisVoice | null {
  const own = voicesOf(voices, lang);
  return own.find((v) => genderOf(v.name) === wanted) ?? own.find((v) => genderOf(v.name)) ?? own[0] ?? null;
}

const KVK: Record<Lang, string> = { en: "Krishi Vigyan Kendra", kn: "ಕೃಷಿ ವಿಜ್ಞಾನ ಕೇಂದ್ರ", hi: "कृषि विज्ञान केंद्र" };

/**
 * A written answer the way a person would say it, in sentences; speech pauses and resumes at these, and browsers cut off long texts.
 * Only the sound changes: abbreviations in full, brackets as a short pause, Latin names in Kannada and Hindi brackets left out,
 * telephone numbers digit by digit.
 */
export const spoken = (text: string, lang: Lang) =>
  text
    .replace(/ ?\(([^)]*)\)/g, (_, inside: string) => (inside === "KVK" || (lang !== "en" && /[A-Za-z]/.test(inside)) ? "" : `, ${inside},`))
    .replace(/,(?=\s*([,.;:?!।]|$))/gm, "")
    .replace(/e\.g\./g, "for example")
    .replace(/KVK/g, KVK[lang])
    .replace(/\d+(-\d+)+/g, (n) => n.split("-").map((g) => [...g].join(" ")).join(", "))
    .replace(/([.?!।])\s+/g, "$1\n")
    .split("\n").map((s) => s.replace(/^•\s*/, "").trim()).filter(Boolean);
