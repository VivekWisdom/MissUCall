"use client";

import Link from "next/link";
import { LoadFailed } from "@/components/load-failed";
import { Loading } from "@/components/loading";
import { useWords } from "@/components/screens";
import { useLoad } from "@/lib/api";
import { capitalise, type Person } from "@/lib/people";
import { hint, primary, title } from "@/lib/ui";
import type { Words } from "@/lib/words";

function standing(person: Person, t: Words["people"]) {
  if (person.stopped) return t.stopped;
  if (person.is_practice) return t.youPlayThem;
  return person.consent_at ? null : t.notAsked;
}

function about({ is_practice, relation, days_since: days }: Person, t: Words) {
  const known: Record<string, string> = t.relations;
  const who = is_practice ? t.people.practice : (known[relation] ?? capitalise(relation));
  if (days === null) return t.people.line(who, t.people.talkedUnknown);
  return t.people.line(who, days === 0 ? t.people.talkedToday : t.people.talked(days));
}

export function PeopleScreen() {
  const { data, failed, reload } = useLoad<Person[]>("/api/people");
  const t = useWords();
  if (!data) return failed ? <LoadFailed error={failed} onRetry={reload} /> : <Loading />;
  return (
    <>
      <h1 className={title}>{t.people.title}</h1>
      <ul className="flex flex-1 flex-col divide-y divide-foreground/10">
        {data.map((person) => (
          <li key={person.id}>
            <Link
              href={`/people/${person.id}`}
              className="flex flex-col gap-1 py-5 focus-visible:outline-4 focus-visible:outline-foreground"
            >
              <span className="text-2xl font-semibold">{person.name}</span>
              <span className={hint}>{about(person, t)}</span>
              {standing(person, t.people) && (
                <span className="text-lg text-accent">{standing(person, t.people)}</span>
              )}
            </Link>
          </li>
        ))}
      </ul>
      <Link href="/people/new" className={primary}>
        {t.addSomeone}
      </Link>
    </>
  );
}
