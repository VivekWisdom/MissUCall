"use client";

import { useEffect, useState } from "react";
import { drawCard, LONGEST } from "@/lib/card";
import { dayAndMonth } from "@/lib/times";
import { primary, quiet, secondary } from "@/lib/ui";
import { useWords } from "./screens";

type Props = { text: string; date: string; name: string };

/**
 * One kept line as a picture to send. It has the line and its date, and nobody's name. Shown first,
 * because the other person never chose to be on a card.
 */
export function MemoryCard({ text, date, name }: Props) {
  const words = useWords();
  const t = words.family;
  const [card, setCard] = useState<{ file: File; url: string } | null>(null);
  const [busy, setBusy] = useState(false);
  const [failed, setFailed] = useState(false);

  useEffect(() => () => void (card && URL.revokeObjectURL(card.url)), [card]);

  if (text.length > LONGEST) return null;

  async function make() {
    setBusy(true);
    setFailed(false);
    try {
      const day = dayAndMonth(new Date(date), words);
      const picture = await drawCard(text, day, getComputedStyle(document.body).fontFamily);
      const file = new File([picture], "card.png", { type: "image/png" });
      setCard({ file, url: URL.createObjectURL(picture) });
    } catch {
      setFailed(true);
    } finally {
      setBusy(false);
    }
  }

  if (!card) {
    return (
      <div>
        <button type="button" disabled={busy} className={quiet} onClick={make}>
          {t.card}
        </button>
        {failed && (
          <p role="alert" className="text-xl text-danger">
            {t.sayFailed}
          </p>
        )}
      </div>
    );
  }

  const { file, url } = card;
  const canShare = navigator.canShare?.({ files: [file] });
  return (
    <div className="flex flex-col gap-3 py-2">
      {/* eslint-disable-next-line @next/next/no-img-element -- made here, so there is nothing to optimise */}
      <img src={url} alt={t.cardShows(text)} className="w-full rounded-2xl shadow-md shadow-foreground/20" />
      <p className="text-lg">{t.cardAbout(name)}</p>
      {canShare && (
        <button
          type="button"
          className={primary}
          onClick={() => navigator.share({ files: [file] }).catch(() => null)}
        >
          {t.cardShare}
        </button>
      )}
      <a href={url} download={file.name} className={canShare ? secondary : primary}>
        {t.cardSave}
      </a>
      <button type="button" className={quiet} onClick={() => setCard(null)}>
        {words.cancel}
      </button>
    </div>
  );
}
