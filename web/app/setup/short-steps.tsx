"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { AnswerHint, PracticeLanguage, usePracticeLanguage } from "@/components/call-language";
import { LoadFailed } from "@/components/load-failed";
import { Record } from "@/components/record";
import { useLoad } from "@/lib/api";
import type { Person } from "@/lib/people";
import { heading, hint, primary, title } from "@/lib/ui";
import type { StepProps } from "./setup-screen";

/** Shown before anything is typed, so nobody finds out afterwards. */
export function Kept({ me, next }: StepProps) {
  return (
    <>
      <div className="flex flex-1 flex-col gap-6">
        <h1 className={title}>What is kept</h1>
        <section className="flex flex-col gap-2">
          <h2 className={heading}>Kept</h2>
          <ul className="flex list-disc flex-col gap-2 pl-6 text-xl">
            <li>Names and details you type</li>
            <li>Short notes and a mood after Meera’s chats</li>
            <li>A copy of your voice, if you record one</li>
          </ul>
        </section>
        <section className="flex flex-col gap-2">
          <h2 className={heading}>Not kept by this app</h2>
          <ul className="flex list-disc flex-col gap-2 pl-6 text-xl">
            <li>Recordings or transcripts of calls</li>
            <li>Anything they ask to keep private</li>
          </ul>
        </section>
        <p className="text-xl">
          {me.is_visitor
            ? "All of it is deleted after three days. You can delete it sooner in My voice."
            : "You can delete all of it at any time in My voice."}
        </p>
        <p className={hint}>
          You should be 18 or over to use this. Sarvam’s AI models listen, talk and write the notes.
          LiveKit carries the sound.{" "}
          <Link href="/privacy" className="underline underline-offset-4">
            More about privacy
          </Link>
        </p>
      </div>
      <button type="button" onClick={next} className={primary}>
        Next
      </button>
    </>
  );
}

/** A blocked microphone breaks the recording and the practice call, so find out here. */
export function Sound({ next }: StepProps) {
  return (
    <div className="flex flex-1 flex-col gap-6">
      <h1 className={title}>Check your sound</h1>
      <p className="text-xl">
        Say a few words, then play them back. If you hear yourself, your microphone and speaker both
        work.
      </p>
      <Record
        seconds={4}
        start="Try the microphone"
        save="I can hear myself"
        saving="One moment…"
        onSave={async () => next()}
      />
      <p className={hint}>
        This stays in your browser. If the microphone is blocked, allow it from the icon next to the
        web address. If you hear nothing, turn the volume up or try another microphone.
      </p>
    </div>
  );
}

export function Practice({ me }: StepProps) {
  const router = useRouter();
  const { data: people, failed, reload } = useLoad<Person[]>("/api/people");
  const person = people?.find((one) => one.is_practice);
  const practice = usePracticeLanguage(person, reload);
  if (!person) return failed ? <LoadFailed error={failed} onRetry={reload} /> : <p className={hint}>Loading…</p>;
  return (
    <>
      <div className="flex flex-1 flex-col gap-5">
        <h1 className={title}>Try a call</h1>
        <p className="text-xl">
          {person.name} is a practice person, and you play both sides. Nobody is really called.
        </p>
        <PracticeLanguage practice={practice} offered={me.call_languages} />
        <ol className="flex list-decimal flex-col gap-2 pl-6 text-xl">
          <li>Ring them, then open their side.</li>
          <li>
            <AnswerHint person={person.name} language={practice.language} />
          </li>
          <li>Back on your side, press Join to talk, or Not now to let Meera chat with them.</li>
        </ol>
        <p className={hint}>
          Use headphones, or open their side on your phone, so the two sides don’t echo. Choose Not
          now to see a recap.
        </p>
      </div>
      <button
        type="button"
        disabled={practice.saving}
        onClick={() => router.push("/ring?setup=1")}
        className={primary}
      >
        Start the practice call
      </button>
    </>
  );
}

export function Ready({ next }: StepProps) {
  const { data: people } = useLoad<Person[]>("/api/people");
  const practice = people?.find((one) => one.is_practice);
  return (
    <>
      <div className="flex flex-1 flex-col gap-5">
        <h1 className={title}>You’re ready</h1>
        <p className="text-xl">
          Each day, Today suggests one person to call, and what to ask them.
        </p>
        <ul className="flex list-disc flex-col gap-2 pl-6 text-xl">
          <li>
            <b className="font-semibold">People</b> has their details, their yes, and past chats.
          </li>
          <li>
            <b className="font-semibold">My voice</b> has your name and recordings. You can also
            delete everything there.
          </li>
        </ul>
        {practice && (
          <Link
            href={`/people/${practice.id}`}
            className="text-xl font-semibold underline underline-offset-4"
          >
            See {practice.name}’s chats and recaps
          </Link>
        )}
      </div>
      <button type="button" onClick={next} className={primary}>
        Go to Today
      </button>
    </>
  );
}
