"use client";

import { useEffect, useState, useSyncExternalStore } from "react";
import { api } from "@/lib/api";
import type { Me } from "@/lib/people";
import { hearApp, inPhoneApp, tellApp } from "@/lib/phone-app";
import { useChosenLanguage } from "./screens";
import { enter } from "./try-it";

const RINGS = "this-phone-rings"; // the push address we have already sent, for this visit
const never = () => () => {};

/** Whether this page is shown by the phone app. False until React has woken the page. */
export function useInPhoneApp() {
  return useSyncExternalStore(never, inPhoneApp, () => false);
}

/** Before a space closes here: this phone must not ring for it any more. */
export function leavePhoneApp() {
  if (!inPhoneApp()) return;
  sessionStorage.removeItem(RINGS);
  tellApp({ type: "signed-out" });
}

async function keepPhone(platform: string, token: string) {
  if (sessionStorage.getItem(RINGS) === token) return;
  const made = await api<{ device_token: string }>("/api/me/phone", {
    method: "PUT",
    json: { platform, push_token: token },
  });
  sessionStorage.setItem(RINGS, token);
  tellApp({ type: "device", token: made.device_token });
}

async function finishSignIn(code: string, verifier: string) {
  try {
    await api("/api/app/enter", { method: "POST", json: { code, verifier } });
    sessionStorage.removeItem(RINGS);
    enter(); // the same page again, now with a space
  } catch {
    const { pathname, hash } = window.location;
    window.location.assign(`${pathname}?sign-in=failed${hash}`);
    if (window.location.search.includes("sign-in=failed")) enter();
  }
}

/** Our half of the conversation with the phone app. Shows nothing, and in a browser does nothing. */
export function PhoneApp() {
  return useInPhoneApp() ? <Talk /> : null;
}

function Talk() {
  const language = useChosenLanguage();
  const [signedIn, setSignedIn] = useState<boolean | null>(null);

  useEffect(() => {
    let active = true;
    api<Me>("/api/me").then(
      (me) => active && setSignedIn(me.signed_in),
      () => active && setSignedIn(false),
    );
    return () => {
      active = false;
    };
  }, []);

  useEffect(
    () =>
      hearApp((message) => {
        if (message.type === "signed-in") void finishSignIn(message.code, message.verifier);
        // If this fails, the app sends it again with the next page.
        if (message.type === "push-token") {
          keepPhone(message.platform, message.token).catch(() => null);
        }
      }),
    [],
  );

  useEffect(() => {
    if (signedIn !== null) tellApp({ type: "ready", signed_in: signedIn, language });
  }, [signedIn, language]);

  return null;
}
