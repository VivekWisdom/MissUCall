import Image from "next/image";
import Link from "next/link";
import { OpeningWordmark } from "@/components/logo/opening-wordmark";
import { LanguageChoice } from "@/components/screens";
import { GoogleSignIn } from "@/components/keep-space";
import { TryIt } from "@/components/try-it";
import { hint, primary, quiet } from "@/lib/ui";
import app from "../../../app.config.json";
import { Listen } from "./listen";
import { Held, LongThread, Phone, Thread } from "./string-phone";
import { Watch } from "./watch";
import {
  callLanguages,
  MESSAGE,
  NOT_YET,
  OPENING,
  PROMISES,
  RECAP,
  SARVAM,
  STEPS,
} from "./words";

const wide = "mx-auto w-full max-w-6xl px-6 md:px-12";
const big = "font-display text-5xl leading-[1.02] font-semibold tracking-tight text-balance md:text-7xl";
const bead =
  "flex items-center justify-center rounded-full border-4 border-foreground bg-background font-semibold";
const you = "text-accent";
const them = "text-[#8a5a34]";
const tan = "text-[#e0ab74]"; // the same cup on green, where the brown would sink in

/** Sarvam's own file, unchanged, as sarvam.ai/brand-guidelines asks: black on light, linked. */
function PoweredBy() {
  return (
    <a
      href="https://www.sarvam.ai"
      className="mt-10 flex min-h-12 flex-wrap items-center justify-center gap-x-3 gap-y-1 text-lg text-muted"
    >
      Powered by
      <Image src="/sarvam-wordmark.svg" alt="Sarvam AI" width={202} height={32} unoptimized className="h-4 w-auto" />
    </a>
  );
}

function Way({ inside }: { inside?: boolean }) {
  return inside ? (
    <Link href="/" className={`${primary} tug`}>
      Back to Today
    </Link>
  ) : (
    <div className="flex flex-col gap-4">
      <TryIt to="/" />
      <GoogleSignIn />
    </div>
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
        <div className="on-green">
          <div className="flex justify-center pt-7 pb-6 md:pt-8 md:pb-4">
            <OpeningWordmark className="h-9 md:h-12" />
          </div>
          <div className="mx-auto max-w-7xl px-3 md:px-10">
            <Held
              size="[--cup:3.25rem] [--hang:17rem] [--jumbo:8.5rem] md:[--cup:7rem] md:[--hang:22.5rem] md:[--jumbo:12rem]"
              you="text-foreground"
              them={tan}
            >
              <h1 className="absolute inset-x-0 top-12 mx-auto max-w-[8ch] text-center text-[min(3.4rem,13vw)] leading-[0.98] font-semibold tracking-tight md:top-20 md:max-w-[10ch] md:text-[4.25rem] lg:text-[7.25rem]">
                {app.tagline}
              </h1>
            </Held>
          </div>
        </div>
        <section className="mx-auto flex max-w-3xl flex-col items-center px-6 pt-8 pb-16 text-center md:pt-10 md:pb-24">
          <p className="text-xl text-balance md:text-2xl">
            Send someone you love a call link. When they open it, an AI says hello for you. If you’re
            both free, it connects you and leaves. If you’re busy, an AI called Jumbo keeps them
            company and tells you how they are.
          </p>
          <div className="mt-7 flex w-full max-w-md flex-col gap-4">
            <Way inside={inside} />
            {!inside && (
              <div className="text-left">
                <LanguageChoice withoutSpace />
              </div>
            )}
            <p className={hint}>
              {!inside && "You don’t need to sign in. You get a private space for three days, kept with a cookie. "}
              In a practice call you play both sides, so nobody is really called. Calls are in{" "}
              {callLanguages}. Most of them are new.
            </p>
          </div>
          <PoweredBy />
        </section>
      </div>

      <section className={`${wide} flex flex-col gap-6 pt-4 pb-10 md:gap-8 md:pb-16`}>
        <h2 className="text-4xl leading-tight font-semibold tracking-tight md:text-5xl">
          How it works
        </h2>
        <Watch />
        <p className="text-xl text-muted">
          Setup, then two practice calls in Hindi, filmed in the app and cut short. The names are
          made up, and every voice is a stock AI voice.
        </p>
      </section>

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
          <div className="flex h-56 items-center">
            <Phone name="You" className={you} />
            <Thread />
            <Phone name="Them" flip className={them} />
          </div>
          <h3 className="text-4xl font-semibold tracking-tight md:text-5xl">You join</h3>
          <p className="text-xl md:text-2xl">
            Jumbo says one line and leaves. It hears nothing after that. It’s just the two of you.
          </p>
          <p className="text-lg text-muted">
            If you speak different languages, you can ask it to stay and translate. It’s off until
            you switch it on for someone.
          </p>
        </div>
        <div className="flex flex-col gap-5">
          <div className="flex h-56 items-end border-b-4 border-foreground">
            <Held
              size="[--cup:4rem] [--hang:6.5rem] [--jumbo:8.5rem] md:[--cup:5rem]"
              you={you}
              them={them}
            >
              <span
                aria-hidden
                className="absolute bottom-7 left-[17%] -rotate-6 border-2 border-foreground bg-white px-2 text-lg font-semibold"
              >
                recap
              </span>
            </Held>
          </div>
          <h3 className="text-4xl font-semibold tracking-tight md:text-5xl">You can’t</h3>
          <p className="text-xl md:text-2xl">
            Jumbo holds the line. It’s an AI with its own voice, and says so. It chats, takes a
            message and asks what it may pass on. Then you get a recap, so your next call is easy.
          </p>
          <p className="text-lg text-muted">
            With someone under 18, it says you’ll talk another time instead.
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

      <section className="on-green py-20 md:py-32">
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
        note="An example recap, made up. Yours comes after Jumbo has chatted with someone."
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
        note="Every AI model in the app runs at Sarvam, and all but one are its own. They supply the answers, and plain code decides each move in the call."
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

      <section className="on-green pt-14 md:pt-20">
        <div className="tighten mx-auto max-w-7xl px-3 md:px-10">
          <Held
            size="[--cup:3.25rem] [--hang:11rem] [--jumbo:7rem] md:[--cup:7rem] md:[--hang:13rem] md:[--jumbo:8.5rem]"
            you="text-foreground"
            them={tan}
          >
            <h2 className="absolute inset-x-0 top-14 text-center text-[3.4rem] leading-none font-semibold tracking-tight md:top-22 md:text-[5.5rem] lg:text-[7rem]">
              Miss U? <span className="max-md:block">Call.</span>
            </h2>
          </Held>
        </div>
      </section>
      <section className="mx-auto flex w-full max-w-md flex-col gap-4 px-6 py-12 text-center md:py-16">
        <Way inside={inside} />
        {!inside && (
          <p className={hint}>
            You get a private space with sample chats, kept in this browser with a cookie. It’s
            deleted after three days, unless you sign in to keep it. Please don’t use real names or
            private matters.
          </p>
        )}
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
