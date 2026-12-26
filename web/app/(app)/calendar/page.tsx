import { Suspense } from "react";
import { Fresh } from "@/components/fresh";
import { CalendarScreen } from "./calendar-screen";

const count = (value: unknown) => (typeof value === "string" && /^\d{1,2}$/.test(value) ? +value : 0);

/** A plan that was just used opens its first day here, and says what was added. */
export default function CalendarPage({ searchParams }: PageProps<"/calendar">) {
  return (
    <Suspense>
      {searchParams.then(({ day, yours, others }) => (
        <Fresh>
          <CalendarScreen
            openOn={typeof day === "string" && /^\d{4}-\d\d-\d\d$/.test(day) ? day : null}
            added={{ yours: count(yours), others: count(others) }}
          />
        </Fresh>
      ))}
    </Suspense>
  );
}
