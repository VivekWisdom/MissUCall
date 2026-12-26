import { isLanguage, type Language } from "../../../web/lib/languages.ts";

/**
 * Who rings: the AI's call for the person this phone is paired as, another account, or someone who
 * may need help. The last two ring a phone whose owner is signed in.
 */
export type Kind = "call" | "direct" | "help";

/** One ring: what the server's push says, and nothing more. `expiresAt` is in milliseconds. */
export type Ring = { callId: string; userName: string; language: Language; expiresAt: number; kind: Kind };

/** What the phone's own call screen hands back, as `RingPush` in the patch made it. */
export type SystemCall = {
  serverCallId?: string;
  caller?: { displayName?: string };
  metadata?: Record<string, unknown>;
};

/** Null if this isn't a ring from our server. */
export function readRing(call: SystemCall | null | undefined): Ring | null {
  const { language, expiresAt, kind = "call" } = call?.metadata ?? {};
  const callId = call?.serverCallId;
  const userName = call?.caller?.displayName;
  const expires = typeof expiresAt === "string" ? Date.parse(expiresAt) : NaN;
  if (!callId || !userName || !isLanguage(language) || Number.isNaN(expires)) return null;
  if (kind !== "call" && kind !== "direct" && kind !== "help") return null;
  return { callId, userName, language, expiresAt: expires, kind };
}

/** `rangAt` is when the phone began to ring: the app may only hear of it later. */
export const cameTooLate = (ring: Ring, rangAt: number) => rangAt >= ring.expiresAt;
