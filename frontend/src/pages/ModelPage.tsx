import { useApi } from "../hooks/useApi";
import { api } from "../services/api";
import { pct } from "../utils/format";

const SPLIT_LABEL: Record<string, string> = {
  validation: "Validation (model selection)",
  test: "Internal test (held out)",
  external: "External test (independent sources)",
  train: "Training data",
};

export function ModelPage() {
  const { data, error, loading } = useApi(api.modelInfo);

  return (
    <div className="mx-auto max-w-4xl px-5 py-10 sm:py-14">
      <h1 className="font-display text-3xl font-semibold tracking-tight text-field-900 sm:text-4xl">Model &amp; limits</h1>
      <p className="mt-3 max-w-2xl text-ink-soft">
        What the deployed model can recognise, how it was measured, and where it should not be trusted.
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
            <h2 className="font-display text-lg font-semibold text-field-900">Measured performance</h2>
            <div className="mt-3 overflow-x-auto rounded-lg border border-line bg-surface">
              <table className="w-full text-left text-sm">
                <thead className="border-b border-line text-xs uppercase tracking-wide text-ink-mute">
                  <tr>
                    <th className="px-4 py-2.5 font-medium">Split</th>
                    <th className="px-4 py-2.5 font-medium">Images</th>
                    <th className="px-4 py-2.5 font-medium">Accuracy</th>
                    <th className="px-4 py-2.5 font-medium">Macro-F1</th>
                    <th className="px-4 py-2.5 font-medium">Calibration error</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-line tabular-nums">
                  {Object.entries(data.validation_status.metrics)
                    .filter(([k]) => k !== "train")
                    .map(([k, m]) => (
                      <tr key={k}>
                        <td className="px-4 py-2.5 font-medium text-ink">{SPLIT_LABEL[k] ?? k}</td>
                        <td className="px-4 py-2.5">{m.n}</td>
                        <td className="px-4 py-2.5">{pct(m.accuracy, 1)}</td>
                        <td className="px-4 py-2.5">{m.macro_f1.toFixed(3)}</td>
                        <td className="px-4 py-2.5">{m.ece_calibrated.toFixed(3)}</td>
                      </tr>
                    ))}
                </tbody>
              </table>
            </div>
            {!data.validation_status.external_validated && (
              <p className="mt-2 text-sm text-caution-700">No independent external test set has been evaluated yet; real-world accuracy is unknown.</p>
            )}
          </section>

          <section>
            <h2 className="font-display text-lg font-semibold text-field-900">How a result is decided</h2>
            <ol className="mt-3 list-decimal space-y-2 pl-5 text-sm leading-relaxed text-ink-soft">
              <li>The photo is checked for size, blur and exposure. Unusable photos are rejected.</li>
              <li>
                The model's internal features are compared with its training photos. Photos far from anything it has seen are marked
                <em> unsupported</em> (threshold {data.ood_threshold.toFixed(2)}).
              </li>
              <li>
                Confidence is calibrated (temperature {data.temperature.toFixed(2)}). Below {pct(data.confidence_threshold, 1)} the
                answer is <em>uncertain</em>.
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
