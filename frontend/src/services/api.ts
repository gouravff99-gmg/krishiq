import type { z } from "zod";
import { HealthResponse, ModelInfoResponse, PredictResponse } from "../types/api";

const BASE = (import.meta.env.VITE_API_BASE_URL ?? "http://localhost:8000").replace(/\/$/, "");
const TIMEOUT_MS = 60_000;

export class ApiError extends Error {
  readonly kind: "network" | "http" | "contract" | "timeout";
  readonly status?: number;
  constructor(message: string, kind: ApiError["kind"], status?: number) {
    super(message);
    this.kind = kind;
    this.status = status;
  }
}

/** Heading for a failed analysis, so users can tell whose problem it is. */
export function errorTitle(e: unknown): string {
  if (!(e instanceof ApiError)) return "Analysis failed";
  if (e.kind === "network") return "Server unavailable";
  if (e.status === 503) return "Model not loaded";
  if (e.status === 400 || e.status === 413 || e.status === 415) return "Invalid image";
  return "Analysis failed";
}

async function request<S extends z.ZodTypeAny>(path: string, schema: S, init?: RequestInit): Promise<z.infer<S>> {
  const ctrl = new AbortController();
  const timer = setTimeout(() => ctrl.abort(), TIMEOUT_MS);
  let res: Response;
  try {
    res = await fetch(`${BASE}${path}`, { ...init, signal: ctrl.signal });
  } catch (e) {
    if (e instanceof DOMException && e.name === "AbortError") {
      throw new ApiError("The analysis took too long. Please try again.", "timeout");
    }
    throw new ApiError("Cannot reach the KRISHIK server. Check that the backend is running. If it was just started, wait a few seconds and try again.", "network");
  } finally {
    clearTimeout(timer);
  }
  const body: unknown = await res.json().catch(() => null);
  if (!res.ok) {
    const detail =
      body && typeof body === "object" && "detail" in body && typeof body.detail === "string"
        ? body.detail
        : `Request failed (${res.status}).`;
    throw new ApiError(detail, "http", res.status);
  }
  const parsed = schema.safeParse(body);
  if (!parsed.success) {
    throw new ApiError("The server sent an unexpected response.", "contract");
  }
  return parsed.data;
}

export const api = {
  health: () => request("/api/v1/health", HealthResponse),
  modelInfo: () => request("/api/v1/model-info", ModelInfoResponse),
  predict: (file: File) => {
    const form = new FormData();
    form.append("file", file);
    return request("/api/v1/predict", PredictResponse, { method: "POST", body: form });
  },
};
