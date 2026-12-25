"use client";

import { useState } from "react";
import { hint, primary, secondary } from "@/lib/ui";

/** Worded so that it gives away neither person's gender: verbs agree with "बात" or "AI". */
function message(name: string, cloned: boolean) {
  const voice = cloned ? ", मेरी आवाज़ की कॉपी में" : "";
  return `नमस्ते ${name}! आपसे बात करने का मन है। यह लिंक खोलिए और "बात करें" दबाइए। शुरू में एक AI बोलेगा${voice}, फिर हमारी बात हो सकती है। कोई ऐप नहीं चाहिए। लिंक एक घंटे तक चलेगा।`;
}

type Props = {
  person: string;
  /** Where they answer, as a full address. */
  link: string;
  /** Whether the call opens in a copy of the user's voice. */
  cloned: boolean;
  onSent: () => void;
};

/** Nothing makes their phone ring, so the user sends the link. */
export function SendLink({ person, link, cloned, onSent }: Props) {
  const [copied, setCopied] = useState(false);
  const [menuFailed, setMenuFailed] = useState(false);
  const text = `${message(person, cloned)}\n${link}`;
  const hasMenu = typeof navigator.share === "function" && !menuFailed;

  async function share() {
    try {
      await navigator.share({ text });
      onSent();
    } catch (reason) {
      // Closing the menu without sending is a choice, not an error.
      if (!(reason instanceof DOMException && reason.name === "AbortError")) setMenuFailed(true);
    }
  }

  return (
    <>
      <details>
        <summary className="cursor-pointer text-lg font-semibold">Read the message</summary>
        <p lang="hi" className="mt-3 border-l-4 border-accent py-1 pl-4 text-xl wrap-anywhere">
          {text}
        </p>
      </details>
      {hasMenu ? (
        <button type="button" onClick={share} className={primary}>
          Send the link
        </button>
      ) : (
        <a
          href={`https://wa.me/?text=${encodeURIComponent(text)}`}
          target="_blank"
          rel="noreferrer"
          onClick={onSent}
          className={primary}
        >
          Send on WhatsApp
        </a>
      )}
      <button
        type="button"
        className={secondary}
        onClick={async () => {
          await navigator.clipboard.writeText(link);
          setCopied(true);
          onSent();
        }}
      >
        {copied ? "Copied" : "Copy link"}
      </button>
      <p className={hint}>The link works for an hour. They have nothing to install.</p>
    </>
  );
}
