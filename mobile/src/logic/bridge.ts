import { isLanguage, type Language } from "../../../web/lib/languages.ts";

/**
 * What the app and the website say to each other, and which addresses the app shows itself. The
 * website's half is `web/lib/phone-app.ts`. Anything unknown or malformed is dropped.
 */

export type FromPage =
  | { type: "ready"; signed_in: boolean; language: Language }
  | { type: "sign-in"; language: Language }
  | { type: "device"; token: string }
  | { type: "signed-out" }
  | { type: "pick-contacts" }
  | { type: "share"; text: string }
  /** Not from the website: the answer to `pkceScript`. */
  | { type: "pkce"; verifier: string; challenge: string };

export type Person = { name: string; phone: string };

export type ToPage =
  | { type: "push-token"; platform: "android" | "ios"; token: string }
  | { type: "signed-in"; code: string; verifier: string }
  | { type: "contacts"; people: Person[] };

const MOST = 8000; // no honest message is longer
const TOKEN = /^[\x21-\x7e]{1,512}$/;
const HASH = /^[A-Za-z0-9_-]{43}$/; // 32 bytes as base64url

export function originOf(url: string): string | null {
  try {
    const { protocol, origin } = new URL(url);
    return protocol === "https:" || protocol === "http:" ? origin : null;
  } catch {
    return null;
  }
}

/** `url` is where the message came from, as the web view saw it. Only our own site is heard. */
export function fromPage(data: string, url: string, site: string): FromPage | null {
  const ours = originOf(site);
  if (!ours || originOf(url) !== ours || data.length > MOST) return null;
  let said: Record<string, unknown>;
  try {
    said = JSON.parse(data);
  } catch {
    return null;
  }
  if (typeof said !== "object" || said === null) return null;
  const { type, signed_in, language, token, text, verifier, challenge } = said;
  switch (type) {
    case "ready":
      return typeof signed_in === "boolean" && isLanguage(language)
        ? { type, signed_in, language }
        : null;
    case "sign-in":
      return isLanguage(language) ? { type, language } : null;
    case "device":
      return typeof token === "string" && TOKEN.test(token) ? { type, token } : null;
    case "signed-out":
    case "pick-contacts":
      return { type };
    case "share":
      return typeof text === "string" && text.trim() ? { type, text } : null;
    case "pkce":
      return typeof verifier === "string" &&
        typeof challenge === "string" &&
        HASH.test(verifier) &&
        HASH.test(challenge)
        ? { type, verifier, challenge }
        : null;
    default:
      return null;
  }
}

/** A value inside a script. JSON is JavaScript, but for two line ends that old engines refuse. */
const written = (value: unknown) =>
  JSON.stringify(value).replaceAll("\u2028", "\\u2028").replaceAll("\u2029", "\\u2029");

/** Run in the page. It checks where it is first, so that nothing reaches another site. */
export function toPage(message: ToPage, site: string): string {
  return `if (location.origin === ${written(originOf(site))}) window.dispatchEvent(new CustomEvent("phone-app", { detail: ${written(message)} })); true;`;
}

/**
 * The secret for signing in, made by the web view's own WebCrypto: Chromium's and Safari's random
 * numbers and SHA-256. The app has none of its own, and we write none. Run in our page only.
 * The challenge is the SHA-256 of the verifier's text, as base64url.
 */
export function pkceScript(site: string): string {
  return `(async () => {
  if (location.origin !== ${written(originOf(site))}) return;
  const text = (bytes) => btoa(String.fromCharCode(...new Uint8Array(bytes))).replace(/\\+/g, "-").replace(/\\//g, "_").replace(/=+$/, "");
  const verifier = text(crypto.getRandomValues(new Uint8Array(32)));
  const challenge = text(await crypto.subtle.digest("SHA-256", new TextEncoder().encode(verifier)));
  window.ReactNativeWebView.postMessage(JSON.stringify({ type: "pkce", verifier, challenge }));
})(); true;`;
}

export type Where = "inside" | "outside" | "sign-in" | "nowhere";

/** What to do with an address the web view is about to open. */
export function whereTo(url: string, site: string): Where {
  if (url === "about:blank") return "inside";
  const origin = originOf(url);
  if (origin && origin === originOf(site)) {
    // Google refuses its page inside an app, so the website's plain link signs in the app's way.
    return new URL(url).pathname === "/api/sign-in" ? "sign-in" : "inside";
  }
  return /^(https?|tel|mailto|sms|whatsapp):/i.test(url) ? "outside" : "nowhere";
}
