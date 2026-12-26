import app from "../../../app.config.json";
import { ALL_LANGUAGES, htmlLang } from "@/lib/languages";
import { loadWords, wordsIn } from "@/lib/words";
import { en } from "@/lib/words/en";

/**
 * The script that shows our notifications, also while no page is open. It holds their texts in every
 * language, because it can't rely on fetching any. It keeps no pages and answers no requests.
 */
async function script() {
  await Promise.all(ALL_LANGUAGES.map(loadWords));
  const texts = Object.fromEntries(
    ALL_LANGUAGES.map((language) => {
      const { notify, numbers, account, family } = wordsIn(language) ?? en;
      const { someone, emergency, rang, chatted, asked, works } = notify;
      const says = {
        ...{ emergency, rang, chatted, asked, test: works },
        ...{ direct: account.callsYou, broken: numbers.broken, answered: family.answered },
      };
      return [language, { lang: htmlLang(language), someone, says }];
    }),
  );
  return `const APP = ${JSON.stringify(app.name)};
const TEXTS = ${JSON.stringify(texts)};
(${worker})();
`;
}

/** Runs in the browser, so it can use nothing from this file but APP and TEXTS. */
const worker = `function () {
  self.addEventListener("install", () => self.skipWaiting());

  self.addEventListener("push", (event) => {
    const { kind, name, language, open, tag } = event.data.json();
    const { lang, someone, says } = TEXTS[language] ?? TEXTS.en;
    const title = kind === "test" ? APP : (name ?? someone);
    // Browsers keep the script they got when notifications were turned on. This fetches today's texts.
    event.waitUntil(self.registration.update().catch(() => {}));
    // An open page then shows it at once, instead of the next time it asks.
    if (kind === "direct") {
      event.waitUntil(
        self.clients.matchAll({ type: "window" }).then((pages) => {
          for (const page of pages) page.postMessage("ringing");
        }),
      );
    }
    event.waitUntil(
      self.registration.showNotification(title, {
        body: says[kind] ?? "",
        lang,
        icon: "/icon-192.png?v=2",
        badge: "/badge-96.png",
        tag,
        renotify: Boolean(tag),
        requireInteraction: kind === "emergency",
        data: { open },
      }),
    );
  });

  self.addEventListener("notificationclick", (event) => {
    event.notification.close();
    const { href } = new URL(event.notification.data.open, self.location.origin);
    event.waitUntil(
      (async () => {
        const pages = await self.clients.matchAll({ type: "window", includeUncontrolled: true });
        // Never move a page that is open: it may be in a call.
        const there = pages.find((page) => page.url === href);
        await (there ? there.focus() : self.clients.openWindow(href));
      })(),
    );
  });
}`;

export async function GET() {
  return new Response(await script(), {
    headers: { "Content-Type": "text/javascript; charset=utf-8", "Cache-Control": "no-cache" },
  });
}
