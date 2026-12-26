import { Cup } from "./string-phone";

/** What else the app does, as cards: a row to swipe on a phone, side by side on a wide screen. */

const bubble = "rounded-2xl bg-white px-4 py-2 text-xl font-semibold text-[#2b211b]";

const JOYS: { name: string; text: string; colour: string; art: React.ReactNode }[] = [
  {
    name: "Ring each other",
    text: "You both have an account? Then you ring each other directly, with no AI in the call. If nobody answers, it takes a message.",
    colour: "bg-accent",
    art: (
      <span className="flex w-full max-w-60 items-center">
        <Cup className="w-16 text-[#fdf8f1]" />
        <span className="h-1.5 flex-1 bg-[#f2b134]" />
        <Cup flip className="w-16 text-[#e0ab74]" />
      </span>
    ),
  },
  {
    name: "Share the calls",
    text: "Who calls Nani this week? Make a plan for the family, so that the calls don’t all fall on Sunday.",
    colour: "bg-[#8a5a34]",
    art: (
      <span className="flex flex-col gap-1.5 text-lg font-semibold">
        {[
          ["Tue", "Kavya"],
          ["Thu", "Papa"],
          ["Sun", "You"],
        ].map(([day, who]) => (
          <span key={day} className="flex w-44 justify-between rounded-xl bg-white px-4 py-0.5 text-[#2b211b]">
            {who} <span className="text-muted">{day}</span>
          </span>
        ))}
      </span>
    ),
  },
  {
    name: "Letters from home",
    text: "Photograph a letter or a family recipe. The app reads it, you correct it, and the words are kept.",
    colour: "bg-[#f2b134]",
    art: (
      <svg viewBox="0 0 120 84" className="w-36" aria-hidden>
        <rect x="22" y="2" width="76" height="60" rx="4" fill="#fff" />
        <path d="M32 16H88M32 27H80M32 38H86" stroke="#1f6b4f" strokeWidth="4" strokeLinecap="round" />
        <path d="M6 34L60 62L114 34V74Q114 82 106 82H14Q6 82 6 74Z" fill="#b8321f" />
        <path d="M6 76L48 54M114 76L72 54" stroke="#fdf8f1" strokeOpacity=".5" strokeWidth="3" />
      </svg>
    ),
  },
  {
    name: "A calendar you talk to",
    text: "Say “call Papa on Sunday at six”. It fills in the reminder, and you check it before it’s saved.",
    colour: "bg-[#1a1310]",
    art: (
      <span className="flex gap-1.5 text-lg font-semibold">
        {["Fr", "Sa", "Su", "Mo"].map((day) => (
          <span
            key={day}
            className={`flex h-14 w-9 items-center justify-center rounded-xl ${day === "Su" ? "-translate-y-2 bg-[#f2b134] text-[#2b211b]" : "bg-white/20 text-white"}`}
          >
            {day}
          </span>
        ))}
      </span>
    ),
  },
  {
    name: "Two languages, one family",
    text: "They speak Bengali and you speak English? Ask the AI to stay and translate, sentence by sentence.",
    colour: "bg-[#e58a3c]",
    art: (
      <span className="flex flex-col gap-2">
        <span lang="bn" className={`${bubble} self-start rounded-bl-none`}>
          কেমন আছিস?
        </span>
        <span className={`${bubble} self-end rounded-br-none`}>How are you?</span>
      </span>
    ),
  },
  {
    name: "This month",
    text: "The good moments from your chats, together on one page.",
    colour: "bg-[#b8321f]",
    art: (
      <span className="relative block h-24 w-36">
        <span className="absolute inset-0 rotate-6 rounded-2xl bg-white/40" />
        <span className="absolute inset-0 -rotate-3 rounded-2xl bg-white/70" />
        <span className="absolute inset-0 flex flex-col justify-center gap-1 rounded-2xl bg-white px-4 text-[#2b211b]">
          <b className="text-lg">December</b>
          <span className="h-2 w-24 rounded bg-[#f2b134]" />
          <span className="h-2 w-16 rounded bg-[#f2b134]" />
        </span>
      </span>
    ),
  },
];

export function Joys() {
  return (
    <section className="py-16 md:py-24">
      <h2 className="mx-auto max-w-6xl px-6 text-4xl font-semibold tracking-tight md:px-12 md:text-5xl">
        More reasons to talk
      </h2>
      <ul
        // Focusable, so that the row can be scrolled with the keyboard.
        tabIndex={0}
        aria-label="More reasons to talk"
        className="mx-auto mt-8 flex max-w-6xl snap-x snap-mandatory scroll-px-6 gap-4 overflow-x-auto md:scroll-px-12 px-6 pb-4 focus-visible:outline-4 focus-visible:outline-foreground lg:grid md:px-12 lg:grid-cols-3 lg:gap-6 lg:overflow-visible"
      >
        {JOYS.map(({ name, text, colour, art }) => (
          <li
            key={name}
            className="joy flex w-[78%] max-w-80 shrink-0 snap-start flex-col overflow-clip rounded-3xl bg-white lg:w-auto"
          >
            <span
              aria-hidden
              className={`joy-art flex h-44 items-center justify-center px-4 ${colour}`}
            >
              {art}
            </span>
            <span className="flex flex-col gap-2 p-5">
              <h3 className="text-2xl leading-tight font-semibold">{name}</h3>
              <span className="text-lg text-muted">{text}</span>
            </span>
          </li>
        ))}
      </ul>
    </section>
  );
}
