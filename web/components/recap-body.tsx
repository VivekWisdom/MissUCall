import { hint } from "@/lib/ui";
import { clockIn, dateIn, dateText, ownZone } from "@/lib/times";
import { WORDS, type Words } from "@/lib/words";
import { useWords } from "./screens";

export type Mood = "bright" | "okay" | "low" | "not_sure";

export type Recap = {
  state: "none" | "writing" | "ready" | "failed";
  mood: Mood | null;
  mood_reason: string | null;
  /** Set when the app wrote the reason itself, instead of taking it from their notes. */
  mood_reason_code: "theirs_to_tell" | "too_little" | "in_the_notes" | null;
  notes: { kind: "story" | "fact" | "plan" | "message"; text: string }[];
  question: string | null;
  suggested_at: string | null;
  trend: Mood[];
  call_today: boolean;
};

/** For the person's page, until that uses `useWords().moods`. */
export const MOOD: Record<Mood, string> = WORDS.en.moods;

function when(iso: string, t: Words) {
  const date = new Date(iso);
  const midnight = new Date().setHours(0, 0, 0, 0);
  const days = Math.floor((date.getTime() - midnight) / 86_400_000);
  const time = clockIn(ownZone(), date, t);
  if (days === 0) return t.recap.today(time);
  if (days === 1) return t.recap.tomorrow(time);
  return t.recap.onDate(dateText(dateIn(ownZone(), date), t), time);
}

type Props = {
  recap: Recap;
  person: string;
  /** An older recap, where a time to call no longer means anything. */
  past?: boolean;
};

export function RecapBody({ recap, person, past }: Props) {
  const t = useWords();
  const messages = recap.notes.filter((note) => note.kind === "message");
  // The mood already shows these as its reason.
  const others = recap.notes.filter(
    (note) => note.kind !== "message" && !recap.mood_reason?.includes(note.text),
  );
  const empty = !recap.notes.length && !recap.mood;
  const reason = recap.mood_reason_code;
  const written = recap.notes.length > 0 || recap.question || (recap.mood_reason && !reason);
  const heading = "text-lg font-semibold text-muted";

  return (
    <div className="flex flex-col gap-7">
      {empty && <p className="text-xl">{t.recap.empty}</p>}
      {written && t.writtenInEnglish && <p className={hint}>{t.writtenInEnglish}</p>}
      {recap.call_today && (
        <p className="text-xl font-semibold text-accent">
          {t.recap.callToday(person)}
        </p>
      )}
      {recap.mood && (
        <section>
          <h2 className={heading}>{t.recap.mood}</h2>
          <p className="text-3xl font-semibold">{t.moods[recap.mood]}</p>
          <p className="text-xl">
            {reason ? t.recap.reasons[reason] : <span lang="en">{recap.mood_reason}</span>}
          </p>
          {recap.trend.length > 0 && (
            <p className="mt-1 text-lg text-muted">
              {t.recap.lately(
                recap.trend.map((mood) => t.moods[mood].toLowerCase()).join(t.recap.then),
              )}
            </p>
          )}
        </section>
      )}
      {messages.length > 0 && (
        <section>
          <h2 className={heading}>{t.recap.message}</h2>
          {messages.map((note) => (
            <p key={note.text} lang="en" className="text-xl">
              {note.text}
            </p>
          ))}
        </section>
      )}
      {others.length > 0 && (
        <section>
          <h2 className={heading}>{t.recap.shared}</h2>
          <ul className="flex flex-col gap-2 text-xl">
            {others.map((note) => (
              <li key={note.text} lang="en">{note.text}</li>
            ))}
          </ul>
        </section>
      )}
      {recap.question && (
        <section>
          <h2 className={heading}>{t.recap.nextTime}</h2>
          <p lang="en" className="text-xl">
            {recap.question}
          </p>
        </section>
      )}
      {recap.suggested_at && !past && (
        <section>
          <h2 className={heading}>{t.recap.goodTime}</h2>
          <p className="text-xl">{when(recap.suggested_at, t)}</p>
        </section>
      )}
    </div>
  );
}
