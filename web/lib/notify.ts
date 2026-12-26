import { api } from "./api";

/** Whether this browser shows our notifications, or why it can't. */
export type Notifying = "on" | "off" | "blocked" | "iphone" | "cant";

const SCRIPT = "/sw.js";

function supported() {
  return "serviceWorker" in navigator && "PushManager" in window && "Notification" in window;
}

/** Apple allows them only for a site that was added to the Home Screen. An iPad says it is a Mac. */
function isApplePhone() {
  return (
    /iPhone|iPad|iPod/.test(navigator.userAgent) ||
    (navigator.userAgent.includes("Macintosh") && navigator.maxTouchPoints > 1)
  );
}

async function subscription() {
  const registration = await navigator.serviceWorker.getRegistration();
  return registration?.pushManager.getSubscription();
}

export async function notifying(): Promise<Notifying> {
  if (!supported()) return isApplePhone() ? "iphone" : "cant";
  if (Notification.permission === "denied") return "blocked";
  if (Notification.permission === "default") return "off";
  const found = await subscription();
  if (!found) return "off";
  // It may still belong to a space that this browser had before.
  const { on } = await api<{ on: boolean }>("/api/notify/check", {
    method: "POST",
    json: { endpoint: found.endpoint },
  });
  return on ? "on" : "off";
}

function bytes(key: string) {
  const text = atob(key.replaceAll("-", "+").replaceAll("_", "/"));
  return Uint8Array.from(text, (letter) => letter.charCodeAt(0));
}

/** Only right after a press: browsers refuse to ask otherwise. */
export async function startHere(publicKey: string): Promise<Notifying> {
  const answer = await Notification.requestPermission();
  if (answer !== "granted") return answer === "denied" ? "blocked" : "off";
  await navigator.serviceWorker.register(SCRIPT, { updateViaCache: "none" });
  const { pushManager } = await navigator.serviceWorker.ready;
  await (await pushManager.getSubscription())?.unsubscribe(); // it may be for an older key
  const made = await pushManager.subscribe({
    userVisibleOnly: true,
    applicationServerKey: bytes(publicKey),
  });
  const { keys } = made.toJSON();
  try {
    await api("/api/notify", {
      method: "PUT",
      json: { endpoint: made.endpoint, p256dh: keys?.p256dh, auth: keys?.auth },
    });
  } catch (error) {
    await made.unsubscribe();
    throw error;
  }
  return "on";
}

/** Ends them in this browser. Never fails: without the browser's half, nothing can arrive. */
export async function stopHere() {
  try {
    if (!supported()) return;
    const found = await subscription();
    if (!found) return;
    await found.unsubscribe();
    await api("/api/notify/stop", { method: "POST", json: { endpoint: found.endpoint } });
  } catch {
    // The address no longer works, so our server forgets it the next time it is used.
  }
}

export async function testHere() {
  const found = await subscription();
  await api("/api/notify/test", { method: "POST", json: { endpoint: found?.endpoint ?? "" } });
}
