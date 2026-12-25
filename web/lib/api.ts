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

/** Fetch a sound to play. Returns a URL that the caller should revoke when done. */
export async function loadSound(path: string) {
  const response = await fetch(path);
  if (!response.ok) {
    throw new ApiError(response.status, (await response.json().catch(() => null))?.detail);
  }
  return URL.createObjectURL(await response.blob());
}

/** What to tell the user. Recordings come back with a list of plain reasons. */
export function explain(error: unknown, otherwise: string) {
  const limit = limitReached(error);
  if (limit) return limit;
  if (error instanceof ApiError && Array.isArray(error.detail)) {
    const reasons = error.detail.filter((reason) => typeof reason === "string");
    if (reasons.length) return reasons.join(" ");
  }
  return otherwise;
}

const LIMITS: Record<string, string> = {
  visitor_limit: "You’ve reached today’s limit for this demo. Try again tomorrow.",
  everyone_limit: "This demo has reached its limit for today. Try again tomorrow.",
  busy: "All lines are busy right now. Try again in a few minutes.",
};

/** The message when a limit was reached, or null for any other problem. */
export function limitReached(error: unknown) {
  if (!(error instanceof ApiError) || error.status !== 429) return null;
  return LIMITS[String(error.detail)] ?? LIMITS.busy;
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
