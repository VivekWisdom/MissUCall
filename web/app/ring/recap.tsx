"use client";

import { useEffect, useState } from "react";
import { type Recap, RecapBody } from "@/components/recap-body";
import { useWords } from "@/components/screens";

const POLL_MS = 1000;
const GIVE_UP_MS = 60_000;
type Props = { callId: string; hostKey: string; person: string };

/** What the user is told after the companion's chat. */
export function RecapView({ callId, hostKey, person }: Props) {
  const t = useWords().ring;
  const [recap, setRecap] = useState<Recap | null>(null);
  const [gaveUp, setGaveUp] = useState(false);

  useEffect(() => {
    let timer: ReturnType<typeof setTimeout>;
    let active = true;
    const started = Date.now();
    const poll = async () => {
      try {
        const response = await fetch(`/api/calls/${callId}/recap`, {
          headers: { "X-Host-Key": hostKey },
        });
        const found: Recap | null = response.ok ? await response.json() : null;
        if (!active) return;
        if (found && found.state !== "writing") return setRecap(found);
      } catch {
        // Try again on the next turn.
      }
      if (!active) return;
      if (Date.now() - started > GIVE_UP_MS) return setGaveUp(true);
      timer = setTimeout(poll, POLL_MS);
    };
    void poll();
    return () => {
      active = false;
      clearTimeout(timer);
    };
  }, [callId, hostKey]);

  if (gaveUp || recap?.state === "failed") {
    return <p className="text-xl text-muted">{t.recapFailed}</p>;
  }
  if (recap?.state === "none") {
    return <p className="text-xl">{t.recapNone(person)}</p>;
  }
  if (!recap) return <p className="text-xl text-muted">{t.recapWriting}</p>;

  return <RecapBody recap={recap} person={person} />;
}
