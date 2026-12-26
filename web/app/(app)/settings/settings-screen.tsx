"use client";

import Link from "next/link";
import { Chevron } from "@/components/chevron";
import { Fold } from "@/components/fold";
import { KeepSpace } from "@/components/keep-space";
import { LoadFailed } from "@/components/load-failed";
import { Loading } from "@/components/loading";
import { NotificationSettings } from "@/components/notifications";
import { OwnHoursSettings } from "@/components/own-hours";
import { PhoneLine } from "@/components/phone-line";
import { LanguageChoice, useWords } from "@/components/screens";
import { useLoad } from "@/lib/api";
import type { Me } from "@/lib/people";
import { heading, hint, quiet, secondary, title } from "@/lib/ui";

/**
 * The language of the screens, notifications and the account. The language of someone's calls is on
 * their own page.
 */
export function SettingsScreen() {
  const words = useWords();
  const t = words.settings;
  const { data: me, failed, reload } = useLoad<Me>("/api/me");

  if (!me) {
    return failed ? <LoadFailed error={failed} onRetry={reload} /> : <Loading />;
  }
  return (
    <>
      <h1 className={title}>{words.nav.settings}</h1>
      <section className="flex flex-col gap-3">
        <LanguageChoice />
        <p className={hint}>{t.appHint}</p>
      </section>

      {me.notify_key && <NotificationSettings publicKey={me.notify_key} />}

      <OwnHoursSettings />

      <PhoneLine />

      <KeepSpace me={me} />

      <Page
        href="/voice"
        name={words.voice.title}
        about={me.can_send_messages ? words.family.voiceAbout : words.voice.about}
      />

      {me.sees_numbers && (
        <Page href="/numbers" name={words.numbers.title} about={words.numbers.open} />
      )}

      <Fold title={words.declutter.help}>
        <Link href="/setup" className={secondary}>
          {t.setupAgain}
        </Link>
        <p className="flex justify-center gap-8">
          <Link href="/how-it-works" className={`${quiet} flex items-center`}>
            {words.voice.howItWorks}
          </Link>
          <Link href="/privacy" className={`${quiet} flex items-center`}>
            {words.voice.privacy}
          </Link>
        </p>
      </Fold>
    </>
  );
}

/** A page inside Settings. */
function Page({ href, name, about }: { href: string; name: string; about: string }) {
  return (
    <Link
      href={href}
      className="flex items-center gap-4 rounded-2xl border-2 border-foreground/20 px-5 py-4 focus-visible:outline-4 focus-visible:outline-offset-4 focus-visible:outline-foreground"
    >
      <span className="flex flex-1 flex-col gap-1">
        <span className={heading}>{name}</span>
        <span className={hint}>{about}</span>
      </span>
      <Chevron />
    </Link>
  );
}
