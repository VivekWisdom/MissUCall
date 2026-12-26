import type { Device, Platform, Server } from "../logic/api.ts";
import type { Join, Phone } from "../logic/calls.ts";

/** Who this phone is connected to. The token is the only secret. */
export type Paired = Device & { token: string };

export type Services = {
  platform: Platform;
  server: Server;
  phone: Phone;
  join: Join;
  /** Asks for whatever the phone needs to ring. A no is fine here: home then says what is off. */
  askToRing: () => Promise<void>;
  canRing: () => Promise<boolean>;
  /** The address for pushes. Null if the phone gives none. */
  pushToken: () => Promise<string | null>;
  onPushToken: (watcher: (token: string) => void) => () => void;
  saved: { read: () => Promise<Paired | null>; write: (paired: Paired | null) => Promise<void> };
  /** Only in mock mode: what can be tried. */
  tries?: { name: string; run: () => void }[];
};
