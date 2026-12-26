import Link from "next/link";
import { hint, quiet, title } from "@/lib/ui";
import app from "../../app.config.json";
import { Wordmark } from "./logo/wordmark";
import { LanguageChoice, useWords } from "./screens";
import { GoogleSignIn } from "./keep-space";
import { TryIt } from "./try-it";

/** A short way in, for someone who opens a page inside the app without a space. */
export function Welcome() {
  const t = useWords().welcome;
  return (
    <div className="flex flex-1 flex-col justify-between gap-8">
      <Wordmark className="h-14 self-center" />
      <div className="flex flex-1 flex-col justify-center gap-4">
        <h1 className={title}>{t.title}</h1>
        <p className="text-xl">{t.text(app.name)}</p>
      </div>
      <div className="flex flex-col gap-3">
        <TryIt />
        <GoogleSignIn />
        <Link href="/welcome" className={`${quiet} flex items-center justify-center`}>
          {t.whatIs(app.name)}
        </Link>
        <p className={hint}>{t.kept}</p>
        <LanguageChoice withoutSpace />
      </div>
    </div>
  );
}
