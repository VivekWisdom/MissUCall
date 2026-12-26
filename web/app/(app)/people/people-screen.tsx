"use client";

import Link from "next/link";
import { LoadFailed } from "@/components/load-failed";
import { Loading } from "@/components/loading";
import { useWords } from "@/components/screens";
import { useLoad } from "@/lib/api";
import { inOrder } from "@/lib/order";
import { lastTalked, type Person, relationName } from "@/lib/people";
import { hint, primary, title } from "@/lib/ui";
import type { Words } from "@/lib/words";

function standing(person: Person, words: Words) {
  const t = words.people;
  if (person.connection === "ended") return words.account.apart(person.name);
  if (person.stopped) return t.stopped;
  if (person.may_have_stopped) return t.mayHaveStopped;
  if (person.is_practice) return t.youPlayThem;
  return person.consent_at ? null : t.notAsked;
}

function about({ is_practice, relation, days_since }: Person, t: Words) {
  const who = is_practice ? t.people.practice : relationName(relation, t);
  return t.people.line(who, lastTalked(days_since, t));
}

export function PeopleScreen() {
  const { data, failed, reload } = useLoad<Person[]>("/api/people");
  const t = useWords();
  if (!data) return failed ? <LoadFailed error={failed} onRetry={reload} /> : <Loading />;
  return (
    <>
      <h1 className={title}>{t.people.title}</h1>
      <ul className="flex flex-1 flex-col divide-y divide-foreground/10">
        {inOrder(data).map((person) => (
          <li key={person.id}>
            <Link
              href={`/people/${person.id}`}
              className="flex flex-col gap-1 py-5 focus-visible:outline-4 focus-visible:outline-foreground"
            >
              <span className="text-2xl font-semibold">{person.name}</span>
              <span className={hint}>{about(person, t)}</span>
              {standing(person, t) && (
                <span className={`text-lg ${person.may_have_stopped ? "text-danger" : "text-accent"}`}>{standing(person, t)}</span>
              )}
            </Link>
          </li>
        ))}
      </ul>
      {/* Stays above the tabs, however long the list is. */}
      <div className="sticky bottom-16 -my-3 bg-background py-3">
        <Link href="/people/new" className={primary}>
          {t.addSomeone}
        </Link>
      </div>
    </>
  );
}
