import { useApi } from "../hooks/useApi";
import { api } from "../services/api";
import { pct } from "../utils/format";

export function ModelPage() {
  const { data, error, loading } = useApi(api.modelInfo);

  return (
    <div className="mx-auto max-w-4xl px-5 py-10 sm:py-14">
      <h1 className="font-display text-3xl font-semibold tracking-tight text-field-900 sm:text-4xl">Model &amp; limits</h1>
      <p className="mt-3 max-w-2xl text-ink-soft">
        What the deployed model can recognise, how it decides, and where it should not be trusted.
      </p>

      {loading && <p className="mt-8 text-sm text-ink-mute" role="status">Loading model information…</p>}
      {error && (
        <p className="mt-8 rounded-lg bg-alert-100 p-4 text-sm text-alert-700" role="alert">
          {error}
        </p>
      )}

      {data && (
        <div className="mt-8 space-y-8">
          <section className="rounded-2xl border border-caution-700/25 bg-caution-100 p-5">
            <h2 className="font-display text-lg font-semibold text-caution-700">Known limitations</h2>
            <ul className="mt-2 list-disc space-y-1 pl-5 text-sm leading-relaxed text-ink">
              {data.limitations.map((l) => (
                <li key={l}>{l}</li>
              ))}
            </ul>
          </section>

          <section>
            <h2 className="font-display text-lg font-semibold text-field-900">Supported conditions ({data.supported_classes.length})</h2>
            <ul className="mt-3 grid gap-2 sm:grid-cols-2">
              {data.supported_classes.map((c) => (
                <li key={c.class_id} className="flex items-baseline justify-between gap-3 rounded-lg border border-line bg-surface px-4 py-2.5">
                  <span className="font-medium text-ink">{c.display_name}</span>
                  <span className="text-xs text-ink-mute">{c.image_view}</span>
                </li>
              ))}
            </ul>
          </section>

          <section>
            <h2 className="font-display text-lg font-semibold text-field-900">How a result is decided</h2>
            <ol className="mt-3 list-decimal space-y-2 pl-5 text-sm leading-relaxed text-ink-soft">
              <li>The photo is checked for size, blur and exposure. Unusable photos are rejected.</li>
              <li>
                A separate check decides whether the photo shows sugarcane at all. Below {pct(data.sugarcane_threshold)} it is
                <em> not recognised as sugarcane</em>. An unusual-looking sugarcane photo is not refused.
              </li>
              <li>
                Confidence is calibrated (temperature {data.temperature.toFixed(2)}). Below {pct(data.confidence_threshold, 1)} the
                answer is <em>uncertain</em> and the leading possibilities are shown.
              </li>
              <li>Otherwise the prediction is reported as reliable, with a Grad-CAM view of the regions that drove it.</li>
            </ol>
          </section>

          <section className="text-sm text-ink-mute">
            <p>
              Architecture <span className="font-medium text-ink">{data.architecture}</span> · version{" "}
              <span className="font-mono text-xs">{data.model_version}</span> · input {data.input_size}px
            </p>
          </section>
        </div>
      )}
    </div>
  );
}
