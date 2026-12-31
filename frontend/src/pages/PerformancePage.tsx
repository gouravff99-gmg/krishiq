import { useApi } from "../hooks/useApi";
import { api } from "../services/api";
import type { SplitMetrics } from "../types/api";
import { pct } from "../utils/format";

const SPLITS = [
  ["test", "Internal test", "Photos from the same farms as the training photos, but never used for training"],
  ["external", "External test", "Photos from two other sources. None of them was used in training; dried leaves from one of the farms were"],
] as const;

function Split({ title, note, m, name }: { title: string; note: string; m: SplitMetrics; name: (id: string) => string }) {
  return (
    <section>
      <h2 className="font-display text-lg font-semibold text-field-900">{title}</h2>
      <p className="text-sm text-ink-mute">
        {note} · {m.n.toLocaleString("en-IN")} test photos
      </p>
      <dl className="mt-3 grid grid-cols-2 gap-3 sm:grid-cols-4">
        {(
          [
            ["Overall accuracy", m.accuracy],
            ["Macro precision", m.macro_precision],
            ["Macro recall", m.macro_recall],
            ["Macro F1", m.macro_f1],
          ] as const
        ).map(([k, v]) => (
          <div key={k} className="rounded-lg border border-line bg-surface px-4 py-3">
            <dt className="text-xs text-ink-mute">{k}</dt>
            <dd className="font-display text-xl font-semibold tabular-nums text-field-900">{pct(v, 1)}</dd>
          </div>
        ))}
      </dl>
      <p className="mt-3 text-sm text-ink-soft">
        {pct(m.selective.coverage, 1)} of these photos got a <em>reliable</em> answer
        {m.selective.accuracy_on_accepted !== null && <>, and {pct(m.selective.accuracy_on_accepted, 1)} of those answers were right</>}.
      </p>

      <h3 className="mt-5 text-sm font-semibold text-ink">How often each condition is found (recall)</h3>
      <ul className="mt-2 grid gap-x-6 sm:grid-cols-2">
        {Object.entries(m.recall).map(([id, r]) => (
          <li key={id} className="flex justify-between border-b border-line py-1.5 text-sm">
            <span className="text-ink-soft">{name(id)}</span>
            <span className="tabular-nums text-ink">{pct(r, 1)}</span>
          </li>
        ))}
      </ul>

      <h3 className="mt-5 text-sm font-semibold text-ink">Confusion matrix</h3>
      <p className="text-xs text-ink-mute">Rows: true condition. Columns: the model&apos;s answer. Numbers are photos.</p>
      <div className="mt-2 overflow-x-auto rounded-lg border border-line bg-surface">
        <table className="text-right text-xs tabular-nums">
          <thead>
            <tr>
              <td />
              {m.labels_present.map((id) => (
                <th key={id} scope="col" className="px-2 py-2 align-bottom font-medium text-ink-mute">
                  {name(id)}
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {m.confusion_matrix.map((row, i) => (
              <tr key={m.labels_present[i]} className="border-t border-line">
                <th scope="row" className="whitespace-nowrap px-3 py-1.5 text-left font-medium text-ink-soft">
                  {name(m.labels_present[i])}
                </th>
                {row.map((v, j) => (
                  <td key={j} className={`px-2 py-1.5 ${i === j ? "bg-field-100 font-semibold text-field-900" : v ? "text-alert-700" : "text-ink-mute"}`}>
                    {v}
                  </td>
                ))}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </section>
  );
}

export function PerformancePage() {
  const { data, error, loading } = useApi(api.modelInfo);
  const name = (id: string) => data?.supported_classes.find((c) => c.class_id === id)?.display_name ?? id;

  return (
    <div className="mx-auto max-w-4xl px-5 py-10 sm:py-14">
      <h1 className="font-display text-3xl font-semibold tracking-tight text-field-900 sm:text-4xl">Model performance</h1>
      <p className="mt-3 max-w-2xl text-ink-soft">
        How often the model was right on whole sets of labelled photos. This is not the confidence of a single result: a confident
        answer can still be wrong.
      </p>
      {loading && <p className="mt-8 text-sm text-ink-mute" role="status">Loading model performance…</p>}
      {error && <p className="mt-8 rounded-lg bg-alert-100 p-4 text-sm text-alert-700" role="alert">{error}</p>}
      {data && (
        <div className="mt-8 space-y-12">
          {data.validation_status.metrics.train && (
            <p className="rounded-lg border border-line bg-surface px-4 py-3 text-sm text-ink-soft">
              This model was <strong className="font-semibold text-ink">trained on {data.validation_status.metrics.train.n.toLocaleString("en-IN")} photos</strong> of
              the {data.supported_classes.length} conditions below, plus photos of other sugarcane problems and other plants. The numbers below come from
              separate photos, kept only for testing.
            </p>
          )}
          {SPLITS.map(([key, title, note]) => {
            const m = data.validation_status.metrics[key];
            return m && <Split key={key} title={title} note={note} m={m} name={name} />;
          })}
          {!data.validation_status.external_validated && (
            <p className="text-sm text-caution-700">No independent external test set has been evaluated yet; real-world accuracy is unknown.</p>
          )}
          <p className="text-sm text-ink-mute">
            Model <span className="font-mono text-xs">{data.model_version}</span> · data {data.validation_status.dataset_version}
          </p>
        </div>
      )}
    </div>
  );
}
