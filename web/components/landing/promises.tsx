import app from "../../../app.config.json";
import { LogoMark } from "@/components/logo/logo-mark";
import { LIMITS, type Moment, PROMISES } from "./words";

const README = `https://github.com/VivekWisdom/${app.name}#`;
const title = "text-4xl leading-tight font-semibold tracking-tight text-balance md:text-5xl";

function Moments({ moments, answer }: { moments: Moment[]; answer: string }) {
  return (
    <ul className="mt-8 grid gap-10 md:grid-cols-3 md:gap-6">
      {moments.map(({ when, said, answer: words, rest }) => (
        <li key={said} className="flex flex-col gap-3">
          <p className="text-lg text-muted">{when}</p>
          <p className="mr-6 self-start rounded-3xl rounded-bl-none bg-white px-5 py-3 text-xl font-semibold text-[#2b211b]">
            “{said}”
          </p>
          <p className={`ml-6 self-end rounded-3xl rounded-br-none px-5 py-3 text-2xl font-semibold ${answer}`}>
            {words}
          </p>
          <p className="text-lg">{rest}</p>
        </li>
      ))}
    </ul>
  );
}

function All({ to, children }: { to: string; children: React.ReactNode }) {
  return (
    <a
      href={`${README}${to}`}
      className="mt-8 inline-flex min-h-12 items-center text-lg underline underline-offset-4 focus-visible:outline-4 focus-visible:outline-foreground"
    >
      {children}
    </a>
  );
}

/** What it promises and what it can't do, as things that people really say on a call. */
export function Promises() {
  return (
    <>
      <section className="on-green">
        <div className="mx-auto max-w-6xl px-6 py-16 md:px-12 md:py-24">
          <LogoMark className="mb-6 size-20 md:size-24" />
          <h2 className={title}>An elephant never forgets a promise</h2>
          <p className="mt-3 max-w-2xl text-xl opacity-80">
            So ask it anything. These answers are rules in our code, with tests. They aren’t just
            instructions to an AI.
          </p>
          <Moments moments={PROMISES} answer="bg-[#f2b134] text-[#2b211b]" />
          <All to="rules-held-in-code">Read every promise</All>
        </div>
      </section>
      <section className="bg-[#f3e3c8]">
        <div className="mx-auto max-w-6xl px-6 py-16 md:px-12 md:py-20">
          <h2 className={title}>And it’s honest about what it can’t do</h2>
          <Moments moments={LIMITS} answer="bg-foreground text-background" />
          <All to="what-doesnt-work-yet">See what else doesn’t work yet</All>
        </div>
      </section>
    </>
  );
}
