"use client";

import Link from "next/link";
import { LoadFailed } from "@/components/load-failed";
import { useLoad } from "@/lib/api";
import { capitalise, lastTalked, type Person } from "@/lib/people";
import { hint, primary, title } from "@/lib/ui";

function standing(person: Person) {
  if (person.stopped) return "Asked the app to stop calling";
  if (person.is_practice) return "You play this person yourself";
  return person.consent_at ? null : "Hasn’t said yes to calls yet";
}

export function PeopleScreen() {
  const { data, failed, reload } = useLoad<Person[]>("/api/people");
  if (!data) return failed ? <LoadFailed error={failed} onRetry={reload} /> : <p className={hint}>Loading…</p>;
  return (
    <>
      <h1 className={title}>People</h1>
      <ul className="flex flex-1 flex-col divide-y divide-foreground/10">
        {data.map((person) => (
          <li key={person.id}>
            <Link
              href={`/people/${person.id}`}
              className="flex flex-col gap-1 py-5 focus-visible:outline-4 focus-visible:outline-foreground"
            >
              <span className="text-2xl font-semibold">{person.name}</span>
              <span className={hint}>
                {person.is_practice ? "Practice" : capitalise(person.relation)}. {lastTalked(person.days_since)}.
              </span>
              {standing(person) && <span className="text-lg text-accent">{standing(person)}</span>}
            </Link>
          </li>
        ))}
      </ul>
      <Link href="/people/new" className={primary}>
        Add someone
      </Link>
    </>
  );
}
