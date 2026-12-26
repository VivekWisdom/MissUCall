import app from "../../../app.config.json";
import { WEEK } from "./words";

const SAG = 72; // how far the string hangs in the middle of the week, in pixels

/** A week in which the call never happens, until it does: seven beads on a string that hangs. */
export function Story() {
  const last = WEEK.length - 1;
  return (
    <section className="mx-auto w-full max-w-6xl px-6 py-16 md:px-12 md:py-24">
      <h2 className="text-center text-4xl leading-tight font-semibold tracking-tight text-balance md:text-5xl">
        A week you may know
      </h2>
      <div className="relative mx-auto mt-10 max-w-sm lg:mt-14 lg:max-w-none">
        <svg
          viewBox="0 0 100 100"
          preserveAspectRatio="none"
          aria-hidden
          className="absolute top-5 bottom-5 left-5 h-[calc(100%-2.5rem)] w-px overflow-visible lg:hidden"
        >
          <path d="M0 0V100" className="thread-core" />
          <path d="M0 0V100" className="thread-twist" />
        </svg>
        <svg
          viewBox={`0 0 100 ${SAG}`}
          preserveAspectRatio="none"
          aria-hidden
          style={{ height: SAG }}
          className="absolute top-5 left-[7.143%] hidden w-[85.714%] overflow-visible lg:block"
        >
          <path d={`M0 0Q50 ${2 * SAG} 100 0`} className="thread-core" />
          <path d={`M0 0Q50 ${2 * SAG} 100 0`} className="thread-twist" />
        </svg>
        <ol className="relative flex flex-col gap-5 lg:grid lg:grid-cols-7 lg:gap-0">
          {WEEK.map(([day, thought], at) => {
            const along = at / last;
            const called = at === last;
            return (
              <li
                key={day}
                style={{ "--sag": `${4 * SAG * along * (1 - along)}px` } as React.CSSProperties}
                className="flex items-center gap-5 lg:translate-y-(--sag) lg:flex-col lg:gap-3 lg:px-2 lg:text-center"
              >
                <span
                  aria-hidden
                  className={`size-10 shrink-0 rounded-full border-4 border-foreground ${called ? "bg-[#f2b134]" : "bg-background"}`}
                />
                <span className="flex flex-col">
                  <b className="font-semibold text-muted">{day}</b>
                  <span className={`text-xl leading-snug ${called ? "font-semibold" : ""}`}>{thought}</span>
                </span>
              </li>
            );
          })}
        </ol>
      </div>
      <div className="mx-auto mt-12 flex max-w-3xl flex-col gap-5 text-center text-xl text-balance md:text-2xl lg:mt-28">
        <p>
          You always want to talk to the people closest to you. Then work, traffic and a hundred
          small things get there first.
        </p>
        <p>
          <b className="font-semibold">{app.name} is your companion in staying close.</b> You send
          one link. It says hello for you, finds out if now is a good time, and brings the two of
          you together. Then it steps out of the way.
        </p>
      </div>
    </section>
  );
}
