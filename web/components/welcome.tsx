import Link from "next/link";
import { hint, quiet, title } from "@/lib/ui";
import app from "../../app.config.json";
import { Wordmark } from "./logo/wordmark";
import { TryIt } from "./try-it";

/** A short way in, for someone who opens a page inside the app without a space. */
export function Welcome() {
  return (
    <div className="flex flex-1 flex-col justify-between gap-8">
      <Wordmark className="h-10 self-start" />
      <div className="flex flex-1 flex-col justify-center gap-4">
        <h1 className={title}>You need a space to see this</h1>
        <p className="text-xl">
          {app.name} keeps each visitor’s people and recaps in a private space. Opening one takes a
          moment, and there’s no login.
        </p>
      </div>
      <div className="flex flex-col gap-3">
        <TryIt />
        <Link href="/welcome" className={`${quiet} flex items-center justify-center`}>
          What is {app.name}?
        </Link>
        <p className={hint}>
          Your space is kept in this browser with a cookie, and deleted after three days. Please
          don’t use real names or private matters.
        </p>
      </div>
    </div>
  );
}
