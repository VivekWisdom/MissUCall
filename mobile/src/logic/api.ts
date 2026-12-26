import type { Language } from "../../../web/lib/languages.ts";

/** The server, as agreed for the app. Nothing here is ever logged. */

export type Platform = "ios" | "android";
export type Invite = {
  user_name: string;
  person_name: string;
  language: Language;
  is_adult: boolean;
};
export type Paired = {
  device_token: string;
  user_name: string;
  person_name: string;
  language: Language;
};
export type Device = Omit<Paired, "device_token"> & { stopped: boolean };
export type Access = { url: string; token: string };

export class Refused extends Error {
  readonly status: number;
  readonly detail: unknown;

  constructor(status: number, detail: unknown) {
    super(`the server answered ${status}`);
    this.status = status;
    this.detail = detail;
  }
}

const PATIENCE_MS = 15_000;

export function serverAt(site: string, fetcher: typeof fetch = fetch) {
  async function ask<T>(
    method: string,
    path: string,
    { token, json }: { token?: string; json?: object } = {},
  ): Promise<T> {
    const response = await fetcher(site + path, {
      method,
      headers: {
        ...(json && { "Content-Type": "application/json" }),
        ...(token && { Authorization: `Bearer ${token}` }),
      },
      body: json && JSON.stringify(json),
      signal: AbortSignal.timeout(PATIENCE_MS),
    });
    const body = await response.json().catch(() => null);
    if (!response.ok) throw new Refused(response.status, body?.detail);
    return body as T;
  }

  return {
    invite: (code: string) =>
      ask<Invite>("GET", `/api/app/invite?code=${encodeURIComponent(code)}`),
    pair: (code: string, platform: Platform, pushToken: string) =>
      ask<Paired>("POST", "/api/app/pair", {
        json: { code, platform, push_token: pushToken, agreed: true },
      }),
    device: (token: string) => ask<Device>("GET", "/api/app/device", { token }),
    newPushToken: (token: string, pushToken: string) =>
      ask<null>("PUT", "/api/app/device", { token, json: { push_token: pushToken } }),
    unpair: (token: string) => ask<null>("DELETE", "/api/app/device", { token }),
    stop: (token: string) => ask<null>("POST", "/api/app/stop", { token }),
    answer: (callId: string) =>
      ask<Access>("POST", `/api/calls/${encodeURIComponent(callId)}/answer`),
    // A ring from another account, or for help. The token is this phone's own, not a paired one.
    answerDirect: (callId: string, token: string) =>
      ask<Access>("POST", `/api/direct/${encodeURIComponent(callId)}/answer`, { token }),
    declineDirect: (callId: string, token: string) =>
      ask<null>("POST", `/api/direct/${encodeURIComponent(callId)}/decline`, { token }),
    directState: (callId: string, token: string) =>
      ask<{ state: "ringing" | "talking" | "ended" }>(
        "GET",
        `/api/direct/${encodeURIComponent(callId)}`,
        { token },
      ),
    withoutAi: (callId: string) =>
      ask<null>("POST", `/api/calls/${encodeURIComponent(callId)}/no-translation`),
  };
}

export type Server = ReturnType<typeof serverAt>;

/** The server no longer knows this phone, so there is nothing left to keep. */
export const isUnknown = (error: unknown) => error instanceof Refused && error.status === 401;
