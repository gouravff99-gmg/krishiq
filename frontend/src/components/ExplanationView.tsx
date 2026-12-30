import { useEffect, useRef, useState } from "react";
import type { PredictResponse } from "../types/api";
import { pct } from "../utils/format";
import { LEGEND, halfArea, paint } from "../utils/heatmap";

type View = "photo" | "heatmap" | "overlay";
const VIEWS: [View, string][] = [["photo", "Original photo"], ["heatmap", "Heatmap"], ["overlay", "Overlay"]];
const SIZE = 192; // the grid holds 8 x 8 values, so more pixels would add nothing

export function ExplanationView({ result, previewUrl }: { result: PredictResponse; previewUrl: string }) {
  const { available, heatmap, gradcam_png_base64: picture, method, note, warning } = result.explanation;
  const [view, setView] = useState<View>("photo");
  const [opacity, setOpacity] = useState(75);
  const [photo, setPhoto] = useState<"loading" | "ready" | "failed">("loading");
  const canvas = useRef<HTMLCanvasElement>(null);
  // an older server sends the finished overlay only
  const views = VIEWS.filter(([v]) => v === "photo" || (available && (heatmap || (picture && v === "overlay"))));
  const drawn = view !== "photo" && !!heatmap;

  useEffect(() => {
    const g = drawn && heatmap ? canvas.current?.getContext("2d") : null;
    if (!g || !heatmap) return;
    const data = g.createImageData(SIZE, SIZE);
    data.data.set(paint(heatmap, SIZE, view === "overlay"));
    g.putImageData(data, 0, 0);
  }, [drawn, heatmap, view]);

  const name = result.predicted_class?.display_name;
  return (
    <section className="mt-6 rounded-xl border border-line p-4" aria-labelledby="explanation-title">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <h3 id="explanation-title" className="font-display text-base font-semibold text-field-900">What influenced the model</h3>
        {views.length > 1 && (
          <div className="flex w-full rounded-lg border border-line p-0.5 sm:w-auto" role="group" aria-label="Image view">
            {views.map(([v, label]) => (
              <button key={v} type="button" aria-pressed={view === v} onClick={() => setView(v)}
                className={`min-h-10 flex-1 whitespace-nowrap rounded-md px-3 text-sm font-medium ${view === v ? "bg-field-800 text-white" : "text-ink-soft hover:bg-field-100"}`}>
                {label}
              </button>
            ))}
          </div>
        )}
      </div>

      <div className="mt-3 grid min-h-40 place-items-center overflow-hidden rounded-lg border border-line bg-paper">
        {photo === "loading" && <p role="status" className="col-start-1 row-start-1 text-sm text-ink-mute">Loading the photo…</p>}
        {photo === "failed" ? (
          <p role="alert" className="p-4 text-sm text-alert-700">The photo could not be displayed.</p>
        ) : (
          <div className="relative col-start-1 row-start-1">
            <img src={view === "overlay" && !heatmap ? `data:image/png;base64,${picture}` : previewUrl}
              alt={view === "photo" ? "Analysed photo" : view === "overlay" ? "Analysed photo with the approximate model explanation" : ""}
              onLoad={() => setPhoto("ready")} onError={() => setPhoto("failed")}
              className={`block max-h-96 w-auto max-w-full ${view === "heatmap" ? "invisible" : ""}`} />
            {drawn && <canvas ref={canvas} width={SIZE} height={SIZE} data-testid="heat" aria-hidden={view === "overlay"} role="img" aria-label="Model influence without the photo"
              className="absolute inset-0 size-full" style={{ opacity: view === "overlay" ? opacity / 100 : 1 }} />}
          </div>
        )}
      </div>

      {view === "overlay" && heatmap && (
        <label className="mt-3 flex items-center gap-3 text-sm text-ink-soft">
          <span className="whitespace-nowrap">Heatmap opacity</span>
          <input type="range" min={0} max={100} step={5} value={opacity} onChange={(e) => setOpacity(Number(e.target.value))} className="h-11 w-0 flex-1 accent-field-700" />
          <span className="w-10 text-right tabular-nums">{opacity}%</span>
        </label>
      )}
      {drawn && (
        <div className="mt-2 flex items-center gap-3 text-xs text-ink-mute">
          <span>Little influence</span>
          <span className="h-2.5 flex-1 rounded-full border border-line" style={{ background: LEGEND }} />
          <span>Strongest in this photo</span>
        </div>
      )}

      {available && name ? (
        <>
          <dl className="mt-4 grid grid-cols-[auto_1fr] gap-x-4 gap-y-1 text-sm">
            <dt className="text-ink-mute">{result.status === "uncertain" ? "Explains" : "Predicted"}</dt>
            <dd className="font-medium text-ink">{name}{result.status === "uncertain" && " (most likely, not confirmed)"}</dd>
            <dt className="text-ink-mute">Confidence</dt>
            <dd className="font-medium tabular-nums text-ink">{pct(result.calibrated_confidence ?? 0, 1)}</dd>
            {method && <><dt className="text-ink-mute">Method</dt><dd className="font-medium text-ink">{method}</dd></>}
          </dl>
          <p className="mt-3 text-sm leading-relaxed text-ink-soft">
            Coloured areas raised the model's score for “{name}”.
            {heatmap && ` Half of the influence comes from ${pct(halfArea(heatmap))} of the photo.`} The colour scale is relative to this photo, so two photos cannot be compared by colour.
          </p>
          {warning && <p className="mt-2 rounded-lg bg-caution-100 p-3 text-sm text-caution-700">{warning}</p>}
        </>
      ) : (
        <p className="mt-3 text-sm font-medium text-ink">No explanation for this photo.</p>
      )}
      <p className="mt-2 text-xs leading-relaxed text-ink-mute">{note}</p>
    </section>
  );
}
