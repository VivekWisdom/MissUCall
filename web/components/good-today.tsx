import Link from "next/link";
import type { Person } from "@/lib/people";
import { dayIn, ownZone, sameClock, slotIn } from "@/lib/times";
import { hint } from "@/lib/ui";
import { useWords } from "./screens";

/** When to call them today, on their clock and on the user's. */
export function GoodToday({ person }: { person: Person }) {
  const t = useWords();
  const { timezone: zone, good_today: slots } = person;
  if (!slots) {
    return (
      <p className={hint}>
        {t.goodToday.unknown}{" "}
        <Link href={`/people/${person.id}`} className="underline underline-offset-4">
          {t.goodToday.add}
        </Link>
      </p>
    );
  }
  if (!slots.length) return <p className={hint}>{t.goodToday.noneLeft}</p>;
  const first = new Date(slots[0].start);
  const mine = ownZone();
  const there = !sameClock(zone, first);
  const times = (clock: string) => slots.map((slot) => slotIn(clock, slot, t)).join(t.or);
  return (
    <div className="text-xl">
      <p>
        {person.suits_now && `${t.goodToday.now} `}
        {there ? t.goodToday.timesThere(times(zone)) : t.goodToday.times(times(zone))}
      </p>
      {there && (
        <p className={hint}>{t.goodToday.forYou(dayIn(mine, first, t), times(mine))}</p>
      )}
    </div>
  );
}
