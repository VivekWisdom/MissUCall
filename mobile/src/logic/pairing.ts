import type { Services, Paired } from "../services/types.ts";
import { isUnknown, Refused } from "./api.ts";

export type Problem = "badLink" | "stopped" | "failed";

/** Why a link didn't work. Only a passing problem is worth trying again. */
export function problemWith(error: unknown): Problem {
  if (error instanceof Refused) {
    if (error.status === 404) return "badLink";
    if (error.status === 409 && error.detail === "stopped") return "stopped";
  }
  return "failed";
}

type Needs = Pick<Services, "platform" | "server" | "saved" | "askToRing" | "pushToken">;

/** After "I agree". Without an address for pushes the phone could never ring, so nothing is sent. */
export async function pair(code: string, needs: Needs): Promise<Paired> {
  await needs.askToRing();
  const pushToken = await needs.pushToken();
  if (!pushToken) throw new Error("this phone gave no address for pushes");
  const before = await needs.saved.read();
  const { device_token, ...them } = await needs.server.pair(code, needs.platform, pushToken);
  const paired = { ...them, token: device_token, stopped: false };
  await needs.saved.write(paired);
  // A phone rings for one person. The one before is let go only once the new one is in place.
  if (before) await needs.server.unpair(before.token).catch(() => null);
  return paired;
}

/** What the server says now. Null once it no longer knows this phone. */
export async function refresh(
  paired: Paired,
  { server, saved }: Pick<Needs, "server" | "saved">,
): Promise<Paired | null> {
  try {
    const now = { ...(await server.device(paired.token)), token: paired.token };
    await saved.write(now);
    return now;
  } catch (error) {
    if (!isUnknown(error)) return paired; // offline, most likely
    await saved.write(null);
    return null;
  }
}

/** For good. Shown as stopped only once the server has said so. */
export async function stop(paired: Paired, { server, saved }: Pick<Needs, "server" | "saved">) {
  await server.stop(paired.token);
  const stopped = { ...paired, stopped: true };
  await saved.write(stopped);
  return stopped;
}

/** Forgotten here only once the server has forgotten it too, or it would go on ringing. */
export async function unpair(paired: Paired, { server, saved }: Pick<Needs, "server" | "saved">) {
  await server.unpair(paired.token).catch((error) => {
    if (!isUnknown(error)) throw error;
  });
  await saved.write(null);
}
