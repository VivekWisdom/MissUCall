"use client";

import Link from "next/link";
import { useState } from "react";
import { LoadFailed } from "@/components/load-failed";
import { Loading } from "@/components/loading";
import { useWords } from "@/components/screens";
import { useLoad } from "@/lib/api";
import type { Person } from "@/lib/people";
import { hint, quiet, secondary, title } from "@/lib/ui";
import type { Circle } from "@/lib/week";
import { CircleForm } from "./circle-form";
import { CirclePlan } from "./circle-plan";

/** Who shares the calls out, and their week. The app contacts nobody in it. */
export function WeekScreen() {
  const words = useWords();
  const t = words.family;
  const { data: circles, failed, reload } = useLoad<Circle[]>("/api/circles");
  const { data: people, failed: noPeople, reload: again } = useLoad<Person[]>("/api/people");
  const [editing, setEditing] = useState<number | "new" | null>(null);

  if (!circles || !people) {
    const error = failed ?? noPeople;
    if (!error) return <Loading />;
    return (
      <LoadFailed
        error={error}
        onRetry={() => {
          reload();
          again();
        }}
      />
    );
  }

  const adults = people.filter(
    (one) => one.is_adult && !one.is_practice && !one.stopped && !one.may_have_stopped && one.consent_at,
  );
  const edited = circles.find((one) => one.id === editing);

  function done() {
    setEditing(null);
    reload();
  }

  return (
    <>
      <header className="flex flex-col gap-2">
        <Link href="/calendar" className={`${quiet} flex items-center self-start`}>
          {words.nav.calendar}
        </Link>
        <h1 className={title}>{t.weekTitle}</h1>
        <p className="text-xl text-muted">{t.weekAbout}</p>
        <p className={hint}>{t.whoCounts}</p>
      </header>
      {edited || editing === "new" || !circles.length ? (
        <CircleForm
          key={editing}
          circle={edited}
          people={adults}
          onDone={done}
          onCancel={circles.length ? () => setEditing(null) : undefined}
        />
      ) : (
        <>
          {circles.map((circle) => (
            <CirclePlan
              key={circle.id}
              circle={circle}
              people={adults}
              onEdit={() => setEditing(circle.id)}
            />
          ))}
          <button type="button" className={secondary} onClick={() => setEditing("new")}>
            {t.newCircle}
          </button>
        </>
      )}
    </>
  );
}
