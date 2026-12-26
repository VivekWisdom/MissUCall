/**
 * Talking to the phone app, which shows this website and does what a website can't: it rings, signs
 * in with Google and opens the phone's contacts. In a normal browser nothing here does anything.
 */

export type Picked = { name: string; phone: string };

type ToApp =
  | { type: "ready"; signed_in: boolean; language: string }
  | { type: "sign-in"; language: string }
  | { type: "device"; token: string }
  | { type: "signed-out" }
  | { type: "pick-contacts" }
  | { type: "share"; text: string };

type FromApp =
  | { type: "push-token"; platform: "android" | "ios"; token: string }
  | { type: "signed-in"; code: string; verifier: string }
  | { type: "contacts"; people: Picked[] };

type Bridge = { postMessage: (message: string) => void };

const EVENT = "phone-app";

function bridge(): Bridge | undefined {
  return (globalThis as { ReactNativeWebView?: Bridge }).ReactNativeWebView;
}

export function inPhoneApp() {
  return bridge() !== undefined;
}

export function tellApp(message: ToApp) {
  bridge()?.postMessage(JSON.stringify(message));
}

const text = (value: unknown): value is string => typeof value === "string" && value !== "";

/** The message, if it is one we know and has all its parts. Anything else is ignored. */
export function read(detail: unknown): FromApp | null {
  if (typeof detail !== "object" || detail === null) return null;
  const found = detail as Record<string, unknown>;
  const { type, platform, token, code, verifier, people } = found;
  if (type === "push-token" && (platform === "android" || platform === "ios") && text(token)) {
    return { type, platform, token };
  }
  if (type === "signed-in" && text(code) && text(verifier)) return { type, code, verifier };
  if (type === "contacts" && Array.isArray(people)) {
    const known = people.filter((one) => typeof one === "object" && one !== null && text(one.name));
    return {
      type,
      people: known.map(({ name, phone }) => ({ name, phone: text(phone) ? phone : "" })),
    };
  }
  return null;
}

/** Listens until the function it returns is called. */
export function hearApp(heard: (message: FromApp) => void) {
  const listen = (event: Event) => {
    const message = inPhoneApp() ? read((event as CustomEvent).detail) : null;
    if (message) heard(message);
  };
  window.addEventListener(EVENT, listen);
  return () => window.removeEventListener(EVENT, listen);
}
