import { useCallback, useRef, useState } from "react";
import { ApiError, api, errorTitle } from "../services/api";
import type { PredictResponse } from "../types/api";

type State =
  | { phase: "idle" }
  | { phase: "loading" }
  | { phase: "done"; result: PredictResponse }
  | { phase: "error"; title: string; message: string };

export function usePrediction() {
  const [state, setState] = useState<State>({ phase: "idle" });
  const requestId = useRef(0);

  const analyze = useCallback(async (file: File) => {
    const id = ++requestId.current;
    setState({ phase: "loading" });
    try {
      const result = await api.predict(file);
      if (id === requestId.current) setState({ phase: "done", result });
    } catch (e) {
      if (id === requestId.current) {
        setState({ phase: "error", title: errorTitle(e), message: e instanceof ApiError ? e.message : "Something went wrong." });
      }
    }
  }, []);

  // ignore any in-flight response once the user changes the image
  const reset = useCallback(() => {
    requestId.current++;
    setState({ phase: "idle" });
  }, []);

  return { state, analyze, reset };
}
