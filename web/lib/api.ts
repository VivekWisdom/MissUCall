"use client";

import { useCallback, useEffect, useState } from "react";

export class ApiError extends Error {
  constructor(
    readonly status: number,
    readonly detail: unknown,
  ) {
    super(`HTTP ${status}`);
  }
}

/** Call our API. Sends JSON, or a recording as it is. */
export async function api<T = void>(
  path: string,
  { method = "GET", json, body }: { method?: string; json?: unknown; body?: Blob } = {},
): Promise<T> {
  const response = await fetch(path, {
    method,
    body: json === undefined ? body : JSON.stringify(json),
    headers: json === undefined ? undefined : { "Content-Type": "application/json" },
  });
  if (!response.ok) {
    const found = await response.json().catch(() => null);
    throw new ApiError(response.status, found?.detail);
  }
  return response.status === 204 ? (undefined as T) : response.json();
}

/** What to tell the user. Recordings come back with a list of plain reasons. */
export function explain(error: unknown, otherwise: string) {
  if (error instanceof ApiError && Array.isArray(error.detail)) {
    const reasons = error.detail.filter((reason) => typeof reason === "string");
    if (reasons.length) return reasons.join(" ");
  }
  return otherwise;
}

export function useLoad<T>(path: string) {
  const [data, setData] = useState<T | null>(null);
  const [failed, setFailed] = useState<ApiError | true | null>(null);
  const [turn, setTurn] = useState(0);

  useEffect(() => {
    let active = true;
    api<T>(path).then(
      (found) => {
        if (!active) return;
        setData(found);
        setFailed(null);
      },
      (error) => active && setFailed(error instanceof ApiError ? error : true),
    );
    return () => {
      active = false;
    };
  }, [path, turn]);

  const reload = useCallback(() => setTurn((now) => now + 1), []);
  return { data, failed, reload };
}
