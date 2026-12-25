"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { api, limitReached } from "@/lib/api";
import { hint, primary, quiet, title } from "@/lib/ui";
import app from "../../app.config.json";

const OWNER = "#code=";

/** The first thing a visitor sees. Nothing is stored about them until they press the button. */
export function Welcome({ onOpen }: { onOpen: () => void }) {
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  // The owner's private link. After the # so that it never reaches a server log.
  useEffect(() => {
    if (!window.location.hash.startsWith(OWNER)) return;
    const code = decodeURIComponent(window.location.hash.slice(OWNER.length));
    window.history.replaceState(null, "", window.location.pathname);
    api("/api/visit", { method: "POST", json: { code } }).then(onOpen, () =>
      setError("That link doesn’t work any more."),
    );
  }, [onOpen]);

  async function open() {
    setBusy(true);
    setError(null);
    try {
      await api("/api/visit", { method: "POST" });
      onOpen();
    } catch (reason) {
      setError(limitReached(reason) ?? "That didn’t work. Try again in a moment.");
      setBusy(false);
    }
  }

  return (
    <div className="flex flex-1 flex-col justify-between gap-8">
      <div className="flex flex-1 flex-col justify-center gap-4">
        <h1 className={title}>{app.tagline}</h1>
        <p className="text-xl">
          {app.name} rings the people you love for you. If you’re both free, it connects you and the
          AI leaves. If you’re busy, an AI called Meera keeps them company and tells you how they
          are.
        </p>
        <p className="text-xl">
          Try both here. You play both sides, so nobody is really called. The calls are in Hindi.
        </p>
      </div>
      <div className="flex flex-col gap-3">
        {error && (
          <p role="alert" className="text-xl text-danger">
            {error}
          </p>
        )}
        <button type="button" onClick={open} disabled={busy} className={primary}>
          {busy ? "Opening…" : "Try it"}
        </button>
        <Link href="/how-it-works" className={`${quiet} flex items-center justify-center`}>
          How it works
        </Link>
        <p className={hint}>
          You get a private space with sample chats, kept in this browser with a cookie. It’s deleted
          after three days. Please don’t use real names or private matters.
        </p>
      </div>
    </div>
  );
}
