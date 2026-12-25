import Link from "next/link";
import type { Person } from "@/lib/people";
import { dayIn, ownZone, sameClock, slotIn } from "@/lib/times";
import { hint } from "@/lib/ui";

/** When to call them today, on their clock and on the user's. */
export function GoodToday({ person }: { person: Person }) {
  const { timezone: zone, good_today: slots } = person;
  if (!slots) {
    return (
      <p className={hint}>
        The app doesn’t know what times suit them.{" "}
        <Link href={`/people/${person.id}`} className="underline underline-offset-4">
          Add their times
        </Link>
      </p>
    );
  }
  if (!slots.length) return <p className={hint}>None of the times that suit them are left today.</p>;
  const first = new Date(slots[0].start);
  const mine = ownZone();
  return (
    <div className="text-xl">
      <p>
        {person.suits_now && "Now suits them. "}Good today:{" "}
        {slots.map((slot) => slotIn(zone, slot)).join(", or ")}
        {!sameClock(zone, first) && " where they live"}.
      </p>
      {!sameClock(zone, first) && (
        <p className={hint}>
          For you: {dayIn(mine, first)}, {slots.map((slot) => slotIn(mine, slot)).join(", or ")}.
        </p>
      )}
    </div>
  );
}
