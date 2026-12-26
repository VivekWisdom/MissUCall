"use client";

import Link from "next/link";
import { useState } from "react";
import { SendLink } from "@/app/ring/send-link";
import { ApiError, api, askForSound, explain, useLoad } from "@/lib/api";
import type { CallLanguage } from "@/lib/call-languages";
import { useClip } from "@/lib/clip";
import { htmlLang, langOf } from "@/lib/languages";
import type { Me, Person } from "@/lib/people";
import { dayAndMonth } from "@/lib/times";
import { MESSAGE_PAGE } from "@/lib/to-them";
import { field, hint, label, primary, quiet, secondary } from "@/lib/ui";
import type { Words } from "@/lib/words";
import { Fold } from "./fold";
import { Record } from "./record";
import { useWords } from "./screens";

const LONGEST = 300; // as in core/message.py

type Draft = { wrote: string; says: string; language: CallLanguage; back: string | null };
type Sent = {
  id: string;
  wrote: string;
  created_at: string;
  opened_at: string | null;
  answer: string | null;
  answer_shown: string | null;
  urgent: boolean;
};
type Props = { person: Person };

function whyItFailed(error: unknown, words: Words) {
  const t = words.family;
  const detail = error instanceof ApiError ? error.detail : null;
  const known: Record<string, string> = {
    ...words.whyNot,
    ...{ no_voice: t.sayNoVoice, not_translated: t.sayNotTranslated, hear_again: t.sayAgain },
  };
  return (typeof detail === "string" && known[detail]) || explain(error, t.sayFailed, words);
}

/** Messages in the user's own voice, on someone's page. Only where they are switched on. */
export function VoiceMessage({ person }: Props) {
  const { data: me } = useLoad<Me>("/api/me");
  if (!me?.can_send_messages) return null;
  return <Section person={person} hasVoice={me.styles.some((style) => style.recorded)} />;
}

function Section({ person, hasVoice }: Props & { hasVoice: boolean }) {
  const words = useWords();
  const t = words.family;
  const path = `/api/people/${person.id}/messages`;
  const { data: sent, reload } = useLoad<Sent[]>(path);
  // Nothing more goes to someone who can't be called. What they answered stays.
  if (person.cannot_ring && !sent?.length) return null;
  return (
    // Open by itself once they answered: an answer may ask for help.
    <Fold title={t.sayTitle} open={sent?.some((one) => one.answer || one.urgent)}>
      {!person.cannot_ring &&
        (hasVoice ? (
          <Compose person={person} onSent={reload} />
        ) : (
          <>
            <p className="text-xl">{t.sayNoVoice}</p>
            <Link href="/voice" className={secondary}>
              {words.voice.title}
            </Link>
          </>
        ))}
      {sent && sent.length > 0 && <SentOnes sent={sent} path={path} onChange={reload} />}
    </Fold>
  );
}

function Compose({ person, onSent }: Props & { onSent: () => void }) {
  const words = useWords();
  const t = words.family;
  const path = `/api/people/${person.id}/messages`;
  const clip = useClip();
  const [text, setText] = useState("");
  const [draft, setDraft] = useState<Draft | null>(null);
  const [approval, setApproval] = useState<string | null>(null);
  const [link, setLink] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function run(change: () => Promise<void>) {
    setBusy(true);
    setError(null);
    try {
      await change();
    } catch (reason) {
      setError(whyItFailed(reason, words));
      // What was heard no longer counts, so they can only listen again.
      if (reason instanceof ApiError && reason.detail === "hear_again") forgetSound();
    } finally {
      setBusy(false);
    }
  }

  function forgetSound() {
    clip.clear();
    setApproval(null);
  }

  function changeWords() {
    forgetSound();
    setDraft(null);
    setError(null);
  }

  const problem = error && (
    <p role="alert" className="text-xl text-danger">
      {error}
    </p>
  );

  if (link && draft) {
    return (
      <SendLink
        message={MESSAGE_PAGE[draft.language].invite(person.name)}
        language={draft.language}
        link={link}
        note={t.sayLink}
      />
    );
  }

  if (!draft) {
    return (
      <form
        className="flex flex-col gap-4"
        onSubmit={(event) => {
          event.preventDefault();
          void run(async () => {
            setDraft(await api<Draft>(`${path}/draft`, { method: "POST", json: { text } }));
          });
        }}
      >
        <p className="text-xl">{t.sayAbout(person.name)}</p>
        <label className="flex flex-col gap-2">
          <span className={label}>{t.sayWords}</span>
          <textarea
            required
            rows={3}
            maxLength={LONGEST}
            value={text}
            onChange={(event) => setText(event.target.value)}
            className={`${field} py-3`}
          />
        </label>
        {problem}
        {text.trim() ? (
          <button type="submit" disabled={busy} className={primary}>
            {busy ? t.sayPreparing : t.sayNext}
          </button>
        ) : (
          <Record
            atOnce
            calm
            seconds={28}
            start={t.saySpeak}
            save={words.save}
            saving={words.calendar.writing}
            onSave={async (said) => {
              const found = await api<{ text: string }>(`${path}/say`, {
                method: "POST",
                body: said,
              });
              setText(found.text);
            }}
          />
        )}
      </form>
    );
  }

  const { wrote, says } = draft;
  const loading = clip.state === "loading";
  return (
    <div className="flex flex-col gap-4">
      <div>
        <p className={label}>{t.sayTheirs}</p>
        <p lang={htmlLang(draft.language)} className="border-l-4 border-accent py-1 pl-4 text-xl whitespace-pre-line">
          {says}
        </p>
      </div>
      {draft.back && (
        <div>
          <p className={label}>{t.sayBack}</p>
          <p lang={langOf(draft.back)} className="text-xl whitespace-pre-line">
            {draft.back}
          </p>
        </div>
      )}
      {problem}
      {clip.heard && approval && (
        <button
          type="button"
          disabled={busy}
          className={primary}
          onClick={() =>
            run(async () => {
              const { code } = await api<{ code: string }>(path, {
                method: "POST",
                json: { wrote, says, approval },
              });
              clip.stop();
              // The code sits after the # so that it never reaches a server log.
              setLink(`${window.location.origin}/message?in=${draft.language}#${code}`);
              onSent();
            })
          }
        >
          {t.saySend}
        </button>
      )}
      <button
        type="button"
        disabled={busy || loading || clip.state === "playing"}
        className={clip.heard ? secondary : primary}
        onClick={() =>
          run(() =>
            clip.play(async () => {
              const { url, headers } = await askForSound(`${path}/hear`, { wrote, says });
              setApproval(headers.get("X-Approval"));
              return url;
            }),
          )
        }
      >
        {loading ? t.sayPreparing : t.sayHear}
      </button>
      {!clip.heard && <p className={hint}>{t.sayListen}</p>}
      <button type="button" disabled={busy} className={quiet} onClick={changeWords}>
        {t.sayChange}
      </button>
    </div>
  );
}

function SentOnes({ sent, path, onChange }: { sent: Sent[]; path: string; onChange: () => void }) {
  const words = useWords();
  const t = words.family;
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState(false);

  async function remove(id: string) {
    setBusy(true);
    setError(false);
    try {
      await api(`${path}/${id}`, { method: "DELETE" });
      onChange();
    } catch {
      setError(true);
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="flex flex-col gap-2">
      <h3 className={label}>{t.saySent}</h3>
      {error && (
        <p role="alert" className="text-xl text-danger">
          {words.didntSave}
        </p>
      )}
      <ul className="flex flex-col divide-y divide-foreground/10">
        {sent.map((one) => (
          <li key={one.id}>
            <details open={one.urgent}>
              <summary className="min-h-14 cursor-pointer py-3 text-xl">
                <span lang={langOf(one.wrote)}>{one.wrote}</span>
                <span className={`block ${one.urgent ? "font-semibold text-danger" : hint}`}>
                  {dayAndMonth(new Date(one.created_at), words)} ·{" "}
                  {one.answer ? t.sayAnswer : one.opened_at ? t.sayHeard : t.sayUnheard}
                </span>
              </summary>
              <div className="flex flex-col items-start gap-2 pb-2 text-xl">
                {one.urgent && <p className="font-semibold text-danger">{t.sayUrgent}</p>}
                {one.answer && (
                  <p lang={langOf(one.answer_shown ?? one.answer)} className="whitespace-pre-line">
                    {one.answer_shown ?? one.answer}
                  </p>
                )}
                {one.answer && one.answer_shown && (
                  <details>
                    <summary className={`${hint} cursor-pointer`}>{t.sayOwnWords}</summary>
                    <p lang={langOf(one.answer)} className="whitespace-pre-line">
                      {one.answer}
                    </p>
                  </details>
                )}
                <button type="button" disabled={busy} className={quiet} onClick={() => remove(one.id)}>
                  {t.sayRemove}
                </button>
              </div>
            </details>
          </li>
        ))}
      </ul>
    </div>
  );
}

type Answered = { person_id: number; name: string; urgent: boolean };

/** On Today: who answered one in the last two days. */
export function Answers() {
  const { data: me } = useLoad<Me>("/api/me");
  return me?.can_send_messages ? <AnswerList /> : null;
}

function AnswerList() {
  const words = useWords();
  const { data: answers } = useLoad<Answered[]>("/api/messages/answers");
  if (!answers?.length) return null;
  return (
    <ul className="flex flex-col gap-2 rounded-2xl border-2 border-foreground/20 px-5 py-4 text-xl">
      {answers.map(({ person_id, name, urgent }) => (
        <li key={person_id} data-urgent={urgent || undefined}>
          <p className="font-semibold">{name}</p>
          <p className={urgent ? "font-semibold text-danger" : ""}>
            {urgent ? words.family.sayUrgent : words.family.answered}
          </p>
          <Link href={`/people/${person_id}`} className={`${quiet} flex items-center`}>
            {words.setupReady.see(name)}
          </Link>
        </li>
      ))}
    </ul>
  );
}
