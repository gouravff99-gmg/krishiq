// The assistant's engine: understands a question in Kannada, Hindi or English and picks a prepared answer. It writes no text of
// its own. Twin of ml/chat/engine.py and the app's ChatEngine.kt; chat.test.ts compares it with the Python version.

export type Lang = "en" | "kn" | "hi";
export const LANGS: { id: Lang; label: string; speech: string }[] = [
  { id: "en", label: "English", speech: "en-IN" },
  { id: "kn", label: "ಕನ್ನಡ", speech: "kn-IN" },
  { id: "hi", label: "हिन्दी", speech: "hi-IN" },
];

type Texts = Record<Lang, string>;
type Disease = { name: string; what: string; cause: string; act: string[] };
export type Answers = { phrases: Record<string, Texts>; answers: Record<string, Texts>; diseases: Record<string, Record<Lang, Disease>> };
type Head = { labels: string[]; scale: number; bias: number[] };
export type ChatModel = {
  dim: number; min_ask: number; min_topic: number; sure_topic: number;
  about_disease: string[]; other_crops: string[]; sugarcane: string[]; topic: Head; ask: Head;
};
export type Scan = { status: "reliable" | "uncertain" | "unsupported" | "invalid_image"; disease: string | null; percent: number };
export type Reply = { text: string; topic: string | null; choose?: boolean };

/** The last photo result on this page, for "explain my last photo". Set by usePrediction, gone when the page is closed. */
export const lastScan: { current: Scan | null } = { current: null };

export function normalise(text: string): string {
  const kept = text.toLowerCase().normalize("NFC").replace(/\p{Cf}/gu, "").replace(/[^\p{L}\p{M}\p{N}]/gu, " ");
  return ` ${kept.split(/\s+/).filter(Boolean).join(" ")} `;
}

/** Kannada or Hindi letters decide the language of the answer; English letters say nothing, so the chosen language stays. */
export const languageOf = (text: string, chosen: Lang): Lang =>
  /[\u0C80-\u0CFF]/.test(text) ? "kn" : /[\u0900-\u097F]/.test(text) ? "hi" : chosen;

export class ChatEngine {
  readonly diseases: string[];
  private model: ChatModel;
  private weights: Int8Array;
  private texts: Answers;

  constructor(model: ChatModel, weights: Int8Array, texts: Answers) {
    this.model = model;
    this.weights = weights;
    this.texts = texts;
    if (weights.length !== (model.topic.labels.length + model.ask.labels.length) * model.dim) throw new Error("chat model size");
    this.diseases = Object.keys(texts.diseases);
  }

  static async load(base = "/chat"): Promise<ChatEngine> {
    const get = async (name: string) => {
      const r = await fetch(`${base}/${name}`);
      if (!r.ok) throw new Error(`${name}: ${r.status}`);
      return r;
    };
    const [model, weights, answers] = await Promise.all([get("model.json"), get("model.bin"), get("answers.json")]);
    return new ChatEngine(await model.json(), new Int8Array(await weights.arrayBuffer()), await answers.json());
  }

  name = (disease: string, lang: Lang) => this.texts.diseases[disease][lang].name;
  phrase = (id: string, lang: Lang) => this.texts.phrases[id][lang];

  understand(text: string): { ask: string; topic: string | null } {
    const m = this.model;
    const t = normalise(text);
    const words = t.trim().split(" ");
    if (words.some((w) => m.other_crops.includes(w)) && !words.some((w) => m.sugarcane.includes(w))) return { ask: "other", topic: null };
    const f = this.features(t, words.filter(Boolean));
    const ask = this.best(m.ask, m.topic.labels.length * m.dim, f);
    const topic = this.best(m.topic, 0, f);
    const sure = topic.label !== "none" && topic.p >= m.sure_topic;
    if (ask.p < m.min_ask && !sure) return { ask: "unsure", topic: null };
    const about = m.about_disease.includes(ask.label);
    if (!about && !sure) return { ask: ask.label, topic: null };
    return { ask: about ? ask.label : "act", topic: topic.label !== "none" && topic.p >= m.min_topic ? topic.label : null };
  }

  /** `before`: the disease the conversation was about, so "what should I do?" needs no name. */
  reply(text: string, lang: Lang, before: string | null, scan: Scan | null): Reply {
    const { ask, topic: named } = this.understand(text);
    if (ask === "unsure") return { text: this.phrase("unsure", lang), topic: before };
    if (ask === "result") return this.about(scan, lang);
    if (ask === "offline") return { text: this.phrase("web_offline", lang), topic: before };
    if (!this.model.about_disease.includes(ask)) return { text: this.texts.answers[ask][lang], topic: before };
    const topic = named ?? before ?? (scan?.status === "reliable" ? scan.disease : null);
    if (!topic) return ask === "dose" ? { text: this.texts.answers.dose[lang], topic: null } : { text: this.phrase("which", lang), topic: null, choose: true };
    const body = this.explain(topic, ask, lang);
    return { text: named || before ? body : `${this.phrase("about_scan", lang)}\n${body}`, topic };
  }

  explain(topic: string, ask: string, lang: Lang): string {
    const d = this.texts.diseases[topic][lang];
    const steps = d.act.map((s) => `• ${s}`).join("\n");
    const body =
      ask === "cause" ? d.cause || this.phrase("no_cause", lang)
      : ask === "act" ? steps + (topic === "healthy" ? "" : `\n\n${this.phrase("confirm", lang)}`)
      : ask === "dose" ? `${this.texts.answers.dose[lang]}\n\n${steps}`
      : d.what;
    return `${d.name}\n${body}`;
  }

  private about(scan: Scan | null, lang: Lang): Reply {
    if (!scan) return { text: this.phrase("no_scan", lang), topic: null };
    const known = scan.disease && this.texts.diseases[scan.disease] ? this.name(scan.disease, lang) : null;
    if (known && scan.status === "reliable")
      return { text: this.phrase("scan_reliable", lang).replace("{name}", known).replace("{percent}", String(scan.percent)), topic: scan.disease };
    // an uncertain guess is not kept as the topic: no advice may follow from it
    if (known && scan.status === "uncertain") return { text: this.phrase("scan_uncertain", lang).replace("{name}", known), topic: null };
    return { text: this.phrase("scan_other", lang), topic: null };
  }

  private bucket(s: string): number {
    let h = 2166136261; // FNV-1a, 32 bit
    for (let i = 0; i < s.length; i++) h = Math.imul(h ^ s.charCodeAt(i), 16777619);
    return (h >>> 0) % this.model.dim;
  }

  private features(t: string, words: string[]): Map<number, number> {
    const v = new Map<number, number>();
    const add = (s: string, n: number) => v.set(this.bucket(s), (v.get(this.bucket(s)) ?? 0) + n);
    for (const n of [2, 3, 4]) for (let i = 0; i + n <= t.length; i++) add(t.slice(i, i + n), 1);
    words.forEach((w, i) => {
      add(`#${w}`, 4);
      if (i) add(`#${words[i - 1]} ${w}`, 4);
    });
    const norm = Math.sqrt([...v.values()].reduce((a, b) => a + b, 0)) || 1;
    return new Map([...v].map(([k, n]) => [k, Math.sqrt(n) / norm]));
  }

  private best(h: Head, offset: number, f: Map<number, number>): { label: string; p: number } {
    const z = h.labels.map((_, c) => {
      let s = 0;
      for (const [i, v] of f) s += this.weights[offset + c * this.model.dim + i] * v;
      return s * h.scale + h.bias[c];
    });
    const top = Math.max(...z);
    return { label: h.labels[z.indexOf(top)], p: 1 / z.reduce((a, x) => a + Math.exp(x - top), 0) };
  }
}
