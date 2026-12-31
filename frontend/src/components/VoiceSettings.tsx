import type { Speaker } from "../hooks/useSpeaker";
import type { ChatEngine, Lang } from "../utils/chat";
import { genderOf, pickVoice, RATES, voicesOf, type Gender, type Rate } from "../utils/speech";
import { Icon } from "./Icon";

const SPEAKER = ["M4 9.5v5h3.5l4.5 4v-13l-4.5 4z", "M15.5 9a4.2 4.2 0 0 1 0 6", "M18 6.5a7.8 7.8 0 0 1 0 11"];

type Shared = { engine: ChatEngine; lang: Lang; speaker: Speaker; rate: Rate };

/** Reads a text aloud; while it is read, the same button pauses and resumes, and a second one stops. */
export function SpeakButton({ engine, lang, speaker, rate, id, text, gender, label = "speak" }: Shared & { id: string; text: string; gender: Gender; label?: "speak" | "preview" }) {
  const state = speaker.now?.id === id ? speaker.now.state : null;
  const look = "flex min-h-11 items-center gap-1.5 rounded-full px-3 text-sm font-semibold text-field-800 hover:bg-field-100";
  return (
    <div className="flex gap-1" aria-live="off" lang={lang}>
      <button type="button" aria-disabled={state === "loading"} onClick={() => speaker.toggle(id, text, lang, gender, RATES[rate])}
        className={`${look} ${state === "speaking" ? "bg-field-100" : ""}`}>
        <span className={state === "speaking" || state === "loading" ? "animate-pulse" : ""}>
          <Icon d={state === "speaking" ? ["M9 6v12", "M15 6v12"] : state === "paused" ? ["M8 5.5v13l10.5-6.5z"] : SPEAKER} />
        </span>
        {engine.phrase(state === "speaking" ? "pause" : state === "paused" ? "resume" : state === "loading" ? "speak_wait" : label, lang)}
      </button>
      {state && (
        <button type="button" onClick={speaker.stop} className={look}>
          <Icon d={["M7 7h10v10H7z"]} />
          {engine.phrase("stop", lang)}
        </button>
      )}
    </div>
  );
}

export function VoiceSettings({ gender, onGender, onRate, ...shared }: Shared & { gender: Gender; onGender: (g: Gender) => void; onRate: (r: Rate) => void }) {
  const { engine, lang, speaker, rate } = shared;
  const own = voicesOf(speaker.voices, lang);
  const used = pickVoice(speaker.voices, lang, gender);
  const usedGender = used && genderOf(used.name);
  const say = (id: string) => engine.phrase(id, lang);
  const preview = (g: Gender) => <SpeakButton {...shared} id={`preview-${g}`} text={say("preview_text")} gender={g} label="preview" />;
  return (
    <section aria-label={say("voice_settings")} lang={lang} className="max-h-[55%] shrink-0 space-y-3 overflow-y-auto border-b border-line bg-surface p-4 text-sm">
      <fieldset>
        <legend className="font-semibold">{say("voice")}</legend>
        {(["female", "male"] as const).map((g) => {
          const there = own.some((v) => genderOf(v.name) === g);
          return (
            <div key={g} className="flex min-h-12 flex-wrap items-center justify-between gap-x-2">
              <label className={`flex min-h-11 items-center gap-2.5 text-base ${there ? "" : "text-ink-mute"}`}>
                <input type="radio" name="voice" checked={usedGender === g} disabled={!there} onChange={() => onGender(g)} className="size-5 accent-field-800" />
                {say(g)}
              </label>
              {there ? preview(g) : <span className="text-ink-mute">{say("voice_absent")}</span>}
            </div>
          );
        })}
        {used && !usedGender && (
          <div className="flex min-h-12 flex-wrap items-center justify-between gap-x-2">
            <span className="text-base">{say("voice_unnamed")}</span>
            {preview(gender)}
            <p className="w-full text-ink-soft">{say("voice_unnamed_note")}</p>
          </div>
        )}
      </fieldset>
      {!used && <p className="text-caution-700">{say(window.speechSynthesis ? "web_speak_missing" : "web_speak_unsupported")}</p>}
      <fieldset>
        <legend className="mb-1 font-semibold">{say("speed")}</legend>
        <div className="flex gap-1">
          {(Object.keys(RATES) as Rate[]).map((r) => (
            <label key={r} className={`flex min-h-11 flex-1 cursor-pointer items-center justify-center rounded-md px-3 font-semibold has-focus-visible:outline-2 has-focus-visible:outline-offset-2 has-focus-visible:outline-field-600 ${r === rate ? "bg-field-800 text-white" : "border border-line text-ink-soft hover:bg-field-100"}`}>
              <input type="radio" name="rate" checked={r === rate} onChange={() => onRate(r)} className="sr-only" />
              {say(r)}
            </label>
          ))}
        </div>
      </fieldset>
    </section>
  );
}
