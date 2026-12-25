"use client";

import { useRouter } from "next/navigation";
import { useEffect, useRef, useState } from "react";
import { LoadFailed } from "@/components/load-failed";
import { api, useLoad } from "@/lib/api";
import { type Me, STEPS, type Step } from "@/lib/people";
import { hint, quiet } from "@/lib/ui";
import { How } from "./how";
import { Kept, Practice, Ready, Sound } from "./short-steps";
import { Name } from "./name";
import { People } from "./people";
import { Voice } from "./voice";

/** What every step gets. `next` also saves how far they are, so they can come back later. */
export type StepProps = { me: Me; reload: () => void; next: () => void };

const SCREENS: { [step in Step]: (props: StepProps) => React.ReactNode } = {
  how: How,
  kept: Kept,
  name: Name,
  sound: Sound,
  voice: Voice,
  people: People,
  practice: Practice,
  ready: Ready,
};

export function SetupScreen() {
  const router = useRouter();
  const { data: me, failed, reload } = useLoad<Me>("/api/me");
  const [moved, setMoved] = useState<Step | null>(null);
  const [error, setError] = useState(false);
  const top = useRef<HTMLDivElement>(null);

  // Start each step at the top, for people who scroll and for screen readers.
  useEffect(() => {
    if (!moved) return;
    window.scrollTo(0, 0);
    top.current?.focus();
  }, [moved]);

  if (!me) return failed ? <LoadFailed error={failed} onRetry={reload} /> : <p className={hint}>Loading…</p>;

  // Once finished, opening it again starts from the beginning.
  const step = moved ?? (me.setup_step === "done" ? STEPS[0] : me.setup_step);
  const at = STEPS.indexOf(step);
  const last = at === STEPS.length - 1;
  const Screen = SCREENS[step];

  async function save(to: Step | "done", paused = false) {
    setError(false);
    try {
      await api("/api/me/setup", { method: "PUT", json: { step: to, paused } });
      if (to === "done" || paused) router.push("/");
      else setMoved(to);
    } catch {
      setError(true);
    }
  }

  const next = () => void save(last ? "done" : STEPS[at + 1]);

  return (
    <>
      <div ref={top} tabIndex={-1} className="flex flex-col gap-3 outline-none">
        <div className="flex items-center justify-between">
          <p className={hint}>
            Step {at + 1} of {STEPS.length}
          </p>
          {!last && (
            <button type="button" onClick={() => void save(step, true)} className={quiet}>
              Finish later
            </button>
          )}
        </div>
        <div className="h-2 rounded-full bg-foreground/10" aria-hidden>
          <div
            className="h-2 rounded-full bg-accent"
            style={{ width: `${((at + 1) / STEPS.length) * 100}%` }}
          />
        </div>
      </div>

      <Screen key={step} me={me} reload={reload} next={next} />

      {error && (
        <p role="alert" className="text-xl text-danger">
          That didn’t save. Try again.
        </p>
      )}
      <div className="flex justify-between">
        {at > 0 ? (
          <button type="button" onClick={() => void save(STEPS[at - 1])} className={quiet}>
            Back
          </button>
        ) : (
          <span />
        )}
        {!last && (
          <button type="button" onClick={next} className={quiet}>
            Skip this step
          </button>
        )}
      </div>
    </>
  );
}
