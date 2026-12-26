"use client";

import { LoadFailed } from "@/components/load-failed";
import { Loading } from "@/components/loading";
import { useWords } from "@/components/screens";
import { useLoad } from "@/lib/api";
import { card, heading, hint, label, title } from "@/lib/ui";

type Counts = { talked: number; answered: number; ended: { outcome: string; calls: number }[] };
type Period = {
  days: number;
  real: Counts;
  practice: Counts;
  /** Calls that the AI answered on a phone number. */
  rang: number;
  faults: Record<string, number>;
};

/** Whether the app gets people talking, and what broke. Only the owner's API answers. */
export function NumbersScreen() {
  const t = useWords().numbers;
  const { data, failed, reload } = useLoad<Period[]>("/api/numbers");
  if (!data) return failed ? <LoadFailed error={failed} onRetry={reload} /> : <Loading />;
  return (
    <>
      <header className="flex flex-col gap-3">
        <h1 className={title}>{t.title}</h1>
        <p className={hint}>{t.about}</p>
      </header>
      {data.map((period) => (
        <section key={period.days} className={`${card} flex flex-col gap-5`}>
          <h2 className={heading}>{t.days(period.days)}</h2>
          <HowTheyEnded counts={period.real} />
          {period.rang > 0 && <p className="text-lg">{t.rang(period.rang)}</p>}
          <WhatBroke faults={period.faults} />
          {period.practice.ended.length > 0 && (
            <details className="flex flex-col gap-3">
              <summary className="flex min-h-12 cursor-pointer items-center text-lg font-semibold underline underline-offset-4">
                {t.practice}
              </summary>
              <Rows
                rows={period.practice.ended.map(({ outcome, calls }) => [
                  (t.outcomes as Record<string, string>)[outcome] ?? t.outcomes.other,
                  calls,
                ])}
              />
            </details>
          )}
        </section>
      ))}
    </>
  );
}

function HowTheyEnded({ counts }: { counts: Counts }) {
  const t = useWords().numbers;
  const names: Record<string, string> = t.outcomes;
  return (
    <>
      <div className="flex flex-col gap-1">
        <p className="text-2xl font-semibold text-balance">
          {counts.answered ? t.talked(counts.talked, counts.answered) : t.none}
        </p>
        {counts.answered > 0 && <p className={hint}>{t.answered}</p>}
      </div>
      {counts.ended.length > 0 && (
        <div className="flex flex-col gap-2">
          <h3 className={label}>{t.ended}</h3>
          <Rows
            rows={counts.ended.map(({ outcome, calls }) => [names[outcome] ?? names.other, calls])}
          />
        </div>
      )}
    </>
  );
}

function WhatBroke({ faults }: { faults: Record<string, number> }) {
  const t = useWords().numbers;
  const names: Record<string, string> = t.faults;
  const found = Object.entries(faults);
  return (
    <div className="flex flex-col gap-2">
      <h3 className={label}>{t.broke}</h3>
      {found.length ? (
        <Rows rows={found.map(([kind, times]) => [names[kind] ?? t.outcomes.other, times])} />
      ) : (
        <p className="text-lg">{t.nothingBroke}</p>
      )}
    </div>
  );
}

function Rows({ rows }: { rows: [string, number][] }) {
  return (
    <dl className="flex flex-col">
      {rows.map(([name, count], at) => (
        <div
          key={at}
          className="flex items-baseline justify-between gap-4 border-t border-foreground/10 py-2 text-lg"
        >
          <dt>{name}</dt>
          <dd className="font-semibold tabular-nums">{count}</dd>
        </div>
      ))}
    </dl>
  );
}
