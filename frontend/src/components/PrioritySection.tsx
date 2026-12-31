import priorities from "../data/priorities.json";

const DISTRICTS = ["Belagavi", "Bagalkot", "Vijayapura", "Mandya", "Mysuru", "Davangere"];
const n = (value: number) => value.toLocaleString("en-IN");

/** Where photos and field tests come first. Numbers are written by ml/data_validation/progress.py. */
export function PrioritySection() {
  const { karnataka, conditions } = priorities;
  return (
    <section aria-labelledby="priority-title" className="mt-14 rounded-2xl border border-line bg-surface p-5 sm:p-8">
      <p className="text-sm font-semibold uppercase tracking-wider text-field-700">Our priority</p>
      <h2 id="priority-title" className="mt-1 font-display text-2xl font-semibold text-field-900">
        Karnataka first
      </h2>
      <p className="mt-3 max-w-3xl text-sm leading-relaxed text-ink-soft">
        New photos, expert checks and field tests start in Karnataka. Other states follow. The present model has not yet been tested on named
        diseases from Karnataka farms.
      </p>
      <ul className="mt-4 flex flex-wrap gap-2" aria-label="Districts planned first">
        {DISTRICTS.map((d) => (
          <li key={d} className="rounded-full bg-field-100 px-3 py-1 text-sm font-medium text-field-900">
            {d}
          </li>
        ))}
      </ul>

      <div className="mt-8 grid gap-8 lg:grid-cols-[2fr_3fr]">
        <div>
          <h3 className="font-display text-lg font-semibold text-field-900">Leaf photos from Karnataka so far</h3>
          <dl className="mt-3 divide-y divide-line border-y border-line text-sm">
            {(
              [
                ["Healthy", karnataka.healthy],
                ["Diseased, disease not named yet", karnataka.diseased_unnamed],
                ["Disease named by an expert", karnataka.disease_named],
              ] as const
            ).map(([label, value]) => (
              <div key={label} className="flex justify-between gap-4 py-2.5">
                <dt className="text-ink-soft">{label}</dt>
                <dd className="font-semibold tabular-nums text-ink">{n(value)}</dd>
              </div>
            ))}
          </dl>
          <p className="mt-3 text-sm leading-relaxed text-ink-soft">Next step: a plant pathologist names the disease on the diseased leaves.</p>
        </div>
        <div>
          <h3 className="font-display text-lg font-semibold text-field-900">Conditions that need photos most</h3>
          <ol className="mt-3 divide-y divide-line border-y border-line text-sm">
            {conditions.filter((c) => c.sources === 1).map((c) => (
              <li key={c.id} className="flex items-baseline justify-between gap-4 py-2.5">
                <span>
                  <span className="font-medium text-ink">{c.name}</span>
                  <span className="block text-xs text-ink-mute">Photograph: {c.photograph.toLowerCase()}</span>
                </span>
                <span className="shrink-0 tabular-nums text-ink-soft">{n(c.photos)} photos</span>
              </li>
            ))}
          </ol>
          <p className="mt-3 text-sm leading-relaxed text-ink-soft">
            All photos of each of these come from a single source, so answers about them are less certain. For red rot we need photos of cane cut open
            lengthwise: a leaf shows only a warning sign.
          </p>
        </div>
      </div>
    </section>
  );
}
