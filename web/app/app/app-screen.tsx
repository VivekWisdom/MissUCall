"use client";

import { useSyncExternalStore } from "react";
import { LogoMark } from "@/components/logo/logo-mark";
import { ApiError, useLoad } from "@/lib/api";
import { asCallLanguage, type CallLanguage } from "@/lib/call-languages";
import { htmlLang } from "@/lib/languages";
import { APP_PAGE, CALL_PAGE } from "@/lib/to-them";
import { primary } from "@/lib/ui";
import app from "../../../app.config.json";

type Invite = { user_name: string; language: CallLanguage };

/** With no invitation to say which language they use, their phone's own is the best guess. */
function phoneLanguage() {
  const code = navigator.language.split("-")[0];
  return asCallLanguage(code === "or" ? "od" : code);
}

/** Only shows who sent it. They agree in the app, never here. */
export function AppScreen({ code }: { code: string }) {
  const guess = useSyncExternalStore(() => () => {}, phoneLanguage, () => "hi" as const);
  const { data: invite, failed } = useLoad<Invite>(
    `/api/app/invite?code=${encodeURIComponent(code)}`,
  );
  const language = invite?.language ?? guess;
  const t = APP_PAGE[language];
  const status = failed instanceof ApiError ? failed.status : null;

  return (
    <main
      lang={htmlLang(language)}
      className="mx-auto flex w-full max-w-md flex-1 flex-col items-center justify-between gap-8 px-6 py-14 text-center"
    >
      <div className="flex flex-1 flex-col justify-center gap-4">
        <LogoMark className="mb-4 size-36 self-center" />
        <h1 aria-live="polite" className="text-4xl leading-snug font-semibold text-balance">
          {invite
            ? t.ready(invite.user_name)
            : status === 404
              ? t.expired
              : status === 409
                ? CALL_PAGE[language].stopped
                : failed && t.failed}
        </h1>
        {invite && <p className="text-2xl text-muted">{t.about}</p>}
      </div>
      {invite && (
        <div className="flex w-full flex-col gap-5">
          <a
            href={`${app.name.toLowerCase()}://pair?code=${encodeURIComponent(code)}`}
            className={primary}
          >
            {t.open}
          </a>
          <p className="text-xl text-muted">{t.without}</p>
        </div>
      )}
    </main>
  );
}
