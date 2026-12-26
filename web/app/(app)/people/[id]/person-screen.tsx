"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useState } from "react";
import { AskFirst } from "@/components/ask-first";
import { CallsWith } from "@/components/calls-with";
import { Confirm } from "@/components/confirm";
import { Fold } from "@/components/fold";
import { LoadFailed } from "@/components/load-failed";
import { type Mood, type Recap, RecapBody } from "@/components/recap-body";
import { Loading } from "@/components/loading";
import { Moments } from "@/components/moments";
import { useWords } from "@/components/screens";
import { Thread } from "@/components/thread";
import { VoiceMessage } from "@/components/voice-message";
import { ApiError, api, useLoad } from "@/lib/api";
import { langOf } from "@/lib/languages";
import { lastTalked, type Me, type Person, relationInside } from "@/lib/people";
import { dayAndMonth } from "@/lib/times";
import { heading, hint, primary, quiet, secondary, title } from "@/lib/ui";
import { PersonForm } from "../person-form";
import { AppInvite } from "./app-invite";
import { Connection } from "./connection";
import { RingTheirPhone } from "./ring-their-phone";
import { TheirNumber } from "./their-number";
import { type BetterTime, TheirTimes } from "./their-times";

type Detail = Person & {
  recaps: (Recap & { id: string; created_at: string; is_sample: boolean; incoming: boolean })[];
  trend: Mood[];
  better_time: BetterTime | null;
};

export function PersonScreen({ id }: { id: string }) {
  const router = useRouter();
  const words = useWords();
  const t = words.person;
  const path = `/api/people/${encodeURIComponent(id)}`;
  const { data: person, failed, reload } = useLoad<Detail>(path);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState(false);
  const [editing, setEditing] = useState(false);
  const [changes, setChanges] = useState(0); // to what they kept
  const { data: me } = useLoad<Me>("/api/me");

  if (!person) {
    if (failed instanceof ApiError && [404, 422].includes(failed.status)) {
      return (
        <div className="flex flex-1 flex-col justify-center gap-4">
          <p className="text-xl">{words.personGone}</p>
          <Link href="/people" className={secondary}>
            {words.backToPeople}
          </Link>
        </div>
      );
    }
    return failed ? <LoadFailed error={failed} onRetry={reload} /> : <Loading />;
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

  const day = (iso: string) => dayAndMonth(new Date(iso), words);
  const talked = lastTalked(person.days_since, words);
  const [newest, ...older] = person.recaps;
  const sampled = person.recaps.some((recap) => recap.is_sample);
  const marks = (recap: Detail["recaps"][number]) => (
    <>
      {recap.is_sample && <span className={`${hint} font-normal`}> · {t.sample}</span>}
      {recap.incoming && <span className={`${hint} font-normal`}> · {words.line.rang}</span>}
    </>
  );

  return (
    <>
      <header className="flex flex-col gap-1">
        <h1 className={title}>{person.name}</h1>
        <p className="text-xl text-muted">
          {person.is_practice
            ? t.practice(talked)
            : t.yours(relationInside(person.relation, words), talked)}
        </p>
      </header>
      {error && (
        <p role="alert" className="text-xl text-danger">
          {words.didntSave}
        </p>
      )}

      {person.may_have_stopped && (
        <section className="flex flex-col gap-4 rounded-2xl border-2 border-danger px-5 py-4">
          <h2 className={heading}>{t.didTheyStop}</h2>
          <p className="text-xl">{t.didTheyStopText}</p>
          <AskFirst person={person} again={person.consent_at !== null} onDone={reload} />
          <Confirm
            red
            ask={t.noMoreCalls}
            warning={t.noMoreCallsWarning(person.name)}
            confirm={t.noMoreCallsYes}
            busy={busy}
            onConfirm={() => send(() => api(`${path}/stopped`, { method: "POST" }), reload)}
          />
        </section>
      )}
      {!person.is_practice && !person.stopped && !person.may_have_stopped && !person.consent_at && (
        <section className="flex flex-col gap-4">
          <h2 className={heading}>{t.askFirst}</h2>
          <AskFirst person={person} onDone={reload} />
        </section>
      )}

      <div className="flex flex-col gap-3">
        {person.cannot_ring ? (
          person.cannot_ring !== "no_consent" &&
          person.cannot_ring !== "may_have_stopped" &&
          person.connection !== "ended" && (
            <p className="text-xl">{words.whyNot[person.cannot_ring]}</p>
          )
        ) : (
          <Link href={`/ring?person=${person.id}`} className={primary}>
            {person.is_practice
              ? words.practiceCall
              : person.connection === "on"
                ? words.ring.call(person.name)
                : words.sendLink}
          </Link>
        )}
        {person.days_since !== 0 && (
          <button
            type="button"
            disabled={busy}
            className={secondary}
            onClick={() => send(() => api(`${path}/talked`, { method: "POST" }))}
          >
            {t.talkedToday}
          </button>
        )}
      </div>

      {newest && (
        <section className="flex flex-col gap-3">
          <h2 className={heading}>
            {day(newest.created_at)}
            {marks(newest)}
          </h2>
          {newest.is_sample && <p className={hint}>{t.samples}</p>}
          <RecapBody recap={newest} person={person.name} past />
        </section>
      )}

      <div>
        <VoiceMessage person={person} />

        <Thread
          person={person}
          version={`${person.days_since} ${changes}`}
          samples={person.recaps
            .filter((recap) => recap.is_sample)
            .flatMap((recap) => recap.notes.map((note) => note.text))}
        />

        {!person.is_practice && !person.stopped && (
          <TheirTimes
            person={person}
            better={person.better_time}
            busy={busy}
            onSave={(availability, then) =>
              send(
                () => api(path, { method: "PATCH", json: { availability } }),
                () => {
                  then?.();
                  reload();
                },
              )
            }
          />
        )}

        <Connection person={person} onDone={reload} />
        <RingTheirPhone key={person.phone_ending} person={person} />

        <Fold title={words.moment.title}>
          <Moments person={person} onChange={() => setChanges((now) => now + 1)} />
        </Fold>

        {(older.length > 0 || stories.length > 0 || person.trend.length > 0) && (
          <Fold title={t.chats}>
            {sampled && <p className={hint}>{t.samples}</p>}
            {person.trend.length > 0 && (
              <section className="flex flex-col gap-1">
                <h2 className={heading}>{t.moodLately}</h2>
                <p className="text-xl">
                  {person.trend
                    .map((mood, i) => (i ? words.moods[mood].toLowerCase() : words.moods[mood]))
                    .join(words.recap.then)}
                </p>
                <p className={hint}>{t.moodLatelyHint}</p>
              </section>
            )}

            {stories.length > 0 && (
              <section className="flex flex-col gap-3">
                <h2 className={heading}>{t.stories}</h2>
                <ul className="flex flex-col gap-3 text-xl">
                  {stories.map(({ text, when }) => (
                    <li key={text}>
                      <span lang={langOf(text)}>{text}</span>{" "}
                      <span className={hint}>{day(when)}</span>
                    </li>
                  ))}
                </ul>
              </section>
            )}

            {older.length > 0 && (
              <section className="flex flex-col gap-2">
                {older.map((recap) => (
                  <details key={recap.id} className="border-t border-foreground/10 py-3">
                    <summary className="min-h-12 cursor-pointer text-xl font-semibold">
                      {day(recap.created_at)}
                      {marks(recap)}
                    </summary>
                    <div className="pt-3 pb-2">
                      <RecapBody recap={recap} person={person.name} past />
                    </div>
                  </details>
                ))}
              </section>
            )}
          </Fold>
        )}

        <Fold title={words.declutter.theirSettings(person.name)}>
          <TheirNumber person={person} onDone={reload} />

          {!person.stopped && person.connection === "none" && <AppInvite person={person} />}

          {me && !editing && (
            <section className="flex flex-col gap-3">
              <h2 className={heading}>{words.settings.calls}</h2>
              <p className={hint}>{words.settings.callsHint}</p>
              <CallsWith person={person} offered={me.call_languages} onSaved={reload} />
              {!person.is_practice && <p className={hint}>{words.settings.theirName}</p>}
            </section>
          )}

          {editing ? (
            <>
              <h2 className={heading}>{t.details}</h2>
              <PersonForm
                person={person}
                busy={busy}
                submit={words.save}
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
                {words.cancel}
              </button>
            </>
          ) : (
            <button type="button" onClick={() => setEditing(true)} className={secondary}>
              {t.edit}
            </button>
          )}
          {!person.is_practice &&
            person.connection === "none" &&
            person.consent_at &&
            !person.stopped &&
            !person.may_have_stopped && (
            <Confirm
              ask={t.noLongerAgrees}
              warning={t.noLongerAgreesWarning(person.name)}
              confirm={t.takeBackYes}
              busy={busy}
              onConfirm={() => send(() => api(`${path}/consent`, { method: "DELETE" }))}
            />
          )}
          <Confirm
            ask={person.is_practice ? t.startOver : t.remove(person.name)}
            warning={person.is_practice ? t.startOverWarning : t.removeWarning(person.name)}
            confirm={t.deleteEverything}
            busy={busy}
            onConfirm={() =>
              send(
                () => api(path, { method: "DELETE" }),
                () => router.push("/people"),
              )
            }
          />
        </Fold>
      </div>
    </>
  );
}
