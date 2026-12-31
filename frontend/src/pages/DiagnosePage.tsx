import { useEffect, useState } from "react";
import { PrioritySection } from "../components/PrioritySection";
import { ResultPanel } from "../components/ResultPanel";
import { UploadPanel } from "../components/UploadPanel";
import { usePrediction } from "../hooks/usePrediction";

const OUTCOMES = [
  ["Reliable", "A supported condition, with calibrated confidence and next steps."],
  ["Uncertain", "Too close to call — KRISHIK shows the leading possibilities and says so."],
  ["Not sugarcane", "KRISHIK does not recognise sugarcane in the photo."],
  ["Unusable", "Too blurry, dark or small to analyse."],
] as const;

export function DiagnosePage() {
  const [file, setFile] = useState<File | null>(null);
  const [previewUrl, setPreviewUrl] = useState<string | null>(null);
  const { state, analyze, reset } = usePrediction();

  useEffect(() => {
    if (!file) return setPreviewUrl(null);
    const url = URL.createObjectURL(file);
    setPreviewUrl(url);
    return () => URL.revokeObjectURL(url);
  }, [file]);

  const select = (f: File) => {
    reset();
    setFile(f);
  };

  return (
    <div className="mx-auto max-w-6xl px-5 py-10 sm:py-14">
      <div className="max-w-2xl">
        <p className="text-sm font-semibold uppercase tracking-wider text-field-700">Sugarcane disease detection</p>
        <h1 className="mt-2 font-display text-4xl font-semibold leading-[1.1] tracking-tight text-field-900 sm:text-5xl">
          Check a sugarcane leaf from a single photo.
        </h1>
        <p className="mt-4 text-base leading-relaxed text-ink-soft">
          KRISHIK identifies common sugarcane leaf diseases and tells you honestly when it is not sure.
          When it is unsure, it shows the leading possibilities instead of a diagnosis.
        </p>
      </div>

      <div className="mt-10 grid items-start gap-6 lg:grid-cols-2">
        <UploadPanel
          file={file}
          previewUrl={previewUrl}
          busy={state.phase === "loading"}
          onSelect={select}
          onClear={() => {
            reset();
            setFile(null);
          }}
          onAnalyze={() => file && analyze(file)}
        />

        {state.phase === "done" && previewUrl ? (
          <ResultPanel result={state.result} previewUrl={previewUrl} />
        ) : (
          <section className="rounded-2xl border border-line bg-surface p-5 sm:p-6" aria-live="polite">
            <h2 className="mb-4 font-display text-lg font-semibold text-field-900">2 · Result</h2>
            {state.phase === "loading" && (
              <div className="space-y-3" role="status">
                <p className="text-sm text-ink-soft">Checking image quality, running the model and computing the explanation…</p>
                <div className="h-2 overflow-hidden rounded-full bg-line">
                  <div className="h-full w-1/3 animate-[slide_1.2s_ease-in-out_infinite] rounded-full bg-field-600" />
                </div>
              </div>
            )}
            {state.phase === "error" && (
              <div role="alert" className="rounded-lg bg-alert-100 p-4 text-sm text-alert-700">
                <p className="font-semibold">{state.title}</p>
                <p className="mt-1">{state.message}</p>
              </div>
            )}
            {state.phase === "idle" && (
              <dl className="grid gap-4 sm:grid-cols-2">
                {OUTCOMES.map(([t, d]) => (
                  <div key={t} className="border-l-2 border-field-100 pl-3">
                    <dt className="text-sm font-semibold text-ink">{t}</dt>
                    <dd className="mt-0.5 text-sm text-ink-mute">{d}</dd>
                  </div>
                ))}
              </dl>
            )}
          </section>
        )}
      </div>

      <PrioritySection />
    </div>
  );
}
