import Image from "next/image";
import Link from "next/link";
import { OpeningWordmark } from "@/components/logo/opening-wordmark";
import { LanguageChoice } from "@/components/screens";
import { GoogleSignIn } from "@/components/keep-space";
import { TryIt } from "@/components/try-it";
import { hint, primary, quiet } from "@/lib/ui";
import app from "../../../app.config.json";
import { Hello } from "./hello";
import { Joys } from "./joys";
import { Held } from "./string-phone";
import { TryACall } from "./try-a-call";
import { Watch } from "./watch";
import { callLanguages, NOT_YET, PROMISES, SARVAM } from "./words";

const wide = "mx-auto w-full max-w-6xl px-6 md:px-12";
const tan = "text-[#e0ab74]"; // the same cup on green, where the brown would sink in

/** Off until the film is made again: it still shows the app's old name and logo. */
const SHOW_FILM = false;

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

/** A long list that opens with a tap. Search in the page still finds what is inside. */
function Fold({ title, note, children }: { title: string; note?: string; children: React.ReactNode }) {
  return (
    <details className="group border-t-2 border-foreground/15 last:border-b-2">
      <summary className="flex min-h-18 cursor-pointer list-none items-center justify-between gap-4 py-3 text-2xl font-semibold focus-visible:outline-4 focus-visible:outline-foreground md:text-3xl [&::-webkit-details-marker]:hidden">
        {title}
        <span
          aria-hidden
          className="flex size-10 shrink-0 items-center justify-center rounded-full bg-[#f2b134] text-3xl leading-none transition-transform group-open:rotate-45"
        >
          +
        </span>
      </summary>
      <div className="pb-8">
        {note && <p className="pb-4 text-xl text-muted">{note}</p>}
        {children}
      </div>
    </details>
  );
}

function Lines({ items }: { items: [string, string][] }) {
  return (
    <ul className="flex flex-col divide-y divide-foreground/15 border-y border-foreground/15">
      {items.map(([strong, rest]) => (
        <li key={strong} className="py-4 text-xl">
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
      <header className="mx-auto max-w-7xl px-6 py-4 md:px-10 md:py-5">
        <OpeningWordmark className="h-15 md:mx-auto md:h-21" />
      </header>
      <div className="pull">
        <div className="on-green pt-6 md:pt-8">
          <div className="mx-auto max-w-7xl px-3 md:px-10">
            <Hello
              size="[--cup:3.25rem] [--hang:17rem] [--elephant:8.5rem] md:[--cup:7rem] md:[--hang:22.5rem] md:[--elephant:12rem]"
              you="text-foreground"
              them={tan}
            >
              <h1 className="absolute inset-x-0 top-12 mx-auto max-w-[8ch] text-center text-[min(3.4rem,13vw)] leading-[0.98] font-semibold tracking-tight md:top-20 md:max-w-[10ch] md:text-[4.25rem] lg:text-[7.25rem]">
                {app.tagline}
              </h1>
            </Hello>
          </div>
        </div>
        <section className="mx-auto flex max-w-3xl flex-col items-center px-6 pt-8 pb-16 text-center md:pt-10 md:pb-24">
          <p className="text-xl text-balance md:text-2xl">
            Send someone you love a call link. When they open it, an AI says hello for you. If you’re
            both free, it connects you and leaves. If you’re busy, an AI called {app.name} keeps them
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

      <TryACall />

      {SHOW_FILM && (
        <section className={`${wide} flex flex-col gap-6 pt-16 md:gap-8 md:pt-24`}>
          <h2 className="text-4xl leading-tight font-semibold tracking-tight md:text-5xl">
            See it for real
          </h2>
          <Watch />
          <p className="text-lg text-muted">
            Setup, then two practice calls in Hindi, filmed in the app and cut short. The names are
            made up, and every voice is a stock AI voice.
          </p>
        </section>
      )}

      <Joys />

      <section className={`${wide} flex flex-col gap-10 pb-16 md:pb-24`}>
        <h2 className="text-4xl leading-tight font-semibold tracking-tight md:text-5xl">
          Good to know
        </h2>
        <ul className="grid gap-8 md:grid-cols-3">
          {PROMISES.slice(0, 3).map(([strong, rest]) => (
            <li key={strong} className="border-l-4 border-accent pl-5 text-xl">
              <b className="font-semibold">{strong}</b> <span className="text-muted">{rest}</span>
            </li>
          ))}
        </ul>
        <p className="rounded-3xl bg-[#f2b134] p-6 text-xl md:p-8 md:text-2xl">
          <b className="font-semibold">They only need a browser.</b> No app and no account. You
          send the link the way you normally message them, and it works for an hour.
        </p>
        <div>
          <Fold
            title="More promises"
            note="These are rules in the code, with tests. They aren’t just instructions to an AI."
          >
            <Lines items={PROMISES.slice(3)} />
          </Fold>
          <Fold title="What doesn’t work yet">
            <Lines items={NOT_YET} />
          </Fold>
          <Fold
            title="What each Sarvam model does"
            note="Every AI model in the app runs at Sarvam, and all but one are its own. They supply the answers, and plain code decides each move in the call."
          >
            <Lines items={SARVAM} />
          </Fold>
        </div>
      </section>

      <section className="on-green pt-14 md:pt-20">
        <div className="tighten mx-auto max-w-7xl px-3 md:px-10">
          <Held
            size="[--cup:3.25rem] [--hang:11rem] [--elephant:7rem] md:[--cup:7rem] md:[--hang:13rem] md:[--elephant:8.5rem]"
            you="text-foreground"
            them={tan}
          >
            <h2 className="absolute inset-x-0 top-16 text-center text-[min(3.1rem,13vw)] leading-none font-semibold tracking-tight text-balance md:top-24 md:text-[5.5rem]">
              {app.tagline}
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
