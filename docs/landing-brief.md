# Brief: redesign the landing page around the new logo

Vivek asked for this on 25 December 2026. The logo, its motion, the icons and the heading font are already in the repo. This job is the landing page only: `web/components/landing/`, shown by `/welcome` and `/how-it-works`.

## What he said

- Redesign the landing page with these assets and this theme in mind.
- **He really likes the cups and thread idea. Keep it at the heart of the page.** Build on it. Don't replace it with the elephant or cut it down to decoration.
- He wants the green theme.

## What the logo means

The elephant is the AI, and has the same name as the app. It holds a phone receiver in its trunk. It keeps the line while the user is busy, and ducks out when they join. What is left is the line between two phones. In the name itself, a thread hangs from the first o to the last.

That is the same story as the cups and thread: two people, one line. So let them share it. Some ways to try:

- The thread runs from one cup to the other. The elephant holds it up in the middle while someone is missing, then lets go and leaves, and the thread pulls tight between the two cups.
- The curve of the slack thread is the one under the name.
- In "You join", the elephant leaves. In "You can't", it stays and holds the thread.

Pick the strongest and drop the rest. One good moment is better than an elephant in every section.

## What there is to use

| Thing | Where |
|---|---|
| Icon and name with the thread, playing its opening once | `components/logo/opening-wordmark.tsx` |
| The same, still | `components/logo/wordmark.tsx` |
| Square logo that shows how a call is going (`ringing`, `hello`, `join`, `company`, `together`, `goodbye`, `calm`) | `components/logo/logo-mark.tsx` |
| The elephant alone, to place in a drawing | `components/logo/elephant.tsx`, with poses from `lib/logo-motion.ts` |
| Cups, thread and how it tightens | `components/landing/string-phone.tsx`, and `--drop` in `app/globals.css` |
| Files for use outside the app | `brand/` |

**Colours:** green `#1f6b4f`, off-white `#fdf8f1`, brown-black text `#2b211b`, amber `#f4b23c` for the elephant. The thread is red `#b8321f` with a yellow twist, and the other cup is brown `#8a5a34`. Amber on off-white is too pale for text.

**Type:** Baloo 2 for headings (`font-display`, already set on `h1` to `h3`) and Mukta for the rest. Bengali falls back to Hind Siliguri.

**Lines:** "Call the ones you miss." is the tagline and "Voices You Love" goes with the name in titles. Both are in `app.config.json`. The tagline also closes the page.

## Rules that still hold

- Every claim must match the code, as `CLAUDE.md` says. Don't add claims, numbers or quotes. Keep the facts in `words.ts`, including "What doesn't work yet".
- Never show the elephant on a call after the AI has left it, and never let it pass for a person.
- The product name comes from `app.config.json`. A test checks this.
- Everything must work with less motion, with a keyboard, on a 390 pixel phone and on a wide screen.
- "Try it" stays the one main button, near the top.
- No new dependencies.

## Done when

`pnpm lint` and `pnpm build` pass in `web/`, `uv run pytest` passes in `backend/`, and you have looked at the page at 390 and 1280 pixels wide, with and without reduced motion. Then show Vivek and stop. Don't commit, push or deploy until he says so.
