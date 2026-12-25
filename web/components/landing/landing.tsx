import Link from "next/link";
import { OpeningWordmark } from "@/components/logo/opening-wordmark";
import { TryIt } from "@/components/try-it";
import { callLanguages } from "@/lib/call-languages";
import { hint, primary, quiet } from "@/lib/ui";
import { Listen } from "./listen";
import { Cup, LongThread, Phone, Thread } from "./string-phone";
import { MESSAGE, NOT_YET, OPENING, PROMISES, RECAP, SARVAM, STEPS } from "./words";

const wide = "mx-auto w-full max-w-6xl px-6 md:px-12";
const big = "font-display text-5xl leading-[1.02] font-semibold tracking-tight text-balance md:text-7xl";
const bead =
  "flex items-center justify-center rounded-full border-4 border-foreground bg-background font-semibold";
const you = "text-accent";
const them = "text-[#8a5a34]";

function Way({ inside }: { inside?: boolean }) {
  return inside ? (
    <Link href="/" className={`${primary} tug`}>
      Back to Today
    </Link>
  ) : (
    <TryIt to="/" />
  );
}

/** A heading on the left and what it is about on the right, one above the other on a phone. */
function Part({ title, note, children }: { title: string; note?: string; children: React.ReactNode }) {
  return (
    <section className={`${wide} grid gap-10 py-20 md:grid-cols-[2fr_3fr] md:gap-16 md:py-32`}>
      <header className="flex flex-col gap-4 md:sticky md:top-12 md:self-start">
        <h2 className="text-4xl leading-tight font-semibold tracking-tight text-balance md:text-5xl">
          {title}
        </h2>
        {note && <p className="max-w-sm text-xl text-muted">{note}</p>}
      </header>
      {children}
    </section>
  );
}

function Lines({ items }: { items: [string, string][] }) {
  return (
    <ul className="flex flex-col divide-y divide-foreground/15 border-y border-foreground/15">
      {items.map(([strong, rest]) => (
        <li key={strong} className="py-5 text-xl md:text-2xl">
          <b className="font-semibold">{strong}</b> <span className="text-muted">{rest}</span>
        </li>
      ))}
    </ul>
  );
}

/** The whole story, for someone with no space yet. `inside` is for someone who has one. */
export function Landing({ inside }: { inside?: boolean }) {
  return (
    <main className="overflow-x-clip">
      <div className="pull">
        <div className="flex justify-center pt-8">
          <OpeningWordmark className="h-10 md:h-14" />
        </div>
        <section className="relative mx-auto flex max-w-7xl flex-col items-center px-6 pt-8 pb-20 text-center md:pt-10 md:pb-28">
          <div className="absolute inset-x-3 top-8 flex items-center md:inset-x-10 md:top-10">
            <Cup className={`w-14 md:w-28 ${you}`} />
            <Thread slack="h-64 md:h-96" />
            <Cup flip className={`w-14 md:w-28 ${them}`} />
          </div>
          <h1 className="relative max-w-[5.5ch] pt-10 pb-28 text-[3.5rem] leading-none font-semibold tracking-tight md:max-w-[8ch] md:pt-14 md:pb-36 md:text-9xl">
            You meant to call.
          </h1>
          <p className="relative max-w-2xl text-xl text-balance md:text-2xl">
            Send someone you love a call link. When they open it, an AI says hello for you. If you’re
            both free, it connects you and leaves. If you’re busy, an AI called Meera keeps them
            company and tells you how they are.
          </p>
          <div className="relative mt-8 flex w-full max-w-md flex-col gap-4">
            <Way inside={inside} />
            <p className={hint}>
              {!inside && "No login. You get a private space for three days, kept with a cookie. "}
              In a practice call you play both sides, so nobody is really called. Calls are in{" "}
              {callLanguages}. Bengali is new.
            </p>
          </div>
        </section>
      </div>

      <section className={`${wide} pt-10 pb-4 md:pt-20 md:pb-10`}>
        <p className={`${big} max-w-5xl`}>
          Two cups and a string only work when someone pulls it tight.
        </p>
      </section>

      <Part title="How a call goes">
        <ol className="relative flex flex-col gap-12">
          <LongThread className="top-4 left-6 h-[calc(100%-5rem)] -translate-x-1/2 md:left-8" />
          {STEPS.map(([name, text], at) => (
            <li key={name} className="relative grid grid-cols-[4.5rem_1fr] md:grid-cols-[6.5rem_1fr]">
              <span aria-hidden className={`${bead} size-12 text-2xl md:size-16 md:text-3xl`}>
                {at + 1}
              </span>
              <div>
                <h3 className="text-3xl font-semibold md:text-4xl">{name}</h3>
                <p className="mt-2 text-xl text-muted md:text-2xl">{text}</p>
              </div>
            </li>
          ))}
        </ol>
      </Part>

      <section className={`${wide} grid gap-16 pb-20 md:grid-cols-2 md:gap-20 md:pb-32`}>
        <div className="flex flex-col gap-5">
          <div aria-hidden className="relative flex h-44 items-center">
            <Phone name="You" className={you} />
            <Thread />
            <Phone name="Them" flip className={them} />
            <span className={`${bead} absolute bottom-0 left-1/2 size-14 -translate-x-1/2 border-dashed text-xl text-muted`}>
              AI
            </span>
          </div>
          <h3 className="text-4xl font-semibold tracking-tight md:text-5xl">You join</h3>
          <p className="text-xl md:text-2xl">
            The AI says one line and leaves. It hears nothing after that. It’s just the two of you.
          </p>
        </div>
        <div className="flex flex-col gap-5">
          <div aria-hidden className="flex h-44 items-center">
            <Phone name="You" className={you} />
            <Thread slack="h-12">
              <span className="absolute top-8 left-1/2 -translate-x-1/2 -rotate-6 border-2 border-foreground bg-white px-2 text-lg font-semibold">
                recap
              </span>
            </Thread>
            <span className={`${bead} size-20 text-xl md:size-24`}>Meera</span>
            <Thread />
            <Phone name="Them" flip className={them} />
          </div>
          <h3 className="text-4xl font-semibold tracking-tight md:text-5xl">You can’t</h3>
          <p className="text-xl md:text-2xl">
            Meera takes over. She’s an AI with her own voice, and says so. She chats, takes a
            message and asks what she may pass on. Then you get a recap, so your next call is easy.
          </p>
        </div>
      </section>

      <Part title="What do they need?">
        <div className="flex flex-col gap-6">
          <p className={big}>Just a browser.</p>
          <p className="text-xl md:text-2xl">
            No app and no account. You send them a link, they open it, allow the microphone and talk.
          </p>
          <p className="border-l-4 border-accent pl-5 text-xl md:text-2xl">
            Their phone doesn’t ring by itself yet. You send the link the way you normally message
            them, and it works for an hour.
          </p>
        </div>
      </Part>

      <section className="bg-foreground py-20 text-background md:py-32">
        <div className={`${wide} flex flex-col gap-12`}>
          <header className="flex flex-col gap-3">
            <h2 className="text-4xl font-semibold tracking-tight md:text-5xl">
              What they hear first
            </h2>
            <p className="text-xl opacity-75">
              An example, in Hindi. The names are made up and it’s a stock AI voice, not a copy of
              anyone’s.
            </p>
          </header>
          <blockquote className="flex flex-col gap-7">
            {OPENING.map(([hindi, english]) => (
              <p key={hindi} className="flex flex-col gap-1">
                <span lang="hi" className="text-3xl leading-tight font-semibold md:text-6xl">
                  {hindi}
                </span>
                <span className="text-xl opacity-75 md:text-2xl">{english}</span>
              </p>
            ))}
          </blockquote>
          <Listen />
        </div>
      </section>

      <Part
        title="The recap you get"
        note="An example recap, made up. Yours comes after Meera has chatted with someone."
      >
        <dl className="flex flex-col gap-8">
          <div>
            <dt className="text-lg font-semibold text-muted">A message for you</dt>
            <dd className={big}>{MESSAGE}</dd>
          </div>
          {RECAP.map(([name, text]) => (
            <div key={name}>
              <dt className="text-lg font-semibold text-muted">{name}</dt>
              <dd className="text-2xl md:text-3xl">{text}</dd>
            </div>
          ))}
        </dl>
      </Part>

      <Part
        title="What it promises"
        note="These are rules in the code, with tests. They aren’t just instructions to an AI."
      >
        <Lines items={PROMISES} />
      </Part>

      <Part title="What doesn’t work yet">
        <Lines items={NOT_YET} />
      </Part>

      <Part
        title="What each Sarvam model does"
        note="Every AI model in the app is Sarvam’s. They supply the answers, and plain code decides each move in the call."
      >
        <dl className="flex flex-col divide-y divide-foreground/15 border-y border-foreground/15">
          {SARVAM.map(([name, text]) => (
            <div key={name} className="grid gap-1 py-5 text-xl md:grid-cols-[2fr_3fr] md:gap-6 md:text-2xl">
              <dt className="font-semibold">{name}</dt>
              <dd className="text-muted">{text}</dd>
            </div>
          ))}
        </dl>
      </Part>

      <section className="tighten flex flex-col items-center gap-10 px-6 pt-10 pb-20 text-center md:pb-28">
        <div aria-hidden className="flex w-full max-w-7xl items-center">
          <Cup className={`w-14 md:w-28 ${you}`} />
          <Thread slack="h-40 md:h-64" />
          <Cup flip className={`w-14 md:w-28 ${them}`} />
        </div>
        <h2 className={`${big} pt-10`}>Pull it tight.</h2>
        <div className="flex w-full max-w-md flex-col gap-4">
          <Way inside={inside} />
          {!inside && (
            <p className={hint}>
              You get a private space with sample chats, kept in this browser with a cookie. It’s
              deleted after three days. Please don’t use real names or private matters.
            </p>
          )}
        </div>
      </section>

      <footer className={`${wide} flex flex-wrap items-center justify-between gap-x-8 border-t border-foreground/15 py-6`}>
        <p className={hint}>Built for the Sarvam Year-End Hackathon.</p>
        <Link href="/privacy" className={`${quiet} flex items-center`}>
          Privacy
        </Link>
      </footer>
    </main>
  );
}
