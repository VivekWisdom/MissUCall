"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { api } from "@/lib/api";
import { ASK_MS, leave, type Rings, whoRings } from "@/lib/direct";
import type { Me } from "@/lib/people";
import { primary, secondary } from "@/lib/ui";
import { useWords } from "./screens";

/**
 * Shows on every page with tabs when another account rings. Pages of a call don't have it. It asks
 * only while the page can be seen, and only for someone who is connected with somebody.
 */
export function IncomingCall() {
  const words = useWords();
  const t = words.account;
  const [call, setCall] = useState<Rings | null>(null);
  const [gone, setGone] = useState<string | null>(null); // declined here

  useEffect(() => {
    let active = true;
    let timer: ReturnType<typeof setInterval> | undefined;

    async function ask() {
      if (document.visibilityState !== "visible") return;
      const found = await whoRings().catch(() => null); // the next one catches up
      if (!active || !found) return;
      setCall(found.call);
      if (!found.connected) stop();
    }
    function stop() {
      clearInterval(timer);
      document.removeEventListener("visibilitychange", ask);
      navigator.serviceWorker?.removeEventListener("message", ask);
    }

    api<Me>("/api/me").then(
      (me) => {
        if (!active || !me.signed_in) return;
        timer = setInterval(ask, ASK_MS);
        document.addEventListener("visibilitychange", ask);
        navigator.serviceWorker?.addEventListener("message", ask); // from our notification
        void ask();
      },
      () => {}, // nobody's space
    );
    return () => {
      active = false;
      stop();
    };
  }, []);

  if (!call || call.id === gone) return null;
  return (
    <div
      role="alertdialog"
      aria-label={t.rings(call.name)}
      className="fixed inset-x-0 top-0 z-50 border-b-4 border-accent bg-white shadow-lg"
    >
      <div className="mx-auto flex w-full max-w-md flex-col gap-3 px-6 py-5">
        <p role="alert" className="text-2xl font-semibold">
          {t.rings(call.name)}
        </p>
        <Link href={`/talk#${call.id}`} className={primary}>
          {t.answer}
        </Link>
        <button
          type="button"
          className={secondary}
          onClick={() => {
            setGone(call.id);
            void leave(call.id, "decline").catch(() => null);
          }}
        >
          {words.ring.notNowButton}
        </button>
      </div>
    </div>
  );
}
