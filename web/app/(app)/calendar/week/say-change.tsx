"use client";

import { useState } from "react";
import { Record } from "@/components/record";
import { useWords } from "@/components/screens";
import { api, limitReached } from "@/lib/api";
import { dateText, laterDate, ownZone } from "@/lib/times";
import { field, hint, label, quiet, secondary } from "@/lib/ui";
import { type Answered, type Plan, YOU } from "@/lib/week";

const LONGEST = 300;
const DAYS = 7;

type Props = {
  path: string;
  plan: Plan;
  everyone: { key: string; name: string }[];
  /** There is a new draft. */
  onPlan: () => void;
};
/** What the user has answered about one sentence. A word is the one that fits several people. */
type Meant = { meant: { [word: string]: string }; who?: string; day?: string };
const NOTHING: Meant = { meant: {} };

/** A change in the user's own words. Only the server's fixed outcomes are shown, in our texts. */
export function SayChange({ path, plan, everyone, onPlan }: Props) {
  const words = useWords();
  const t = words.family;
  const [said, setSaid] = useState("");
  const [answers, setAnswers] = useState<Meant>(NOTHING);
  const [asked, setAsked] = useState<Answered | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  function write(text: string) {
    setSaid(text);
    setAnswers(NOTHING); // they were about the sentence before
    setAsked(null);
    setError(null);
  }

  async function send(given: Meant) {
    setAnswers(given);
    setAsked(null);
    setError(null);
    setBusy(true);
    try {
      const json = { timezone: ownZone(), changes: plan.changes, said: said.trim(), ...given };
      const found = await api<Answered>(`${path}/say`, { method: "POST", json });
      if (found.outcome === "plan") {
        write("");
        onPlan();
      } else if (found.outcome === "missed") {
        setError(t.tellMissed);
      } else {
        setAsked(found);
      }
    } catch (reason) {
      setError(limitReached(reason, words) ?? t.tellMissed); // the words stay in the box
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="flex flex-col gap-4">
      <form
        className="flex flex-col gap-3"
        onSubmit={(event) => {
          event.preventDefault();
          void send(NOTHING);
        }}
      >
        <label className="flex flex-col gap-2">
          <span className={label}>{t.tell}</span>
          <textarea
            required
            rows={3}
            maxLength={LONGEST}
            value={said}
            disabled={busy}
            onChange={(event) => write(event.target.value)}
            className={field}
          />
        </label>
        <p className={hint}>
          {t.tellExample} {t.tellNames}
        </p>
        {said.trim() && !asked && (
          <button type="submit" disabled={busy} className={secondary}>
            {busy ? t.tellWorking : t.tellSend}
          </button>
        )}
      </form>
      {error && (
        <p role="alert" className="text-xl text-danger">
          {error}
        </p>
      )}
      {asked && (
        <Question
          asked={asked}
          plan={plan}
          everyone={everyone}
          onWho={(key) =>
            send(
              asked.word
                ? { ...answers, meant: { ...answers.meant, [asked.word]: key } }
                : { ...answers, who: key },
            )
          }
          onDay={(day) => send({ ...answers, day })}
          onCancel={() => setAsked(null)}
        />
      )}
      {!said && (
        <Record
          atOnce
          calm
          seconds={20}
          start={words.moment.say}
          save={words.save}
          saving={words.calendar.writing}
          onSave={async (clip) => {
            const heard = await api<{ said: string }>(`${path}/hear`, { method: "POST", body: clip });
            write(heard.said.slice(0, LONGEST));
          }}
        />
      )}
    </div>
  );
}

type QuestionProps = {
  asked: Answered;
  plan: Plan;
  everyone: Props["everyone"];
  onWho: (key: string) => void;
  onDay: (day: string) => void;
  onCancel: () => void;
};

function Question({ asked, plan, everyone, onWho, onDay, onCancel }: QuestionProps) {
  const words = useWords();
  const t = words.family;
  const text = {
    who: asked.word ? t.tellWho(asked.word) : t.tellWhoElse,
    day: t.tellDay,
    cannot: t.tellCannot,
  }[asked.outcome as "who" | "day" | "cannot"];
  const fits = asked.could_be.length
    ? everyone.filter((one) => asked.could_be.includes(one.key))
    : everyone;
  const choices =
    asked.outcome === "who"
      ? fits.map(({ key, name }) => ({ key, name, choose: () => onWho(key) }))
      : asked.outcome === "day"
        ? Array.from({ length: DAYS }, (_, n) => laterDate(plan.starts, n)).map((day) => ({
            key: day,
            name: dateText(day, words),
            choose: () => onDay(day),
          }))
        : [];
  return (
    <div role="group" aria-label={text} className="flex flex-col gap-3">
      <p role="status" className="text-xl font-semibold">
        {text}
      </p>
      {choices.map(({ key, name, choose }) => (
        <button key={key} type="button" className={secondary} onClick={choose}>
          {key === YOU ? t.you : name}
        </button>
      ))}
      <button type="button" className={quiet} onClick={onCancel}>
        {words.cancel}
      </button>
    </div>
  );
}
