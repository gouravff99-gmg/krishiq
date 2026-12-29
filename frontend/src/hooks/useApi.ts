import { useEffect, useState } from "react";
import { ApiError } from "../services/api";

type Result<T> = { data: T | null; error: string | null; loading: boolean };

/** GET on mount, repeated every `pollMs` when given. */
export function useApi<T>(fn: () => Promise<T>, pollMs?: number): Result<T> {
  const [res, setRes] = useState<Result<T>>({ data: null, error: null, loading: true });
  useEffect(() => {
    let live = true;
    const load = () => fn()
      .then((data) => live && setRes({ data, error: null, loading: false }))
      .catch((e: unknown) =>
        live && setRes({ data: null, error: e instanceof ApiError ? e.message : "Request failed.", loading: false }),
      );
    load();
    const timer = pollMs ? setInterval(load, pollMs) : undefined;
    return () => {
      live = false;
      clearInterval(timer);
    };
    // fn is a stable module-level function
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);
  return res;
}
