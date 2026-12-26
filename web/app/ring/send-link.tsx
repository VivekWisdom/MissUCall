"use client";

import { useState } from "react";
import { useInPhoneApp } from "@/components/phone-app";
import { useWords } from "@/components/screens";
import type { CallLanguage } from "@/lib/call-languages";
import { htmlLang } from "@/lib/languages";
import { tellApp } from "@/lib/phone-app";
import { hint, primary, secondary } from "@/lib/ui";

type Props = {
  /** What to send with the link, in the language of their calls. */
  message: string;
  language: CallLanguage;
  /** Where it takes them, as a full address. */
  link: string;
  /** How long it works. */
  note: string;
  onSent?: () => void;
};

/** The user sends the link themselves, from their own phone. */
export function SendLink({ message, language, link, note, onSent }: Props) {
  const words = useWords();
  const t = words.linkMessage;
  const [copied, setCopied] = useState(false);
  const [menuFailed, setMenuFailed] = useState(false);
  const text = `${message}\n${link}`;
  const inApp = useInPhoneApp();
  const hasMenu = inApp || (typeof navigator.share === "function" && !menuFailed);

  async function share() {
    if (inApp) {
      tellApp({ type: "share", text });
      return onSent?.();
    }
    try {
      await navigator.share({ text });
      onSent?.();
    } catch (reason) {
      // Closing the menu without sending is a choice, not an error.
      if (!(reason instanceof DOMException && reason.name === "AbortError")) setMenuFailed(true);
    }
  }

  return (
    <>
      <details>
        <summary className="cursor-pointer text-lg font-semibold">{t.read}</summary>
        <p lang={htmlLang(language)} className="mt-3 border-l-4 border-accent py-1 pl-4 text-xl wrap-anywhere">
          {text}
        </p>
      </details>
      {hasMenu ? (
        <button type="button" onClick={share} className={primary}>
          {t.send}
        </button>
      ) : (
        <a
          href={`https://wa.me/?text=${encodeURIComponent(text)}`}
          target="_blank"
          rel="noreferrer"
          onClick={onSent}
          className={primary}
        >
          {t.sendWhatsApp}
        </a>
      )}
      <button
        type="button"
        className={secondary}
        onClick={async () => {
          await navigator.clipboard.writeText(link);
          setCopied(true);
          onSent?.();
        }}
      >
        {copied ? words.copied : words.copyLink}
      </button>
      <p className={hint}>{note}</p>
    </>
  );
}
