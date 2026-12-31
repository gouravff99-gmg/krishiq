import { useCallback, useEffect, useReducer, useRef, useState } from "react";
import type { Lang } from "../utils/chat";
import { pickVoice, spoken, type Gender } from "../utils/speech";

export type SpeakProblem = "web_speak_unsupported" | "web_speak_missing" | "speak_failed";
type State = "loading" | "speaking" | "paused";
type Job = { id: string; lang: Lang; parts: string[]; voice: SpeechSynthesisVoice; rate: number; at: number };

const installed = () => window.speechSynthesis?.getVoices() ?? [];
const START_LIMIT_MS = 10_000; // a broken voice may report nothing at all

/**
 * Reads one text at a time with the offline voices of this device. Pausing cancels and resuming starts again at the same sentence, because
 * the browser's own pause() ends the speech on Android.
 */
export function useSpeaker(onProblem: (problem: SpeakProblem, lang: Lang) => void) {
  const [now, setNow] = useState<{ id: string; state: State } | null>(null);
  const [, voicesArrived] = useReducer((n: number) => n + 1, 0);
  const job = useRef<Job | null>(null);
  // the utterances being read; events of older ones arrive late and are ignored. Chrome also drops events of unreferenced ones.
  const run = useRef<SpeechSynthesisUtterance[] | null>(null);
  const timer = useRef(0);

  const halt = useCallback(() => {
    clearTimeout(timer.current);
    run.current = null;
    window.speechSynthesis?.cancel();
  }, []);
  const stop = () => {
    halt();
    job.current = null;
    setNow(null);
  };
  const pause = useCallback(() => {
    if (!run.current || !job.current) return;
    halt();
    setNow({ id: job.current.id, state: "paused" });
  }, [halt]);

  const say = (j: Job) => {
    halt();
    const from = j.at;
    const fail = (problem: SpeakProblem) => { stop(); onProblem(problem, j.lang); };
    const wait = () => { timer.current = window.setTimeout(() => fail("speak_failed"), START_LIMIT_MS); };
    const mine = j.parts.slice(from).map((text, n, all) => {
      const u = new SpeechSynthesisUtterance(text);
      u.voice = j.voice;
      u.lang = j.voice.lang;
      u.rate = j.rate;
      u.onstart = () => {
        if (run.current !== mine) return;
        clearTimeout(timer.current);
        j.at = from + n;
        setNow({ id: j.id, state: "speaking" });
      };
      u.onend = () => {
        if (run.current !== mine) return;
        if (n === all.length - 1) stop();
        else wait();
      };
      u.onerror = () => { if (run.current === mine) fail("speak_failed"); };
      return u;
    });
    job.current = j;
    run.current = mine;
    setNow({ id: j.id, state: "loading" });
    wait();
    mine.forEach((u) => window.speechSynthesis.speak(u));
  };

  /** Play, pause or resume. A tap while the voice is still starting changes nothing. */
  const toggle = (id: string, text: string, lang: Lang, gender: Gender, rate: number) => {
    if (now?.id === id && job.current) {
      if (now.state === "speaking") pause();
      else if (now.state === "paused") say(job.current);
      return;
    }
    stop();
    const voice = pickVoice(installed(), lang, gender);
    if (voice) say({ id, lang, parts: spoken(text, lang), voice, rate, at: 0 });
    else onProblem(window.speechSynthesis ? "web_speak_missing" : "web_speak_unsupported", lang);
  };

  useEffect(() => {
    const synth = window.speechSynthesis as SpeechSynthesis | undefined;
    const onHide = () => { if (document.visibilityState === "hidden") pause(); };
    synth?.addEventListener?.("voiceschanged", voicesArrived); // Chrome and Edge load their voices after the page
    document.addEventListener("visibilitychange", onHide);
    return () => {
      synth?.removeEventListener?.("voiceschanged", voicesArrived);
      document.removeEventListener("visibilitychange", onHide);
      halt();
    };
  }, [halt, pause]);

  return { now, voices: installed(), toggle, stop };
}
export type Speaker = ReturnType<typeof useSpeaker>;
