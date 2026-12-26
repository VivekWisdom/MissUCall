import type { Device, Platform, Server } from "../logic/api.ts";
import type { Person } from "../logic/bridge.ts";
import type { Join, Phone } from "../logic/calls.ts";
import type { Account } from "../logic/web-app.ts";

/** Who this phone is connected to. The token is the only secret. */
export type Paired = Device & { token: string };

export type Services = {
  platform: Platform;
  /** The website, and the app's own link scheme. */
  site: string;
  scheme: string;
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
  /** Using the app with the website's screens. Null if that was never chosen. */
  account: { read: () => Promise<Account | null>; write: (account: Account | null) => Promise<void> };
  /** The sign-in secret, while the phone's browser is open. */
  verifier: { read: () => Promise<string | null>; write: (value: string | null) => Promise<void> };
  /** The phone's own picker: only the people chosen. */
  pickContacts: () => Promise<Person[]>;
  /** Only in mock mode: what can be tried. */
  tries?: { name: string; run: () => void }[];
  /** The same, for someone using the app with an account. */
  accountTries?: { name: string; run: () => void }[];
};
