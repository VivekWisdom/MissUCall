# Elefonto

Call the ones you miss.

You send someone you love a call link. When they open it, an AI says hello first, in a copy of your voice. If you're both free, it connects you and the AI leaves. If you're busy, an AI companion keeps them company, takes a message, and sends you a recap so that your next call is easy. If you speak different languages, you can ask the AI to stay and translate. The aim is more real conversations between people, not more minutes with an AI.

Built for the Sarvam Year-End Hackathon, "Call Family More" track.

**Try it:** https://missucall.vercel.app. You don't need to sign in: your space is private to your browser and is deleted after three days. Sign in with Google to keep it and open it on your other devices. A practice person is included, so you can play both sides.

## A call, step by step

1. You send the person a link, by WhatsApp or any other app. They open it in a browser, with nothing to install, and hear an opening **in a copy of your voice**. It says straight away that it's an AI.
2. It checks that they're free. If not, it asks for a better time and says goodbye.
3. You get 25 seconds to join.
4. **You join:** the AI says one line and leaves the room. It hears nothing after that. The one exception is live translation, which is off until you switch it on for someone: the AI tells you both that it stays, keeps nothing, and either of you can send it away.
5. **You don't:** the AI takes over. It's also called Elefonto, has its own voice, and says that it's an AI. It chats, takes messages, and remembers earlier calls. How it talks depends on their age group, and you can have it speak slower or wait longer.
6. You get a recap: mood and the reason for it, what they shared, what to ask next, and a good time to call.

The Today screen then suggests one person to call, and says why. The calendar shows each month: who to call on which day, and when you talked. You can add a reminder by saying "call Mammi on Sunday at six", and keep one thing from a call, or a letter that you photograph. The AI never uses what you keep, unless you switch that on for one thing. "This month" puts the best of those lines on one page.

"Who calls whom this week" shares the calls out in a family or among friends, so that they don't all fall on Sunday. Plain code makes the plan from when everyone is free. Once you choose it, your own calls become reminders, and the others' turns show in your calendar in a lighter style. The app contacts nobody in it, and never says whether someone else's call took place.

## What each Sarvam model does

| Model | Job |
|---|---|
| Instant Voice Cloning (beta) | The opening, and nothing else. One saved voice for each style: warm, neutral, happy, expressive, sad. |
| Saaras v4 | Live speech to text, Hindi mixed with English. Also checks the spoken consent before a voice is cloned. |
| Prism | Reads every reply for "stop calling me", an emergency, "I'm busy" and more. Checks each note for privacy and truth. Scores mood. |
| Sarvam 105B | The AI's side of the chat, the notes for the recap, and translation. |
| Sarvam Translate | What the person said themselves in a recap, and live translation when 105B fails. |
| Bulbul v4 Flash | The AI's voice. |
| Sarvam Dictate | Writes down a reminder or a moment you say aloud, and fills in the form. Nothing is saved until you check it. |
| Document AI | Reads a photographed letter or recipe from home. You correct the text, and the photo isn't saved. |
| Cowork (Managed Agents), an agent on Sarvam 105B | Turns a change to the week plan, such as "Kavya is travelling till Thursday", into changes from a fixed list. It sees labels instead of the group's names. Our code checks each change and makes the plan. |
| DeepSeek V4.1 Flash, an open model on Sarvam's Token Factory | Picks the moments for "This month" and gives them a title. |

Every model runs on Sarvam. The open model gets only lines you can already see, and chooses them by number, so it can't make up a memory. Prism checks its title.

## How it's built

```
web (Next.js) --> api (FastAPI) --> Supabase
      |                                ^
      +--> LiveKit room <-- worker (LiveKit Agents) --> Sarvam
```

The call is a plain Python state machine (`backend/src/missucall/core/flow.py`). Models supply answers. Code decides every move. More in the [plan](docs/plan.md).

## Rules held in code

Each of these has automated tests.

- Every call opens with a fixed line that says it's an AI. No model writes or skips it.
- Nobody real is called without recorded consent, or outside 9 AM to 8 PM where they live. People with their own account choose their own hours.
- A week plan has only adults who said yes to calls, and changes nothing in the calendar until you choose it.
- A reminder never calls anyone. Someone who said "stop calling me" drops out of the calendar.
- Calling outside the times that suit them needs the user to confirm first.
- "Stop calling me" blocks later calls. The user can't undo it.
- Private things are dropped before anything is saved. Mood reasons and suggested questions are built only from what is left.
- Under 18, the AI companion never chats and no mood is noted. The app only connects the two people.
- Mood comes from words, never tone, and only for adults. When unsure, it says "not sure". The person is told, and can refuse.
- You can clone a voice only after ticking a box and saying a consent sentence. Deleting a voice deletes it at Sarvam too.

## Run it

You need Node 24+, pnpm, Python 3.12+, [uv](https://docs.astral.sh/uv/), the Supabase CLI, and accounts with Sarvam, LiveKit Cloud and Supabase. Calls use Sarvam credits.

```bash
cp .env.example .env            # then add your keys
(cd web && pnpm install)
(cd backend && uv sync)
supabase link && supabase db push
scripts/dev.sh                  # then open http://localhost:3000
```

`scripts/dev.sh --visitor` shows what a new visitor sees on a public link: a private space with sample chats and daily limits, deleted after three days.

## Put it online

The website and API run on Vercel, and the voice worker on LiveKit Cloud. `scripts/deploy.sh` sends the last commit to both. Set the keys from `.env.example` there, plus `HOSTED=1`, `OWNER_CODE` and `CRON_SECRET` on Vercel. Never set `LOCAL_OWNER` on a server.

## Tests

```bash
cd backend && uv run pytest                               # rules, no network
uv run --project backend scripts/live_calls.py            # 20 real calls with synthetic people
uv run --project backend scripts/eval_prism.py            # Prism on labelled replies
uv run --project backend scripts/eval_recap.py            # recaps: privacy, mood, notes
```

Last results, 25 December 2026, all with made-up conversations and synthetic voices:

| Check | Result |
|---|---|
| Live call scenarios | 20 of 20, one of them on a second try after a request limit |
| Replies read correctly by Prism | 149 of 153, with no missed stop request or emergency |
| Clean recaps | 48 to 51 of 57, with nothing private let through |
| Delay before a reply | about 1.5 s |

The wording and thresholds were tuned on these same sets, so expect lower numbers with real speech.

## What doesn't work yet

- Calls with a link are in the browser, in 11 languages. Your own screens are in the same 11, and a recap is translated into yours by an AI, which can get things wrong. No fluent speaker has checked the calls in any language but Hindi and English, or the screens in any but English. You send a link and they open it. Keep your page open, because that is where you join.
- Their phone rings by itself only with our app (`mobile/`). It has been tried on one Android phone, isn't in any store, and has never run on an iPhone.
- The AI can also answer a real phone number when you can't pick up ([how](docs/phone-line.md)). So far only the maker of this app has one. Sarvam records those calls and keeps them for a day, so nobody else should call it yet.
- It hasn't been tested with many real people, noisy rooms or strong accents.
- Nothing checks that a voice recording is really yours. You tick a box and say so.
- Someone who is deleted and added again has lost their "stop calling me". Deleting removes everything about them, so nothing is left to know them by. The [plan](docs/plan.md) is to keep it with their phone number.
- An emergency reaches you while the app is open, or as a notification where you switched those on. If neither works, nobody is told. It is not a safety service.
- About one recap in seven has a mistake, usually a missed note. When someone keeps one worry private, a harmless one may be held back too.
- What someone asks to keep private is forgotten by the AI too.
- It can't check anyone's age, or that a parent said yes. It trusts the user.

See [PROGRESS.md](PROGRESS.md) for the full list.

## Licence, permission and citation

- **Code:** [MIT](LICENSE). Use it, change it and share it, but keep the copyright and licence notice.
- **Name, logo and elephant:** not covered by the MIT licence. That means the Elefonto name, the drawings in `brand/`, `web/components/logo/` and the app icons, and the elephant character. Please ask first, by opening an issue.
- **Citation:** if you build on this project, please credit it with a link here. [CITATION.cff](CITATION.cff) has the details, and GitHub shows them under "Cite this repository".
- **Sarvam wordmark:** `web/public/sarvam-wordmark.svg` belongs to Sarvam AI and isn't covered by the MIT licence. Its use follows their [brand guidelines](https://www.sarvam.ai/brand-guidelines).
- **Font:** Mukta is under the [SIL Open Font License](web/assets/mukta-OFL.txt).
