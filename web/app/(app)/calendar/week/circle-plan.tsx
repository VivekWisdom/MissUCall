"use client";

import { useRouter } from "next/navigation";
import { useState } from "react";
import { useWords } from "@/components/screens";
import { api, limitReached, useLoad } from "@/lib/api";
import type { Person } from "@/lib/people";
import { dateIn, dateText, laterDate, ownZone } from "@/lib/times";
import { card, field, heading, hint, label, primary, quiet, secondary } from "@/lib/ui";
import {
  type Change,
  changeText,
  type Circle,
  keyOf,
  type Plan,
  planText,
  questions,
  type Used,
  whenOf,
  YOU,
} from "@/lib/week";
import { SayChange } from "./say-change";

type Plans = { in_use: Plan | null; draft: Plan | null; can_say: boolean };
type Props = { circle: Circle; people: Person[]; onEdit: () => void };

/** One circle and its week. A new plan changes nothing until the user chooses it. */
export function CirclePlan({ circle, people, onEdit }: Props) {
  const words = useWords();
  const t = words.family;
  const path = `/api/circles/${circle.id}/plan`;
  const { data, failed, reload } = useLoad<Plans>(path);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [changing, setChanging] = useState(false);
  const router = useRouter();

  if (!data) return failed ? <p className="text-xl text-danger">{words.loadFailed}</p> : null;
  const { in_use, draft, can_say } = data;
  const plan = draft ?? in_use;

  async function run(request: () => Promise<unknown>) {
    setBusy(true);
    setError(null);
    try {
      await request();
      reload();
    } catch (reason) {
      setError(limitReached(reason, words) ?? t.sayFailed);
    } finally {
      setBusy(false);
    }
  }

  function make(changes: Change[], fresh = false) {
    setChanging(false);
    void run(() => api(path, { method: "POST", json: { timezone: ownZone(), changes, fresh } }));
  }

  function choose({ id }: Plan) {
    void run(async () => {
      const json = { id, asks: questions(words) };
      const { day, yours, others } = await api<Used>(`${path}/use`, { method: "POST", json });
      if (day) router.push(`/calendar?day=${day}&yours=${yours}&others=${others}`);
    });
  }

  return (
    <section className={`${card} flex flex-col gap-4`}>
      <header className="flex items-baseline justify-between gap-4">
        <h2 className={`${heading} min-w-0 wrap-anywhere`}>{circle.name}</h2>
        <span className={hint}>{t[circle.kind]}</span>
      </header>
      {error && (
        <p role="alert" className="text-xl text-danger">
          {error}
        </p>
      )}
      {plan && (
        <>
          <div>
            <p className={label}>{draft ? t.newPlan : t.yourPlan}</p>
            <p className={hint}>
              {words.times.fromTo(dateText(plan.starts, words), dateText(plan.ends, words))}
            </p>
          </div>
          <Lines plan={plan} />
          <Changes
            circle={circle}
            people={people}
            plan={plan}
            path={can_say ? path : null}
            onPlan={reload}
            open={changing}
            busy={busy}
            onOpen={setChanging}
            onChange={make}
          />
        </>
      )}
      {draft ? (
        <>
          <button type="button" disabled={busy} className={primary} onClick={() => choose(draft)}>
            {t.usePlan}
          </button>
          {in_use && (
            <button
              type="button"
              disabled={busy}
              className={secondary}
              onClick={() => run(() => api(`${path}/draft`, { method: "DELETE" }))}
            >
              {t.keepOld}
            </button>
          )}
        </>
      ) : (
        <>
          {in_use && in_use.lines.length > 0 && <SharePlan text={planText(in_use, words)} />}
          <button
            type="button"
            disabled={busy}
            className={in_use ? secondary : primary}
            onClick={() => make([], true)}
          >
            {in_use ? t.newPlan : t.makePlan}
          </button>
        </>
      )}
      <button type="button" disabled={busy} className={quiet} onClick={onEdit}>
        {t.editCircle}
      </button>
    </section>
  );
}

function Lines({ plan }: { plan: Plan }) {
  const words = useWords();
  const t = words.family;
  const asks = questions(words);
  return (
    <>
      {!plan.lines.length && <p className="text-xl">{t.noCalls}</p>}
      <ol className="flex flex-col divide-y divide-foreground/10">
        {plan.lines.map((line) => (
          <li key={`${line.person_id} ${line.date}`} className="flex flex-col gap-1 py-3 text-xl">
            <p className={hint}>{whenOf(line, words)}</p>
            <p className="font-semibold">
              {line.caller === YOU ? t.youCall(line.name) : t.theyCall(line.caller_name, line.name)}
            </p>
            {!line.time && <p>{t.askTime}</p>}
            {asks[line.ask] && <p>{t.ask(asks[line.ask])}</p>}
          </li>
        ))}
      </ol>
      {plan.left_out.map((name) => (
        <p key={name} className={hint}>
          {t.leftOut(name)}
        </p>
      ))}
    </>
  );
}

type ChangesProps = {
  circle: Circle;
  people: Person[];
  plan: Plan;
  /** Where a change in the user's own words goes, or null while that is off. */
  path: string | null;
  onPlan: () => void;
  open: boolean;
  busy: boolean;
  onOpen: (open: boolean) => void;
  onChange: (changes: Change[]) => void;
};

/** What has been changed, each with a way back, and how to change more: in words or by buttons. */
function Changes(props: ChangesProps) {
  const { circle, people, plan, path, onPlan, open, busy, onOpen, onChange } = props;
  const words = useWords();
  const t = words.family;
  const [who, setWho] = useState("");
  const [until, setUntil] = useState(plan.starts);

  const called = circle.kind === "friends" ? people.filter((one) => circle.people.includes(one.id)) : people;
  const everyone = [
    { key: YOU, name: t.you },
    ...circle.callers.map((one) => ({ key: one.key ?? "", name: one.name })),
    ...called.map((one) => ({ key: `p${one.id}`, name: one.name })),
  ];
  const nameOf = (key: string) => everyone.find((one) => one.key === key)?.name ?? "";
  const today = dateIn(ownZone());

  return (
    <>
      {plan.changes.length > 0 && (
        <ul className="flex flex-col gap-1 text-xl">
          {plan.changes.map((change, at) => {
            const text = changeText(change, nameOf, plan, words);
            return (
              nameOf(keyOf(change)) && (
                <li key={text} className="flex flex-wrap items-center gap-x-4">
                  <span>
                    {text}
                    {plan.not_everywhere.includes(at) && (
                      <span className={`block ${hint}`}>{t.notEverywhere}</span>
                    )}
                  </span>
                  <button
                    type="button"
                    disabled={busy}
                    aria-label={`${words.timesEditor.removeDates}: ${text}`}
                    className={quiet}
                    onClick={() => onChange(plan.changes.filter((one) => one !== change))}
                  >
                    {words.timesEditor.removeDates}
                  </button>
                </li>
              )
            );
          })}
        </ul>
      )}
      {!open ? (
        <button type="button" disabled={busy} className={quiet} onClick={() => onOpen(true)}>
          {t.change}
        </button>
      ) : (
        <div className="flex flex-col gap-6 rounded-2xl border-2 border-foreground/20 p-4">
          {path && <SayChange path={path} plan={plan} everyone={everyone} onPlan={onPlan} />}
          <form
            className="flex flex-col gap-4"
            onSubmit={(event) => {
              event.preventDefault();
              const change: Change = who.startsWith("p")
                ? { until, person_id: Number(who.slice(1)) }
                : { until, caller: who };
              // A wish or a handover of theirs stays.
              const others = plan.changes.filter((one) => keyOf(one) !== who || one.part || one.to);
              onChange([...others, change]);
            }}
          >
            <label className="flex flex-col gap-2">
              <span className={label}>{t.whoIsAway}</span>
              <select
                required
                value={who}
                onChange={(event) => setWho(event.target.value)}
                className={field}
              >
                <option value="" disabled>
                  {words.personForm.choose}
                </option>
                {everyone.map(({ key, name }) => (
                  <option key={key} value={key}>
                    {name}
                  </option>
                ))}
              </select>
            </label>
            <label className="flex min-w-0 flex-col gap-2">
              <span className={label}>{t.untilWhen}</span>
              <input
                type="date"
                required
                value={until}
                min={today}
                max={laterDate(today, 60)}
                onChange={(event) => setUntil(event.target.value)}
                className={`${field} min-w-0`}
              />
            </label>
            <button type="submit" disabled={busy} className={secondary}>
              {t.newPlan}
            </button>
          </form>
          <button type="button" className={quiet} onClick={() => onOpen(false)}>
            {words.cancel}
          </button>
        </div>
      )}
    </>
  );
}

/** The user sends it from their own phone. */
function SharePlan({ text }: { text: string }) {
  const words = useWords();
  const t = words.family;
  const [copied, setCopied] = useState(false);
  const [menuFailed, setMenuFailed] = useState(false);
  const hasMenu = typeof navigator.share === "function" && !menuFailed;

  async function share() {
    try {
      await navigator.share({ text });
    } catch (reason) {
      // Closing the menu without sending is a choice, not an error.
      if (!(reason instanceof DOMException && reason.name === "AbortError")) setMenuFailed(true);
    }
  }

  return (
    <>
      {hasMenu ? (
        <button type="button" className={primary} onClick={share}>
          {t.sharePlan}
        </button>
      ) : (
        <button
          type="button"
          className={primary}
          onClick={() => navigator.clipboard.writeText(text).then(() => setCopied(true))}
        >
          {copied ? words.copied : words.askFirst.copyMessage}
        </button>
      )}
      <p className={hint}>{t.shareHint}</p>
    </>
  );
}
