import { useState } from "react";
import type { PredictResponse, PredictStatus } from "../types/api";
import { pct } from "../utils/format";

const STATUS: Record<PredictStatus, { label: string; tone: string; badge: string }> = {
  reliable: { label: "Reliable prediction", tone: "border-field-600/30 bg-field-50", badge: "bg-field-800 text-white" },
  uncertain: { label: "Uncertain", tone: "border-caution-700/25 bg-caution-100", badge: "bg-caution-700 text-white" },
  unsupported: { label: "Not recognised as sugarcane", tone: "border-slate-700/20 bg-slate-100", badge: "bg-slate-700 text-white" },
  invalid_image: { label: "Image not usable", tone: "border-alert-700/25 bg-alert-100", badge: "bg-alert-700 text-white" },
};

function ConfidenceBar({ value, threshold }: { value: number; threshold: number | null }) {
  return (
    <div>
      <div className="relative h-2.5 overflow-hidden rounded-full bg-line" role="meter" aria-valuemin={0} aria-valuemax={100} aria-valuenow={Math.round(value * 100)} aria-label="Calibrated confidence">
        <div className="h-full rounded-full bg-field-700" style={{ width: pct(value) }} />
        {threshold !== null && (
          <div className="absolute top-0 h-full w-0.5 bg-ink" style={{ left: pct(threshold) }} title={`Reliability threshold ${pct(threshold)}`} />
        )}
      </div>
      {threshold !== null && (
        <p className="mt-1.5 text-xs text-ink-mute">Black marker = reliability threshold ({pct(threshold)}), set on validation data.</p>
      )}
    </div>
  );
}

export function ResultPanel({ result, previewUrl }: { result: PredictResponse; previewUrl: string }) {
  const s = STATUS[result.status];
  const [view, setView] = useState<"photo" | "heatmap">("photo");
  const possible = result.status === "uncertain" && result.predicted_class ? [result.predicted_class, ...result.alternatives] : result.alternatives;
  const heat = result.explanation.available && result.explanation.gradcam_png_base64;

  return (
    <section aria-labelledby="result-title" aria-live="polite" className="rounded-2xl border border-line bg-surface p-5 sm:p-6">
      <h2 id="result-title" className="mb-4 font-display text-lg font-semibold text-field-900">
        2 · Result
      </h2>

      <div className={`rounded-xl border p-4 ${s.tone}`} data-testid="result-status">
        <span className={`inline-block rounded px-2 py-0.5 text-xs font-semibold uppercase tracking-wide ${s.badge}`}>{s.label}</span>
        {result.predicted_class && (
          <p className="mt-3 font-display text-3xl font-semibold leading-tight text-field-900" data-testid="predicted-class">
            {result.status === "uncertain" && <span className="block text-base font-medium text-caution-700">Most likely, not confirmed</span>}
            {result.predicted_class.display_name}
          </p>
        )}
        <p className="mt-2 text-sm leading-relaxed text-ink-soft">{result.message}</p>
        {result.uncertainty.quality_issues.length > 0 && (
          <ul className="mt-2 list-disc space-y-1 pl-5 text-sm text-ink">
            {result.uncertainty.quality_issues.map((q) => (
              <li key={q}>{q}</li>
            ))}
          </ul>
        )}
      </div>

      {result.calibrated_confidence !== null && (
        <div className="mt-5">
          <div className="mb-2 flex items-baseline justify-between">
            <span className="text-sm font-medium text-ink">Confidence in this photo</span>
            <span className="font-display text-xl font-semibold tabular-nums text-field-900">{pct(result.calibrated_confidence, 1)}</span>
          </div>
          <ConfidenceBar value={result.calibrated_confidence} threshold={result.uncertainty.confidence_threshold} />
          <p className="mt-1.5 text-xs text-ink-mute">
            Prediction confidence describes this photograph. Overall accuracy describes performance across a labelled test dataset. See <a className="underline" href="/performance">Performance</a>.
          </p>
        </div>
      )}

      {possible.length > 0 && (
        <div className="mt-5">
          <h3 className="mb-2 text-sm font-medium text-ink">
            {result.status === "uncertain" ? "Leading possibilities (not a diagnosis)" : "Other possibilities"}
          </h3>
          <ul className="divide-y divide-line rounded-lg border border-line">
            {possible.map((a) => (
              <li key={a.class_id} className="px-3 py-2 text-sm">
                <div className="flex items-center justify-between">
                  <span className="text-ink-soft">{a.display_name}</span>
                  <span className="tabular-nums text-ink-mute">{pct(a.probability, 1)}</span>
                </div>
                {result.status === "uncertain" && <p className="mt-1 text-xs leading-relaxed text-ink-mute">{a.summary}</p>}
              </li>
            ))}
          </ul>
        </div>
      )}

      {(result.status === "reliable" || result.status === "uncertain") && (
        <div className="mt-6">
          <div className="mb-2 flex items-center justify-between">
            <h3 className="text-sm font-medium text-ink">What influenced the model (approximate)</h3>
            {heat && (
              <div className="inline-flex rounded-md border border-line p-0.5 text-xs" role="group" aria-label="Image view">
                {(["photo", "heatmap"] as const).map((v) => (
                  <button
                    key={v}
                    type="button"
                    aria-pressed={view === v}
                    onClick={() => setView(v)}
                    className={`rounded px-2.5 py-1 font-medium ${view === v ? "bg-field-100 text-field-900" : "text-ink-mute hover:text-ink"}`}
                  >
                    {v === "photo" ? "Photo" : "Model explanation"}
                  </button>
                ))}
              </div>
            )}
          </div>
          <div className="overflow-hidden rounded-xl border border-line bg-paper">
            <img
              src={view === "heatmap" && heat ? `data:image/png;base64,${result.explanation.gradcam_png_base64}` : previewUrl}
              alt={view === "heatmap" ? "Approximate model explanation over the photo" : "Analysed photo"}
              className="mx-auto max-h-80 w-full object-contain"
            />
          </div>
          <p className="mt-2 text-xs text-ink-mute">{result.explanation.note}</p>
        </div>
      )}

      {result.guidance && (
        <div className="mt-6 rounded-xl border border-line p-4">
          <h3 className="font-display text-base font-semibold text-field-900">What to do next</h3>
          <p className="mt-1 text-sm leading-relaxed text-ink-soft">{result.guidance.summary}</p>
          <ol className="mt-3 list-decimal space-y-1.5 pl-5 text-sm leading-relaxed text-ink">
            {result.guidance.next_steps.map((step) => (
              <li key={step}>{step}</li>
            ))}
          </ol>
          <p className="mt-3 text-xs text-ink-mute">Best photographed as: {result.guidance.image_view}</p>
        </div>
      )}

      <p className="mt-6 border-t border-line pt-4 text-xs leading-relaxed text-ink-mute">
        {result.disclaimer} <span className="whitespace-nowrap">Model {result.model_version}.</span>
      </p>
    </section>
  );
}
