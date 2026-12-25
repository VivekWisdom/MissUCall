"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useState } from "react";
import { Confirm } from "@/components/confirm";
import { LoadFailed } from "@/components/load-failed";
import { MOOD, type Mood, type Recap, RecapBody } from "@/components/recap-body";
import { ApiError, api, useLoad } from "@/lib/api";
import { lastTalked, type Person, WHY_NOT } from "@/lib/people";
import { heading, hint, primary, quiet, secondary, title } from "@/lib/ui";
import { PersonForm } from "../person-form";

type Detail = Person & {
  recaps: (Recap & { id: string; created_at: string; is_sample: boolean })[];
  trend: Mood[];
};

function day(iso: string) {
  return new Date(iso).toLocaleDateString("en-IN", { day: "numeric", month: "long" });
}

export function PersonScreen({ id }: { id: string }) {
  const router = useRouter();
  const path = `/api/people/${encodeURIComponent(id)}`;
  const { data: person, failed, reload } = useLoad<Detail>(path);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState(false);
  const [saidYes, setSaidYes] = useState(false);
  const [editing, setEditing] = useState(false);

  if (!person) {
    if (failed instanceof ApiError && [404, 422].includes(failed.status)) {
      return (
        <div className="flex flex-1 flex-col justify-center gap-4">
          <p className="text-xl">This person isn’t here any more.</p>
          <Link href="/people" className={secondary}>
            Back to People
          </Link>
        </div>
      );
    }
    return failed ? <LoadFailed error={failed} onRetry={reload} /> : <p className={hint}>Loading…</p>;
  }

  async function send(change: () => Promise<void>, then: () => void = reload) {
    setBusy(true);
    setError(false);
    try {
      await change();
      then();
    } catch {
      setError(true);
    } finally {
      setBusy(false);
    }
  }

  const stories = person.recaps.flatMap((recap) =>
    recap.notes
      .filter((note) => note.kind === "story")
      .map((note) => ({ text: note.text, when: recap.created_at })),
  );

  return (
    <>
      <header className="flex flex-col gap-1">
        <h1 className={title}>{person.name}</h1>
        <p className="text-xl text-muted">
          {person.is_practice ? "Practice person, played by you" : `Your ${person.relation}`}.{" "}
          {lastTalked(person.days_since)}.
        </p>
      </header>
      {error && (
        <p role="alert" className="text-xl text-danger">
          That didn’t save. Try again.
        </p>
      )}

      {!person.is_practice && !person.stopped && !person.consent_at && (
        <section className="flex flex-col gap-4">
          <h2 className={heading}>Ask them first</h2>
          <p className="text-xl">
            Tell them an AI will ring in a copy of your voice, and will always say it’s an AI. It
            passes on what they share{person.is_adult && " and how they seem"}, except what they ask
            it to keep. They can say “stop calling me” at any time.
          </p>
          <label className="flex items-start gap-4 text-xl">
            <input
              type="checkbox"
              checked={saidYes}
              onChange={(event) => setSaidYes(event.target.checked)}
              className="mt-1 size-6 shrink-0 accent-accent"
            />
            I told {person.name} this, and they said yes.
          </label>
          <button
            type="button"
            disabled={busy || !saidYes}
            className={primary}
            onClick={() =>
              send(() => api(`${path}/consent`, { method: "POST", json: { agreed: true } }))
            }
          >
            Save their yes
          </button>
        </section>
      )}

      <div className="flex flex-col gap-3">
        {person.cannot_ring ? (
          (person.stopped || person.consent_at) && (
            <p className="text-xl">{WHY_NOT[person.cannot_ring]}</p>
          )
        ) : (
          <Link href={`/ring?person=${person.id}`} className={primary}>
            Have the app ring them
          </Link>
        )}
        {person.days_since !== 0 && (
          <button
            type="button"
            disabled={busy}
            className={secondary}
            onClick={() => send(() => api(`${path}/talked`, { method: "POST" }))}
          >
            We talked today
          </button>
        )}
      </div>

      {person.trend.length > 0 && (
        <section className="flex flex-col gap-1">
          <h2 className={heading}>Mood lately</h2>
          <p className="text-xl">
            {person.trend.map((mood, i) => (i ? MOOD[mood].toLowerCase() : MOOD[mood])).join(", then ")}
          </p>
          <p className={hint}>From what they said, oldest first.</p>
        </section>
      )}

      {stories.length > 0 && (
        <section className="flex flex-col gap-3">
          <h2 className={heading}>Stories they told</h2>
          <ul className="flex flex-col gap-3 text-xl">
            {stories.map(({ text, when }) => (
              <li key={text}>
                {text} <span className={hint}>{day(when)}</span>
              </li>
            ))}
          </ul>
        </section>
      )}

      {person.recaps.length > 0 && (
        <section className="flex flex-col gap-2">
          <h2 className={heading}>Chats with Meera</h2>
          {person.recaps.some((recap) => recap.is_sample) && (
            <p className={hint}>
              The samples are made up, so you can see how this looks. Your own chats appear here too.
            </p>
          )}
          {person.recaps.map((recap, index) => (
            <details key={recap.id} open={index === 0} className="border-t border-foreground/10 py-3">
              <summary className="min-h-12 cursor-pointer text-xl font-semibold">
                {day(recap.created_at)}
                {recap.is_sample && <span className={`${hint} font-normal`}> · Sample</span>}
              </summary>
              <div className="pt-3 pb-2">
                <RecapBody recap={recap} person={person.name} past />
              </div>
            </details>
          ))}
        </section>
      )}

      <section className="flex flex-col gap-3">
        {editing ? (
          <>
            <h2 className={heading}>Their details</h2>
            <PersonForm
              person={person}
              busy={busy}
              submit="Save"
              onSubmit={(values) =>
                send(
                  () => api(path, { method: "PATCH", json: values }),
                  () => {
                    setEditing(false);
                    reload();
                  },
                )
              }
            />
            <button type="button" onClick={() => setEditing(false)} className={quiet}>
              Cancel
            </button>
          </>
        ) : (
          <button type="button" onClick={() => setEditing(true)} className={secondary}>
            Edit their details
          </button>
        )}
        {!person.is_practice && person.consent_at && !person.stopped && (
          <Confirm
            ask="They no longer agree to calls"
            warning={`The app will stop ringing ${person.name} until they say yes again.`}
            confirm="Take back their yes"
            busy={busy}
            onConfirm={() => send(() => api(`${path}/consent`, { method: "DELETE" }))}
          />
        )}
        <Confirm
          ask={person.is_practice ? "Start over" : `Delete ${person.name}`}
          warning={
            person.is_practice
              ? "This deletes every practice call, recap and memory. It can’t be undone."
              : `This deletes ${person.name} with every call, recap and memory. It can’t be undone.`
          }
          confirm="Delete everything"
          busy={busy}
          onConfirm={() =>
            send(
              () => api(path, { method: "DELETE" }),
              () => router.push("/people"),
            )
          }
        />
      </section>
    </>
  );
}
