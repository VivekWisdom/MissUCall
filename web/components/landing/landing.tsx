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
import { Promises } from "./promises";
import { Story } from "./story";
import { Held } from "./string-phone";
import { TryACall } from "./try-a-call";
import { Watch } from "./watch";
import { LANGUAGES, PLACES, TOOLS } from "./words";

const wide = "mx-auto w-full max-w-6xl px-6 md:px-12";
const tan = "text-[#e0ab74]"; // the same cup on green, where the brown would sink in

/** Turn it off when a screen or a rule in the film changes, until it is made again. */
const SHOW_FILM = true;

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

/** The whole story, for someone with no space yet. `inside` is for someone who has one. */
export function Landing({ inside }: { inside?: boolean }) {
  return (
    <main className="overflow-x-clip">
      <header className="mx-auto max-w-7xl px-6 py-4 md:px-10 md:py-5">
        <OpeningWordmark className="mx-auto h-15 md:h-21" />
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
            Send someone you love a call link, and an AI says hello for you. If you’re both free, it
            connects you and leaves. If you’re busy, it keeps them company and tells you how they are.
          </p>
          <div className="mt-7 flex w-full max-w-md flex-col gap-4">
            <Way inside={inside} />
            {!inside && (
              <div className="text-left">
                <LanguageChoice withoutSpace />
              </div>
            )}
            <p className={hint}>
              {!inside && "No sign-in needed: you get a private space for three days, kept with a cookie. "}
              In a practice call you play both sides, so nobody is really called.
            </p>
            <p className="text-lg font-semibold text-balance">On the web and Android. iPhone very soon.</p>
          </div>
          <PoweredBy />
        </section>
      </div>

      <Story />

      <TryACall />

      {SHOW_FILM && (
        <section className={`${wide} flex flex-col gap-6 pt-16 md:gap-8 md:pt-24`}>
          <h2 className="text-4xl leading-tight font-semibold tracking-tight text-balance md:text-5xl">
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

      <section className="bg-[#f2b134]">
        <div className={`${wide} py-14 md:py-20`}>
          <h2 className="text-4xl leading-tight font-semibold tracking-tight text-balance md:text-5xl">
            They only need a browser
          </h2>
          <ul className="mt-8 grid gap-8 md:grid-cols-3">
            {PLACES.map(([where, when, how]) => (
              <li key={where} className="flex flex-col gap-1 border-t-4 border-foreground pt-4">
                <h3 className="text-3xl font-semibold">{where}</h3>
                <p className="text-xl font-semibold">{when}</p>
                <p className="text-lg">{how}</p>
              </li>
            ))}
          </ul>
        </div>
      </section>

      <Promises />

      <section className={`${wide} py-16 md:py-24`}>
        <h2 className="text-4xl leading-tight font-semibold tracking-tight text-balance md:text-5xl">
          Built with Sarvam
        </h2>
        <p className="mt-3 text-xl text-muted">
          Every AI model in it runs at Sarvam. Calls work in {LANGUAGES} languages.
        </p>
        <ul className="mt-8 grid grid-cols-2 gap-3 md:grid-cols-3 md:gap-4 lg:grid-cols-4">
          {TOOLS.map(([name, job]) => (
            <li
              key={name}
              className="flex flex-col gap-1 rounded-2xl bg-white p-4 last:bg-accent last:text-white md:p-5"
            >
              <h3 className="text-xl leading-tight font-semibold">{name}</h3>
              <p className="text-lg leading-snug opacity-80">{job}</p>
            </li>
          ))}
        </ul>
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
