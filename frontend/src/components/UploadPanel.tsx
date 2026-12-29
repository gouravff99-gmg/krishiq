import { useRef, useState, type DragEvent } from "react";
import { ACCEPTED_TYPES, MAX_UPLOAD_MB, checkFile } from "../utils/format";

type Props = {
  file: File | null;
  previewUrl: string | null;
  busy: boolean;
  onSelect: (file: File) => void;
  onClear: () => void;
  onAnalyze: () => void;
};

export function UploadPanel({ file, previewUrl, busy, onSelect, onClear, onAnalyze }: Props) {
  const input = useRef<HTMLInputElement>(null);
  const [dragging, setDragging] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const take = (f: File | undefined) => {
    if (!f) return;
    const problem = checkFile(f);
    setError(problem);
    if (!problem) onSelect(f);
  };

  const onDrop = (e: DragEvent) => {
    e.preventDefault();
    setDragging(false);
    if (!busy) take(e.dataTransfer.files[0]);
  };

  return (
    <section aria-labelledby="upload-title" className="rounded-2xl border border-line bg-surface p-5 sm:p-6">
      <div className="mb-4 flex flex-col gap-1 sm:flex-row sm:items-baseline sm:justify-between sm:gap-3">
        <h2 id="upload-title" className="font-display text-lg font-semibold text-field-900">
          1 · Add a photo
        </h2>
        <span className="text-xs text-ink-mute">JPEG, PNG or WebP · up to {MAX_UPLOAD_MB} MB</span>
      </div>

      <input
        ref={input}
        type="file"
        accept={ACCEPTED_TYPES.join(",")}
        className="sr-only"
        data-testid="file-input"
        onChange={(e) => {
          take(e.target.files?.[0]);
          e.target.value = "";
        }}
      />

      {previewUrl && file ? (
        <div>
          <div className="overflow-hidden rounded-xl border border-line bg-paper">
            <img src={previewUrl} alt="Selected sugarcane photo" className="mx-auto max-h-80 w-full object-contain" />
          </div>
          <div className="mt-3 flex items-center justify-between gap-3 text-sm">
            <span className="truncate text-ink-soft" title={file.name}>
              {file.name} · {(file.size / 1024 / 1024).toFixed(1)} MB
            </span>
            <div className="flex shrink-0 gap-2">
              <button
                type="button"
                disabled={busy}
                onClick={() => input.current?.click()}
                className="rounded-md px-3 py-1.5 font-medium text-field-700 hover:bg-field-50 disabled:opacity-50"
              >
                Replace
              </button>
              <button
                type="button"
                disabled={busy}
                onClick={() => {
                  setError(null);
                  onClear();
                }}
                className="rounded-md px-3 py-1.5 font-medium text-ink-soft hover:bg-paper disabled:opacity-50"
              >
                Remove
              </button>
            </div>
          </div>
        </div>
      ) : (
        <button
          type="button"
          onClick={() => input.current?.click()}
          onDragOver={(e) => {
            e.preventDefault();
            setDragging(true);
          }}
          onDragLeave={() => setDragging(false)}
          onDrop={onDrop}
          className={`flex w-full flex-col items-center justify-center rounded-xl border-2 border-dashed px-6 py-14 text-center transition-colors ${
            dragging ? "border-field-600 bg-field-50" : "border-line bg-paper hover:border-field-600/60"
          }`}
        >
          <svg viewBox="0 0 24 24" className="mb-3 h-9 w-9 text-field-700" fill="none" stroke="currentColor" strokeWidth="1.6" aria-hidden="true">
            <path d="M4 16.5V18a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2v-1.5M12 4v11m0-11-4 4m4-4 4 4" strokeLinecap="round" strokeLinejoin="round" />
          </svg>
          <span className="font-medium text-ink">Drop a photo here, or click to choose</span>
          <span className="mt-1 max-w-sm text-sm text-ink-mute">
            Fill the frame with one affected leaf, in daylight, in focus. For grassy shoot or smut, photograph the whole clump or shoot tip.
          </span>
        </button>
      )}

      {error && (
        <p role="alert" className="mt-3 rounded-md bg-alert-100 px-3 py-2 text-sm text-alert-700">
          {error}
        </p>
      )}

      <button
        type="button"
        onClick={onAnalyze}
        disabled={!file || busy}
        className="mt-5 inline-flex w-full items-center justify-center gap-2 rounded-lg bg-field-800 px-4 py-3 font-semibold text-white transition-colors hover:bg-field-900 disabled:cursor-not-allowed disabled:bg-field-800/40"
      >
        {busy && <span className="h-4 w-4 animate-spin rounded-full border-2 border-white/40 border-t-white" aria-hidden="true" />}
        {busy ? "Analysing…" : "Analyse photo"}
      </button>
    </section>
  );
}
