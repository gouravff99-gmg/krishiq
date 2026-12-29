import { useApi } from "../hooks/useApi";
import { api } from "../services/api";

export function ServerStatus() {
  const { data, error, loading } = useApi(api.health, 10_000);
  const state = loading ? "checking" : error ? "offline" : data?.model_loaded ? "ready" : "no-model";
  const label = { checking: "Checking server", offline: "Server offline", ready: "Model ready", "no-model": "Model not loaded" }[state];
  const dot = { checking: "bg-ink-mute", offline: "bg-alert-700", ready: "bg-field-600", "no-model": "bg-caution-700" }[state];
  return (
    <span className="ml-2 hidden items-center gap-2 text-xs text-ink-mute sm:inline-flex" role="status" title={data?.detail ?? undefined}>
      <span className={`h-2 w-2 rounded-full ${dot}`} aria-hidden="true" />
      {label}
    </span>
  );
}
