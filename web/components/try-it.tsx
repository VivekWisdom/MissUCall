"use client";

import { useEffect, useState } from "react";
import { api, limitReached } from "@/lib/api";
import { primary } from "@/lib/ui";

const OWNER = "#code=";

/** Loads afresh, so that nothing Next kept from before they had a space is shown. */
function enter(to?: string) {
  if (to) window.location.assign(to);
  else window.location.reload();
}

/** Opens a private space. Nothing is stored about anyone until they press this. */
export function TryIt({ to, className = "" }: { to?: string; className?: string }) {
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  // The owner's private link. After the # so that it never reaches a server log.
  useEffect(() => {
    if (!window.location.hash.startsWith(OWNER)) return;
    const code = decodeURIComponent(window.location.hash.slice(OWNER.length));
    window.history.replaceState(null, "", window.location.pathname);
    api("/api/visit", { method: "POST", json: { code } }).then(
      () => enter(to),
      () => setError("That link doesn’t work any more."),
    );
  }, [to]);

  async function open() {
    setBusy(true);
    setError(null);
    try {
      await api("/api/visit", { method: "POST" });
      enter(to);
    } catch (reason) {
      setError(limitReached(reason) ?? "That didn’t work. Try again in a moment.");
      setBusy(false);
    }
  }

  return (
    <div className={`flex flex-col gap-3 ${className}`}>
      {error && (
        <p role="alert" className="text-xl text-danger">
          {error}
        </p>
      )}
      <button
        type="button"
        onClick={open}
        disabled={busy}
        aria-busy={busy}
        className={`${primary} tug`}
      >
        {busy ? "Opening…" : "Try it"}
      </button>
    </div>
  );
}
