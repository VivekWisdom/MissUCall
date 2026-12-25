# Plan

Status: M0 to M4 built, 25 December 2026. Docs checked the same day.

## Transport

**LiveKit Cloud rooms, with LiveKit Agents in place of Pipecat.**

- Pipecat's own WebRTC transport is peer-to-peer: one browser to one bot. A third person can't join, so it can't do Ending A.
- Daily and LiveKit both have real rooms. LiveKit also hosts the voice worker, in Mumbai (`ap-south`), on its free plan. With Daily, or with Pipecat on LiveKit, the worker needs a separate paid host, because Vercel is not suited to a process that stays connected for a whole call.
- Sarvam maintains a LiveKit guide covering Saaras v4, 105B and Bulbul v4 Flash.
- Ending A is clean: the worker leaves the room and its process ends the session, so it cannot hear anything. The two people stay connected.
- Cost of this choice: it departs from the brief's Pipecat suggestion, and Sarvam's most detailed latency guide is written for Pipecat.

## Shape

```
web (Next.js, Vercel) --> api (FastAPI, Vercel) --> Supabase
        |                                              ^
        +--> LiveKit room <-- worker (LiveKit Cloud, Mumbai) --> Sarvam
```

- **The opening is rendered before the call**, not during it. The text is fixed, so we generate it once per person with Sarvam's quality check on (streaming skips that check) and store it privately. No cloning delay on the call, and if cloning fails we already know to use the Bulbul wording.
- **Sarvam's latest TTS model**, if our account gets access, voices lines prepared ahead of the call, such as the companion's introduction and goodbye. The live chat stays on Bulbul v4 Flash.
- **Rules live in one Python package** used by both the API and the worker: consent, stop, calling hours, disclosure, private items, mood. One implementation, one test suite.
- **The state machine is plain Python** with no network calls, so scripted conversations can test it directly.

## Measured on 25 December

| What | Result |
|---|---|
| Cloned voice, time to first audio | 0.93 s over HTTP, 0.85 s over WebSocket. Neither matters on a call, because the opening is rendered beforehand. |
| Delay the caller hears before a reply | **1.41 s** median, 1.43 s slowest (one call, four replies, synthetic caller) |
| Same, before tuning | 1.95 s |

Most of the delay is Saaras deciding that someone has finished. It waits 1000 ms by default; we use 500 ms. It can go lower, but would cut off people who pause mid-sentence.

## Memory and recap (M3)

1. During the companion chat, what is said stays in the worker's memory only.
2. Before a normal goodbye, she asks what may be passed on. She also says at the start that she passes things on, so hanging up suddenly still gives a fair recap. "Nothing" means no notes and no mood.
3. After she has left the room, 105B writes short notes and names what was asked to be kept private.
4. Prism checks each note: is it private, did they really say it, what feeling does it show. If someone asked for privacy and we can't tell about what, nothing is shared.
5. The mood reason is made of shared notes, never written by a model. The suggested question is written from shared notes only, and Prism checks that it doesn't invent anything.
6. The next call starts from the saved notes, with how long ago each was said.

This departs from the brief in one way: private items are not stored with a flag. They are not stored at all, so nothing can leak later. The cost is that Meera forgets them too.

## The app around the call (M4)

- **Today** suggests one person at most. The order is: an emergency in the last day, low on the last two calls, a better time they gave, a chat with the companion that the user hasn't followed up, then overdue. Once the two have talked, earlier calls no longer count.
- **People** holds details, consent and past recaps. The user can't set what belongs to the person: consent needs a ticked box and is refused after a stop, and a mood note the person refused stays off.
- **My voice** needs a ticked box and a spoken consent sentence, which Saaras writes down and Prism checks. Only the time is kept. Nothing checks that later recordings are the same speaker, because Sarvam has no speaker check that we found.

### Opening styles

The clone copies the mood of its recording, and cloning has no emotion setting we can rely on. So each style (warm, neutral, happy, expressive, sad) is its own recording, its own saved voice and its own fixed wording. If the chosen style isn't recorded, another recorded voice speaks with its own wording. Every wording says it is an AI right after the greeting and ends on the same question, because Prism reads the answer to it.

## Folders

```
app.config.json      the product name, in one place
web/                 Next.js app: my screens and the relative's call page
backend/src/missucall/
  core/              rules, state machine, templates (no network)
  sarvam/            cloning, Prism, recap
  api/               FastAPI
  worker/            LiveKit agent
backend/tests/       safety tests and scripted conversations
scripts/             M0 risk test
supabase/            migrations
docs/                this plan
```

Folders appear when their first real code does.

## Three biggest risks

1. **Prism is cautious in Indian languages.** Sarvam reports only about 38% of Indian-language answers reach 0.9 probability. One high threshold would make the app ask again constantly and return `not_sure` for most moods. Plan: a threshold per question, tuned on the scripted conversations. Stop and emergency trigger at a low probability; connecting and sharing need a high one.
2. **Delay and cold starts.** 105B thinks before replying by default: Sarvam measured 8.9 s to first word, against 0.3 s with reasoning off. We turn it off. LiveKit's free plan also stops idle workers, adding 10 to 20 s to the first call, so we start the worker when the link opens, before the button is pressed.
3. **Credits and beta cloning.** New accounts get ₹100. A 10-minute companion call costs roughly ₹15 (estimate), so about six full calls. A public demo needs a top-up and a limit on calls per visitor. Cloning is in beta, which is why M0 comes first.

## Where the docs differ from the brief

| Brief | Docs |
|---|---|
| `sarvamai>=0.1.37` | Cloning needs 0.1.37, but `decisions.create` needs **0.1.43**. Current is 0.1.52. |
| `sarvam-105b` for conversation | Reasoning is on by default and must be set to `"none"`. There is also `sarvam-105b-conversations`, for live dialogue. M1 compares both. |
| `bulbul:v4-flash` | Needs a full persona ID such as `simran_hi_conversation`. With none set, the LiveKit plugin uses an English voice, even for Hindi. |
| Prism yes/no and choice | Yes/no is called `noul`. Thresholds apply to the probability, not the `confidence` field. `criteria` is documented for yes/no too, but had no effect when we tested it, so the definition goes in `instructions`. |
| Clip of 10 to 15 s | Confirmed. Under 5 s is rejected. |
| Hindi opening | Write it in Devanagari and pass `hi-IN`. Romanised Hindi without a language code is rejected. |
| Consent before cloning | Sarvam's consent box is in its dashboard. The API pages I read show no consent field, so our own check is the safeguard. |
| `saaras:v4` | Confirmed. For mixed Hindi and English, the docs recommend `hi-IN` with `mode="codemix"`. |
