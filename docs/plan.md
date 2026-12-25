# Plan

Status: M0 to M5 and M7 built, 25 December 2026, and online at https://missucall.vercel.app. M6 is planned, not started. Docs checked the same day.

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
6. A note that only repeats an earlier one is dropped. Meera brings up earlier chats, so old news can otherwise look as if it was said again.
7. The next call starts from the saved notes, with how long ago each was said.

This departs from the brief in one way: private items are not stored with a flag. They are not stored at all, so nothing can leak later. The cost is that Meera forgets them too.

## The app around the call (M4)

- **Today** suggests one person at most. The order is: an emergency in the last day, low on the last two calls, a better time they gave, a chat with the companion that the user hasn't followed up, then overdue. Once the two have talked, earlier calls no longer count.
- **People** holds details, consent and past recaps. The user can't set what belongs to the person: consent needs a ticked box and is refused after a stop, and a mood note the person refused stays off.
- **My voice** needs a ticked box and a spoken consent sentence, which Saaras writes down and Prism checks. Only the time is kept. Nothing checks that later recordings are the same speaker, because Sarvam has no speaker check that we found.

### Opening styles

The clone copies the mood of its recording, and cloning has no emotion setting we can rely on. So each style (warm, neutral, happy, expressive, sad) is its own recording, its own saved voice and its own fixed wording. If the chosen style isn't recorded, another recorded voice speaks with its own wording. Every wording says it is an AI right after the greeting and ends on the same question, because Prism reads the answer to it.

## Visitors (M5)

- **A space per browser.** "Try it" sets an httpOnly cookie holding a random key. The database stores only its hash. Without the cookie the API shows nothing, so someone who opens a call link sees no recaps.
- **The owner** is whoever runs it locally (`LOCAL_OWNER=1`, set by `scripts/dev.sh`), or whoever opens the public site with `OWNER_CODE`.
- **Spaces last three days.** They are cleared when a new visitor arrives and by a daily timer, with cloned voices deleted at Sarvam first.
- **Limits** are in `core/limits.py`: 5 calls a day each and 30 for everyone, 5-minute chats, 4 calls at once. A call counts when it is answered, because that is when the AI starts. The owner has no daily limit.
- **Sample chats** are made up and labelled. Meera can use them, so even a first call shows her memory.

## Hosting

- **One Vercel project** (`vercel.json`) serves the website and the API on one domain, so the cookie works without cross-site rules. It runs in Mumbai.
- **The worker** is a container on LiveKit Cloud in Mumbai. The free plan allows 5 calls at once and stops an idle worker, so the first call after a quiet spell takes longer to start.
- **`HOSTED=1`** is set only there. It gives the worker its own agent name, so a worker on a laptop never answers public calls. It also ignores `LOCAL_OWNER`, and deletes each opening in a cloned voice once it is used.
- **Only `scripts/deploy.sh` deploys**, and only what is committed. Pushing to GitHub doesn't.

## M6: contact sync from a mobile phone (planned)

**Goal:** pick people from the phone's contacts instead of typing them in.

- **Only the people chosen.** The app never receives the whole address book. It asks for names and phone numbers, nothing else.
- **Importing is not consent.** An imported person starts with no consent, and the existing rule blocks every call until it is recorded. Relation, age and time zone still have to be filled in: contacts don't hold them, and a wrong guess about age would switch on mood notes for a child.
- **"Stop calling me" stays with the number.** A stop also saves a keyed hash of the phone number, never the number itself. The key stays on the server, because phone numbers are easy to guess from a plain hash. Deleting the person keeps the hash, so adding the same number again starts them as stopped.

### What phones support (checked 25 December 2026)

| Phone | Picker in the browser | What we do |
|---|---|---|
| Android, Chrome 80 or later | Yes: [`navigator.contacts.select()`](https://developer.chrome.com/docs/capabilities/web-apis/contact-picker). Several people at once, and there is no "select all". | Use the picker |
| Android, Samsung Internet | Versions 14 to 21 offered it, but it [failed on opening](https://github.com/mdn/browser-compat-data/blob/main/api/ContactsManager.json). Later versions removed it. | Contact file |
| Android, Firefox | No | Contact file |
| iPhone, any browser | Off by default. Safari has it only as an experimental setting. | Contact file |
| Computer | No | Contact file |

The picker needs HTTPS and a tap, and must be asked for every time. It drops labels such as "mobile", so someone with several numbers needs a choice. It is still an experimental standard: check for it when the page runs, and offer the file if it fails.

### Fallback: a contact file (.vcf)

1. On iPhone: Contacts, Lists, touch and hold a list, [Export](https://support.apple.com/guide/iphone/export-contacts-iph075ddebf2/ios), and keep only name and phone. The page shows these steps.
2. The browser reads the file. **It is never uploaded**, because it may hold the whole address book.
3. The names appear with nothing ticked. Only the ticked people's names and numbers are sent.
4. Typing someone in always works too.

### Work

- Database: the phone number on `people`, and a table of stopped number hashes for each space.
- Numbers are put in one standard form first, so that `098…` and `+91 98…` match.
- Tests: an import never sets consent, a stop survives delete and re-add, unticked people are never sent, numbers match across formats, broken files are refused.
- Needs an Android phone and an iPhone to test, and HTTPS, so it is easier once the link is live.

### Limits

- Someone added without a number still loses their stop when deleted.
- The stop holds within one space. Making it hold for everyone would let any visitor block a stranger's number. Deleting the whole space removes it.
- Nothing dials the number. Calls still open from a link until the phone line exists.

## M7: first-time setup (built)

Shown the first time someone opens their space. It uses the private space from M5, with no login. Every step can be skipped, and progress is saved, so Today can offer "Finish setting up" until it is done. The steps are also reachable later from People and My voice.

| Step | What happens | Asked for or added |
|---|---|---|
| 1. How it works | Three short screens: it rings them, you join or Meera keeps them company, you get a recap | Asked for |
| 2. What is kept | One screen before anything is typed: what is saved, for how long, how to delete it, adults only | **Added** |
| 3. Your name | Typed, then played back as the call will say it | Asked for; hearing it is **added** |
| 4. Microphone and sound | Says a few words and hears a sound, with help if the browser blocked the microphone | **Added** |
| 5. Your voice | Tick the box, say the consent sentence, then one recording. Skipped: calls open in an AI voice | Asked for |
| 6. Your people | From contacts (M6) or typed in, with relation, age, time zone and consent. Comes with a ready message for asking them | Asked for; the message is **added** |
| 7. A practice call | With the practice person. The user plays both sides | Asked for |
| 8. Ready | Where to find people, recaps and delete. The recap itself shows at the end of the practice call | **Added** |

Why the added steps:

- **What is kept:** people should know before giving a name or a voice, not after.
- **Hearing the name:** the call speaks Hindi, so a name typed in English letters can come out wrong.
- **Microphone:** a blocked microphone breaks both the recording and the practice call, and neither says why until late.
- **A message for asking them:** consent has to come from the person, and most users won't know how to explain this app to a parent.
- **Ready:** the recap is the point of the app, so setup should end on one.

### Work

- Mostly new screens around parts that exist: the name, consent, recording, person form, practice call and recap.
- Database: which step they reached, and when they finished or skipped.
- Step 6 works with typing alone, so M7 doesn't depend on M6.
- The practice call and voice count towards the visitor's daily limits.
- Tests: skipping everything still leaves a working app, setup resumes where it stopped, a voice still needs both consents, and a person still needs consent.

## Later

After M7, and only with a go-ahead, in this order:

1. **Family messages:** the user approves a message, it plays in their cloned voice, and the person replies by talking.
2. **A phone line,** so that calls ring a real phone. It needs a paid number.
3. **Sarvam Translate,** for people who speak different languages.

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
