"use client";

import { useCallback, useEffect, useState } from "react";
import { WORDS } from "./words";

export class ApiError extends Error {
  constructor(
    readonly status: number,
    readonly detail: unknown,
    /** Which problem a recording has. */
    readonly code?: unknown,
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
    throw new ApiError(response.status, found?.detail, found?.code);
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

// Screens that don't pass their words yet get English. Drop the default once they all do.
const ENGLISH = WORDS.en;

/** What to tell the user. Recordings come back with a list of plain reasons, and a code. */
export function explain(error: unknown, otherwise: string, t = ENGLISH) {
  const limit = limitReached(error, t);
  if (limit) return limit;
  if (error instanceof ApiError && Array.isArray(error.detail)) {
    const { code } = error;
    if (code === "unreadable" || code === "length" || code === "no_consent") return t.record[code];
    const reasons = error.detail.filter((reason) => typeof reason === "string");
    if (reasons.length) return t.record.refused(reasons.join(" "));
  }
  return otherwise;
}

/** The message when a limit was reached, or null for any other problem. */
export function limitReached(error: unknown, t = ENGLISH) {
  if (!(error instanceof ApiError) || error.status !== 429) return null;
  const limits: Record<string, string> = t.limits;
  return limits[String(error.detail)] ?? t.limits.busy;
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
