import type { Person } from "./people.ts";

/**
 * Anyone who needs the user first (they may have asked us to stop, or haven't agreed yet), then
 * those not talked to for longest. No talk noted counts as longest. Then those who said stop, and
 * the practice person last.
 */
export function inOrder(people: Person[]) {
  const group = (one: Person) =>
    one.is_practice ? 3 : one.stopped ? 2 : one.may_have_stopped || !one.consent_at ? 0 : 1;
  const days = (one: Person) => one.days_since ?? Number.MAX_SAFE_INTEGER;
  return [...people].sort((a, b) => group(a) - group(b) || days(b) - days(a));
}
