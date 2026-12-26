import { isLanguage, type Language } from "../../../web/lib/languages.ts";

/** One ring: what the server's push says, and nothing more. `expiresAt` is in milliseconds. */
export type Ring = { callId: string; userName: string; language: Language; expiresAt: number };

/** What the phone's own call screen hands back, as `RingPush` in the patch made it. */
export type SystemCall = {
  serverCallId?: string;
  caller?: { displayName?: string };
  metadata?: Record<string, unknown>;
};

/** Null if this isn't a ring from our server. */
export function readRing(call: SystemCall | null | undefined): Ring | null {
  const { language, expiresAt } = call?.metadata ?? {};
  const callId = call?.serverCallId;
  const userName = call?.caller?.displayName;
  const expires = typeof expiresAt === "string" ? Date.parse(expiresAt) : NaN;
  if (!callId || !userName || !isLanguage(language) || Number.isNaN(expires)) return null;
  return { callId, userName, language, expiresAt: expires };
}

/** `rangAt` is when the phone began to ring: the app may only hear of it later. */
export const cameTooLate = (ring: Ring, rangAt: number) => rangAt >= ring.expiresAt;
