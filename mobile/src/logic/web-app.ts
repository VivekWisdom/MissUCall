import type { Language } from "../../../web/lib/languages.ts";
import type { Platform } from "./api.ts";
import { type FromPage, fromPage, type Person, pkceScript, type ToPage, toPage } from "./bridge.ts";

/** Someone using the app with the website's screens. `deviceToken` is set once they sign in. */
export type Account = { language: Language | null; deviceToken: string | null };

type Needs = {
  site: string;
  platform: Platform;
  account: { read: () => Promise<Account | null>; write: (account: Account) => Promise<void> };
  /** The sign-in secret, kept in case the phone closes the app while the browser is open. */
  verifier: { read: () => Promise<string | null>; write: (value: string | null) => Promise<void> };
  /** Runs a script in the web view. */
  run: (script: string) => void;
  /** The phone's browser. */
  open: (url: string) => void;
  share: (text: string) => void;
  /** Only the people they choose. */
  pickContacts: () => Promise<Person[]>;
  /** Asks for what ringing needs, then gives the address for pushes. */
  pushToken: () => Promise<string | null>;
};

/** The app's side of the bridge, for as long as the web view is there. */
export function webApp(needs: Needs) {
  const { site, account, verifier } = needs;
  let ready = false;
  let signedIn = false;
  /** Set between asking the page for a secret and getting it, so that only that one is taken. */
  let signingIn: Language | null = null;
  /** A code that came back before the page was there to hear it. */
  let waiting: string | null = null;

  const say = (message: ToPage) => needs.run(toPage(message, site));

  async function keep(change: Partial<Account>) {
    const before = (await account.read()) ?? { language: null, deviceToken: null };
    await account.write({ ...before, ...change });
  }

  function sayPushToken(token: string | null) {
    if (token && ready && signedIn) say({ type: "push-token", platform: needs.platform, token });
  }

  async function handOver() {
    if (!ready || !waiting) return;
    const code = waiting;
    waiting = null;
    const secret = await verifier.read();
    if (!secret) return; // never asked for, or used already
    await verifier.write(null);
    say({ type: "signed-in", code, verifier: secret });
  }

  function signIn(language: Language) {
    signingIn = language;
    needs.run(pkceScript(site));
  }

  async function heard(message: FromPage) {
    switch (message.type) {
      case "ready":
        ready = true;
        signedIn = message.signed_in;
        await keep({ language: message.language });
        await handOver();
        if (signedIn) sayPushToken(await needs.pushToken());
        break;
      case "sign-in":
        signIn(message.language);
        break;
      case "pkce": {
        const language = signingIn;
        signingIn = null;
        if (!language) break;
        await verifier.write(message.verifier);
        needs.open(`${site}/api/sign-in?app=${message.challenge}&language=${language}`);
        break;
      }
      case "device":
        await keep({ deviceToken: message.token });
        break;
      case "signed-out":
        signedIn = false;
        await keep({ deviceToken: null });
        break;
      case "pick-contacts":
        say({ type: "contacts", people: await needs.pickContacts().catch(() => []) });
        break;
      case "share":
        needs.share(message.text);
        break;
    }
  }

  return {
    message: async (data: string, url: string) => {
      const message = fromPage(data, url, site);
      if (message) await heard(message);
    },
    /** The page's own link to sign in was pressed. */
    signIn: async () => signIn((await account.read())?.language ?? "en"),
    /** The browser came back with a code. */
    signedIn: async (code: string) => {
      waiting = code;
      await handOver();
    },
    newPushToken: sayPushToken,
  };
}
