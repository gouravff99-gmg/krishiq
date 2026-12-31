import { useEffect, useRef, useState } from "react";
import { useSpeaker } from "../hooks/useSpeaker";
import { ChatEngine, LANGS, languageOf, lastScan, type Lang } from "../utils/chat";
import { RATES, type Gender, type Rate } from "../utils/speech";
import { Icon } from "./Icon";
import { SpeakButton, VoiceSettings } from "./VoiceSettings";

type Message = { text: string; mine: boolean; lang: Lang; choose?: boolean };
// Not in TypeScript's DOM types; Chrome, Edge and Safari have it, Firefox does not, Brave has it but blocks it.
type Recogniser = {
  lang: string; interimResults: boolean; start(): void; abort(): void;
  onresult: (e: { results: ArrayLike<ArrayLike<{ transcript: string }>> }) => void;
  onerror: (e: { error: string }) => void; onend: () => void;
};
const speechApi = () => {
  const w = window as unknown as Record<string, (new () => Recogniser) | undefined>;
  return w.SpeechRecognition ?? w.webkitSpeechRecognition;
};

const MAX = 300;
const LANG_KEY = "krishik-chat-lang";
const VOICE_KEY = "krishik-chat-voice";
const RATE_KEY = "krishik-chat-rate";
const firstRate = () => (Object.keys(RATES) as Rate[]).find((r) => r === localStorage.getItem(RATE_KEY)) ?? "normal";
const firstLang = (): Lang => {
  const wanted = localStorage.getItem(LANG_KEY) ?? navigator.language.slice(0, 2);
  return LANGS.find((l) => l.id === wanted)?.id ?? "en";
};

export function ChatWidget() {
  const [open, setOpen] = useState(false);
  const [engine, setEngine] = useState<ChatEngine | null>(null);
  const [failed, setFailed] = useState(false);
  const [lang, setLang] = useState<Lang>(firstLang);
  const [messages, setMessages] = useState<Message[]>([]);
  const [text, setText] = useState("");
  const [listening, setListening] = useState(false);
  const [note, setNote] = useState<string | null>(null);
  const [gender, setGender] = useState<Gender>(() => (localStorage.getItem(VOICE_KEY) === "male" ? "male" : "female"));
  const [rate, setRate] = useState<Rate>(firstRate);
  const [tuning, setTuning] = useState(false);
  const speaker = useSpeaker((problem, l) => setNote(engine!.phrase(problem, l)));
  const topic = useRef<string | null>(null);
  const pending = useRef("what");
  const recogniser = useRef<Recogniser | null>(null);
  const end = useRef<HTMLDivElement>(null);
  const input = useRef<HTMLInputElement>(null);

  useEffect(() => {
    if (!open || engine) return;
    setFailed(false);
    ChatEngine.load().then(setEngine, () => setFailed(true));
  }, [open, engine]);
  // braces matter: newer browsers return a Promise here, and React would call it as a clean-up function
  useEffect(() => { end.current?.scrollIntoView?.({ block: "nearest" }); }, [messages, engine]);
  useEffect(() => { if (open && engine) input.current?.focus(); }, [open, engine]);
  useEffect(() => () => recogniser.current?.abort(), []);
  useEffect(() => { if (speaker.now) recogniser.current?.abort(); }, [speaker.now]); // the microphone must not hear the answer

  const choose = (l: Lang) => {
    recogniser.current?.abort();
    speaker.stop();
    localStorage.setItem(LANG_KEY, l);
    setLang(l);
    setNote(null);
  };

  /** A new voice or speed is heard from the next tap on. */
  const tune = (key: string, value: string) => {
    speaker.stop();
    localStorage.setItem(key, value);
  };
  const close = () => {
    recogniser.current?.abort();
    speaker.stop();
    setTuning(false);
    setOpen(false);
  };

  const ask = (question: string) => {
    const q = question.trim().slice(0, MAX);
    if (!q || !engine) return;
    const l = languageOf(q, lang);
    const r = engine.reply(q, l, topic.current, lastScan.current);
    topic.current = r.topic;
    if (r.choose) pending.current = engine.understand(q).ask;
    speaker.stop();
    setMessages((m) => [...m, { text: q, mine: true, lang: l }, { text: r.text, mine: false, lang: l, choose: r.choose }]);
    setText("");
    setNote(null);
  };

  const pick = (disease: string, l: Lang) => {
    if (!engine) return;
    topic.current = disease;
    speaker.stop();
    setMessages((m) => [...m, { text: engine.name(disease, l), mine: true, lang: l }, { text: engine.explain(disease, pending.current, l), mine: false, lang: l }]);
  };

  const listen = () => {
    if (!engine) return;
    if (listening) return recogniser.current?.abort();
    const Api = speechApi();
    if (!Api) return setNote(engine.phrase("web_voice_missing", lang));
    speaker.stop(); // or the microphone hears it
    const r = new Api();
    r.lang = LANGS.find((l) => l.id === lang)!.speech;
    r.interimResults = true;
    r.onresult = (e) => setText(Array.from(e.results, (x) => x[0].transcript).join("").slice(0, MAX));
    r.onerror = (e) => {
      if (e.error === "aborted") return;
      setNote(engine.phrase(e.error === "no-speech" ? "voice_not_heard" : e.error === "not-allowed" ? "web_voice_permission" : "web_voice_missing", lang));
    };
    r.onend = () => { setListening(false); input.current?.focus(); };
    recogniser.current = r;
    setNote(engine.phrase("web_voice_note", lang));
    setListening(true);
    r.start();
  };

  const sick = engine?.diseases.filter((d) => d !== "healthy") ?? [];

  if (!open)
    return (
      <button type="button" onClick={() => setOpen(true)}
        className="fixed bottom-5 right-5 z-20 flex min-h-14 items-center gap-2 rounded-full bg-field-800 px-5 text-base font-semibold text-white shadow-lg hover:bg-field-700">
        <Icon d={["M4 5.5h16v11h-9l-4.5 3.5v-3.5H4z", "M8 9.5h8", "M8 12.5h5"]} />
        Ask · ಕೇಳಿ · पूछें
      </button>
    );

  return (
    <section role="dialog" aria-label="Assistant" onKeyDown={(e) => e.key === "Escape" && close()}
      className="fixed inset-x-0 bottom-0 z-20 flex h-[min(85dvh,640px)] flex-col rounded-t-2xl border border-line bg-paper shadow-2xl sm:inset-x-auto sm:bottom-5 sm:right-5 sm:w-[410px] sm:rounded-2xl">
      <header className="flex items-center justify-between gap-2 border-b border-line px-3 py-2">
        <div className="flex gap-1" role="group" aria-label="Language">
          {LANGS.map((l) => (
            <button key={l.id} type="button" lang={l.id} aria-pressed={l.id === lang} onClick={() => choose(l.id)}
              className={`min-h-11 rounded-md px-3 text-sm font-semibold ${l.id === lang ? "bg-field-800 text-white" : "text-ink-soft hover:bg-field-100"}`}>
              {l.label}
            </button>
          ))}
        </div>
        <div className="flex">
          <button type="button" onClick={() => setTuning(!tuning)} disabled={!engine} aria-expanded={tuning} aria-label={engine?.phrase("voice_settings", lang) ?? "Voice settings"}
            className={`grid size-11 place-items-center rounded-md ${tuning ? "bg-field-100 text-field-800" : "text-ink-soft hover:bg-field-100"}`}>
            <Icon d={["M4 7h8", "M17 7h3", "M12 7a2.5 2.5 0 1 0 5 0a2.5 2.5 0 1 0-5 0", "M4 17h3", "M12 17h8", "M7 17a2.5 2.5 0 1 0 5 0a2.5 2.5 0 1 0-5 0"]} />
          </button>
          <button type="button" onClick={close} aria-label="Close assistant" className="grid size-11 place-items-center rounded-md text-ink-soft hover:bg-field-100">
            <Icon d={["M6 6l12 12", "M18 6L6 18"]} />
          </button>
        </div>
      </header>
      {tuning && engine && (
        <VoiceSettings engine={engine} lang={lang} speaker={speaker} rate={rate} gender={gender}
          onGender={(g) => { tune(VOICE_KEY, g); setGender(g); }} onRate={(r) => { tune(RATE_KEY, r); setRate(r); }} />
      )}

      <div className="flex-1 space-y-3 overflow-y-auto p-4" role="log" aria-live="polite">
        {failed && <p role="alert" className="rounded-lg bg-alert-100 p-3 text-sm text-alert-700">The assistant could not be loaded. Reload the page.</p>}
        {!engine && !failed && <p role="status" className="text-sm text-ink-mute">…</p>}
        {engine && (
          <div>
            <Bubble text={engine.phrase("welcome", lang)} lang={lang} />
            <SpeakButton engine={engine} lang={lang} speaker={speaker} rate={rate} gender={gender} id="welcome" text={engine.phrase("welcome", lang)} />
          </div>
        )}
        {engine && messages.length === 0 && (
          <Chips items={["try_1", "try_2", "try_3"].map((id) => engine.phrase(id, lang))} onPick={ask} />
        )}
        {engine && messages.map((m, i) => (
          <div key={i} className="space-y-2">
            <Bubble {...m} />
            {!m.mine && <SpeakButton engine={engine} lang={m.lang} speaker={speaker} rate={rate} gender={gender} id={`${i}`}
              text={m.choose ? [m.text, ...sick.map((d) => engine.name(d, m.lang))].join("\n") : m.text} />}
            {m.choose && <Chips items={sick.map((d) => engine.name(d, m.lang))} onPick={(_, n) => pick(sick[n], m.lang)} />}
          </div>
        ))}
        <div ref={end} />
      </div>

      {note && <p role="status" className="px-4 pb-2 text-sm text-caution-700">{note}</p>}
      <form onSubmit={(e) => { e.preventDefault(); ask(text); }} className="flex items-center gap-2 border-t border-line p-3">
        <input ref={input} value={text} onChange={(e) => setText(e.target.value)} maxLength={MAX} aria-label="Your question" disabled={!engine}
          placeholder={engine?.phrase(listening ? "listening" : "hint", lang)}
          className="min-h-12 min-w-0 flex-1 rounded-xl border border-ink-mute bg-surface px-4 text-base" />
        <button type="button" onClick={listen} disabled={!engine} aria-pressed={listening} aria-label={listening ? "Stop listening" : "Ask by voice"}
          className={`grid size-12 shrink-0 place-items-center rounded-xl ${listening ? "animate-pulse bg-alert-700 text-white" : "text-field-800 hover:bg-field-100"}`}>
          <Icon d={["M12 3.5a2.8 2.8 0 0 0-2.8 2.8v5.2a2.8 2.8 0 0 0 5.6 0V6.3A2.8 2.8 0 0 0 12 3.5z", "M6 11.5a6 6 0 0 0 12 0", "M12 17.5v3", "M9 20.5h6"]} />
        </button>
        <button type="submit" disabled={!engine || !text.trim()} aria-label="Send question"
          className="grid size-12 shrink-0 place-items-center rounded-xl bg-field-800 text-white disabled:opacity-40">
          <Icon d={["M4 12l16-7.5-5 15.5-3.5-6z", "M11.5 14L20 4.5"]} />
        </button>
      </form>
    </section>
  );
}

const Bubble = ({ text, mine, lang }: { text: string; mine?: boolean; lang: Lang }) => (
  <p lang={lang} className={`w-fit max-w-[90%] whitespace-pre-line rounded-2xl px-4 py-2.5 text-[0.95rem] leading-relaxed ${mine ? "ml-auto bg-field-800 text-white" : "border border-line bg-surface text-ink"}`}>
    {text}
  </p>
);

const Chips = ({ items, onPick }: { items: string[]; onPick: (text: string, index: number) => void }) => (
  <div className="flex flex-wrap gap-2">
    {items.map((t, n) => (
      <button key={t} type="button" onClick={() => onPick(t, n)} className="min-h-11 rounded-full border border-field-600 px-4 text-sm font-medium text-field-800 hover:bg-field-100">
        {t}
      </button>
    ))}
  </div>
);
