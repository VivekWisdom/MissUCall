"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { AnswerHint, PracticeLanguage, usePracticeLanguage } from "@/components/call-language";
import { KeepSpace } from "@/components/keep-space";
import { LoadFailed } from "@/components/load-failed";
import { Loading } from "@/components/loading";
import { Marked } from "@/components/marked";
import { OwnHours } from "@/components/own-hours";
import { Record } from "@/components/record";
import { useWords } from "@/components/screens";
import { useLoad } from "@/lib/api";
import type { Person } from "@/lib/people";
import { heading, hint, primary, title } from "@/lib/ui";
import type { StepProps } from "./setup-screen";

/** Shown before anything is typed, so nobody finds out afterwards. */
export function Kept({ me, next }: StepProps) {
  const words = useWords();
  const t = words.setupKept;
  return (
    <>
      <div className="flex flex-1 flex-col gap-6">
        <h1 className={title}>{t.title}</h1>
        <section className="flex flex-col gap-2">
          <h2 className={heading}>{t.kept}</h2>
          <ul className="flex list-disc flex-col gap-2 pl-6 text-xl">
            <li>{t.details}</li>
            <li>{t.notes}</li>
            <li>{t.voice}</li>
          </ul>
        </section>
        <section className="flex flex-col gap-2">
          <h2 className={heading}>{t.notKept}</h2>
          <ul className="flex list-disc flex-col gap-2 pl-6 text-xl">
            <li>{t.recordings}</li>
            <li>{t.secrets}</li>
          </ul>
        </section>
        <p className="text-xl">{me.is_visitor ? t.visitor : t.owner}</p>
        <p className={hint}>
          {t.who}{" "}
          <Link href="/privacy" className="underline underline-offset-4">
            {t.privacy}
          </Link>
        </p>
      </div>
      <button type="button" onClick={next} className={primary}>
        {words.next}
      </button>
    </>
  );
}

/** A blocked microphone breaks the recording and the practice call, so find out here. */
export function Sound({ next }: StepProps) {
  const words = useWords();
  const t = words.setupSound;
  return (
    <div className="flex flex-1 flex-col gap-6">
      <h1 className={title}>{t.title}</h1>
      <p className="text-xl">{t.text}</p>
      <Record
        seconds={4}
        start={t.start}
        save={t.works}
        saving={words.oneMoment}
        onSave={async () => next()}
      />
      <p className={hint}>{t.hint}</p>
    </div>
  );
}

/** Skipping it leaves 9 AM to 8 PM. */
export function Hours({ next }: StepProps) {
  const words = useWords();
  return (
    <div className="flex flex-1 flex-col gap-5">
      <h1 className={title}>{words.account.hours}</h1>
      <p className="text-xl">{words.account.hoursAbout}</p>
      <OwnHours save={words.next} onSaved={next} />
    </div>
  );
}

export function Practice({ me }: StepProps) {
  const t = useWords().setupPractice;
  const router = useRouter();
  const { data: people, failed, reload } = useLoad<Person[]>("/api/people");
  const person = people?.find((one) => one.is_practice);
  const practice = usePracticeLanguage(person, reload);
  if (!person) return failed ? <LoadFailed error={failed} onRetry={reload} /> : <Loading />;
  return (
    <>
      <div className="flex flex-1 flex-col gap-5">
        <h1 className={title}>{t.title}</h1>
        <p className="text-xl">{t.text(person.name)}</p>
        <PracticeLanguage practice={practice} offered={me.call_languages} />
        <ol className="flex list-decimal in-[[lang=bn]]:[list-style-type:bengali] flex-col gap-2 pl-6 text-xl">
          <li>{t.ringThem}</li>
          <li>
            <AnswerHint person={person.name} language={practice.language} />
          </li>
          <li>{t.joinOrNot}</li>
        </ol>
        <p className={hint}>{t.headphones}</p>
      </div>
      <button
        type="button"
        disabled={practice.saving}
        onClick={() => router.push("/ring?setup=1")}
        className={primary}
      >
        {t.start}
      </button>
    </>
  );
}

export function Ready({ me, next }: StepProps) {
  const t = useWords().setupReady;
  const { data: people } = useLoad<Person[]>("/api/people");
  const practice = people?.find((one) => one.is_practice);
  return (
    <>
      <div className="flex flex-1 flex-col gap-5">
        <h1 className={title}>{t.title}</h1>
        <p className="text-xl">{t.text}</p>
        <ul className="flex list-disc flex-col gap-2 pl-6 text-xl">
          {[t.people, t.voice].map((text) => (
            <li key={text}>
              <Marked text={text}>{(page) => <b className="font-semibold">{page}</b>}</Marked>
            </li>
          ))}
        </ul>
        {practice && (
          <Link
            href={`/people/${practice.id}`}
            className="text-xl font-semibold underline underline-offset-4"
          >
            {t.see(practice.name)}
          </Link>
        )}
        <KeepSpace me={me} />
      </div>
      <button type="button" onClick={next} className={primary}>
        {t.go}
      </button>
    </>
  );
}
