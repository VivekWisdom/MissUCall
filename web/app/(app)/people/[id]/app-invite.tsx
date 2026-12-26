"use client";

import { useState } from "react";
import { SendLink } from "@/app/ring/send-link";
import { useWords } from "@/components/screens";
import { api, useLoad } from "@/lib/api";
import type { Me, Person } from "@/lib/people";
import { messageWithApp } from "@/lib/to-them";
import { heading, secondary } from "@/lib/ui";

/** A link to the app that rings. Making one asks for nothing and records nothing. */
export function AppInvite({ person }: { person: Person }) {
  const words = useWords();
  const t = words.phoneApp;
  const { data: me } = useLoad<Me>("/api/me");
  const [link, setLink] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const [failed, setFailed] = useState(false);
  if (!me?.can_ring_phones) return null;

  async function make() {
    setBusy(true);
    setFailed(false);
    try {
      const { code } = await api<{ code: string }>(`/api/people/${person.id}/app-invite`, {
        method: "POST",
      });
      setLink(new URL(`/app?code=${encodeURIComponent(code)}`, window.location.href).href);
    } catch {
      setFailed(true);
    } finally {
      setBusy(false);
    }
  }

  return (
    <section className="flex flex-col gap-4">
      <h2 className={heading}>{t.title}</h2>
      <p className="text-xl">{t.about}</p>
      {failed && (
        <p role="alert" className="text-xl text-danger">
          {words.welcome.failed}
        </p>
      )}
      {link ? (
        <SendLink
          message={messageWithApp(person.language, person.name, person.is_adult)}
          language={person.language}
          link={link}
          note={t.hint}
        />
      ) : (
        <button type="button" disabled={busy} className={secondary} onClick={make}>
          {busy ? words.oneMoment : t.make}
        </button>
      )}
    </section>
  );
}
