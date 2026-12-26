# Plan

Status: M0 to M5, M7 to M12, M16 to M19 and M21 to M23 are online at https://www.elefonto.com, 26 December 2026. M6, M13 to M15, M20 and M24 to M27 are planned for after the hackathon. The order is under "Order". Docs checked the same day.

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
2. Before a normal goodbye, it asks what may be passed on. It also says at the start that it passes things on, so hanging up suddenly still gives a fair recap. "Nothing" means no notes and no mood.
3. After it has left the room, 105B writes short notes and names what was asked to be kept private.
4. Prism checks each note: is it private, did they really say it, what feeling does it show. If someone asked for privacy and we can't tell about what, nothing is shared.
5. The mood reason is made of shared notes, never written by a model. The suggested question is written from shared notes only, and Prism checks that it doesn't invent anything.
6. A note that only repeats an earlier one is dropped. The AI brings up earlier chats, so old news can otherwise look as if it was said again.
7. The next call starts from the saved notes, with how long ago each was said.

This departs from the brief in one way: private items are not stored with a flag. They are not stored at all, so nothing can leak later. The cost is that the AI forgets them too.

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
- **Limits** are in `core/limits.py`: 10 calls a day each and 100 for everyone, 5-minute chats, 4 calls at once. A call counts when it is answered, because that is when the AI starts. The owner has no daily limit.
- **Sample chats** are made up and labelled. The AI can use them, so even a first call shows its memory.

## Hosting

- **One Vercel project** (`vercel.json`) serves the website and the API on one domain, so the cookie works without cross-site rules. It runs in Mumbai.
- **The worker** is a container on LiveKit Cloud in Mumbai. The free plan allows 5 calls at once and stops an idle worker, so the first call after a quiet spell takes longer to start.
- **`HOSTED=1`** is set only there. It gives the worker its own agent name, so a worker on a laptop never answers public calls. It also ignores `LOCAL_OWNER`, and deletes each opening in a cloned voice once it is used.
- **Only `scripts/deploy.sh` deploys**, and only what is committed. Pushing to GitHub doesn't.

## M6: contact sync from a mobile phone (merged into M31)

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
| 1. How it works | Three short screens: you send them a call link, you join, or the AI keeps them company and you get a recap | Asked for |
| 2. What is kept | One screen before anything is typed: what is saved, for how long, how to delete it, adults only | **Added** |
| 3. Your name | Typed, then played back as the call will say it | Asked for; hearing it is **added** |
| 4. Microphone and sound | Says a few words and hears a sound, with help if the browser blocked the microphone | **Added** |
| 5. Your voice | Tick the box, say the consent sentence, then one recording. Skipped: calls open in an AI voice | Asked for |
| 6. Your people | From contacts (M6) or typed in, with relation, age, time zone and consent. Comes with a ready message for asking them | Asked for; the message is **added** |
| 7. A practice call | With the practice person. The user plays both sides | Asked for |
| 8. Ready | Where to find people, recaps and delete. The recap itself shows at the end of the practice call | **Added** |

Why the added steps:

- **What is kept:** people should know before giving a name or a voice, not after.
- **Hearing the name:** a name typed in other letters than the call's language uses can come out wrong.
- **Microphone:** a blocked microphone breaks both the recording and the practice call, and neither says why until late.
- **A message for asking them:** consent has to come from the person, and most users won't know how to explain this app to a parent.
- **Ready:** the recap is the point of the app, so setup should end on one.

### Work

- Mostly new screens around parts that exist: the name, consent, recording, person form, practice call and recap.
- Database: which step they reached, and when they finished or skipped.
- Step 6 works with typing alone, so M7 doesn't depend on M6.
- The practice call and voice count towards the visitor's daily limits.
- Tests: skipping everything still leaves a working app, setup resumes where it stopped, a voice still needs both consents, and a person still needs consent.

## M8: landing page (built)

What someone sees at `/` before they have a space. Anyone with a space still goes straight to Today, and can reach this page from a link.

1. **What it is,** in one line, with "Try it".
2. **How a call goes,** with both endings: you join and the AI leaves, or the AI chats and sends a recap.
3. **What the other person needs:** no app and no account. They open a link you send them. This is the first thing people ask.
4. **See and hear it:** an example recap and an opening in an AI voice, both labelled as made up.
5. **The promises:** it always says it's an AI, it asks for consent, "stop calling me" works, private things stay private, and a mood note uses only their words.
6. **What doesn't work yet,** in plain words.
7. **What each Sarvam model does.** `/how-it-works` moves in here.
8. **Privacy page:** what is kept, for how long, who handles it and how to delete it. M9 needs this too, because Google's sign-in screen links to it.

Also a title, description and picture for when the link is shared. The page must load fast and work without a microphone.

The idea behind the look: a string telephone, which works only when someone pulls it tight. The page is static. `next.config.ts` shows it at `/` when the browser has no `space` cookie.

**Checks:** it reads well on a phone, "Try it" starts setup, someone with a space skips it, and it claims nothing the app can't do.

## M9: sign in to come back (built)

The brief ruled out login. The user has since asked for it, so that people can come back to their space.

- **Optional.** "Try it" still works with no login. After setup, the app offers "Keep my space", because by then there is something worth keeping.
- **Google sign-in through Supabase Auth first.** An email code can follow. Supabase's own email service sends only to the project's team, 2 an hour, so email needs a separate mail provider.
- **Signing in keeps the space they already have.** Its three-day limit goes. Signing in on another device opens the same space.
- **If that device already has a different trial space,** the saved one opens and the trial one expires as usual. Telling them first isn't built.
- **The database stays closed to browsers.** The API checks the sign-in, then sets the same httpOnly cookie as today.
- **Daily limits stay.** The code now treats any space without an end date as the owner's, with no limits. "Owner" must become its own field before any space is kept.
- **Only the sign-in ID goes in our tables,** not the email address. Supabase Auth holds that. Since 26 December the first name goes there too, if they still have the made-up one. The user asked for it.
- **Deleting everything** also deletes the sign-in account and the voice at Sarvam. Deleting a kept space that nobody has used for 90 days was proposed, and isn't built.

**Scoped again on 25 December.** Google only, through Supabase Auth. Vercel hosts it, and its own "Sign in with Vercel" is only for people with Vercel accounts. Email codes wait, because they need a mail provider.

1. An `is_owner` column and an `auth_user_id` column. Limits and expiry stop relying on "no end date".
2. "Continue with Google" on the landing page, at the end of setup, and in Settings.
3. The API exchanges the sign-in for our own cookie. The browser never reads the database.
4. Sign out, and delete everything including the sign-in account.

**Needed from the user:** a Google Cloud sign-in client, with its keys entered in Supabase. Showing the app's name and logo on Google's screen needs a check by Google that may take a few business days. Without it the screen shows the Supabase address.

**Checks:** nobody can open another person's space, a signed-in visitor still has limits, signing out closes the space on that device, and deleting leaves nothing behind.

## M10: more languages (built, 11 languages for calls and screens)

**Calls:** 11 languages work. The language is chosen for each person, and for a practice call just before it. The messages and the page for the person called follow it.

**The user's screens:** the same 11, chosen by the user in setup, on Settings or by "Try it". The landing and privacy pages, and the notes and questions from chats, are in English.

Asked for: English, two more Indian languages and Spanish, on top of Hindi.

| Language | Screens | Calls with Sarvam models |
|---|---|---|
| English | Yes | Yes |
| Bengali, Telugu, Tamil, Marathi, Gujarati, Kannada, Malayalam, Punjabi, Odia | Yes | Yes. Hearing, speaking and cloning all list them |
| **Spanish** | Yes | **No.** Saaras, Bulbul, cloning and 105B don't list it. Only Sarvam's dubbing does, and it can't hold a live call |

- **Two settings:** the user's language for the screens, and each person's language for the call. They can differ.
- **Bengali is the regional language,** chosen by the user, who understands some of it. The AI keeps the same voice speaker in Hindi, English and Bengali. Kannada was dropped because nobody could check it.
- **Every fixed line needs a check by a fluent speaker.** Bengali has none yet, so an independent back-translation stands in, and the app says Bengali is new: the AI disclosure, consent, stop, the 112 line and the goodbye. A model never translates these during a call.
- **Prism is tested in each language** before that language is switched on. A missed "stop calling me" or emergency blocks it.
- English comes first. Judges who don't speak Hindi can then try a call.

### The other eight (built 26 December)

Tamil, Telugu, Kannada, Malayalam, Marathi, Gujarati, Punjabi and Odia, for calls and for screens. Hindi screens too. That makes 11 languages everywhere.

**Why 11 and not 23.** Saaras hears 23 languages, but Bulbul speaks only these 11, and 105B and Prism list the same ones. In the other 12, the AI could listen and not answer.

**Tried on 25 December, eight languages, six made-up replies each:** Prism caught every stop request (0.96 or more) and every emergency (0.97 or more), and stayed under 0.1 on the harmless ones. That is a first look, not the test that switches a language on.

| Part | Work |
|---|---|
| Calls | Openings in five styles, every fixed line, the AI's instructions, recap prompts, stop examples, and the page for the person called |
| Safety | A Prism set for each language, as for Bengali. A language stays off while it misses any stop request or emergency, including ones said in Hindi |
| Screens | Every text in `web/lib/words`, in 9 new languages. Each file loads only when chosen |
| Choosing | A list in setup and on a new Settings page, with each language in its own script. It replaces the two buttons. The landing page's "Try it" keeps it too |
| Checks | Independent back-translation of every safety line, one live call in each language, and every screen at phone width, because Tamil and Malayalam words are long |

- **The AI's voice changes.** The speaker used now exists only in Hindi, English and Bengali. The user should listen to the others.
- **Odia** is `od-IN` in most Sarvam APIs and `or-IN` in live listening.
- **Marked as new** until a fluent speaker has checked them. Nobody has yet.
- **Stay in English:** the landing and privacy pages.
- **Not included:** Spanish, and the 12 languages Bulbul can't speak.

**How it turned out:**

- Prism gets 256 to 261 of 266 made-up replies right in each new language, with no missed stop request or emergency. The usual mistake is the safe one: a story such as "I told him not to keep phoning" counts as "stop calling me".
- A plain Telugu stop once got only 0.42, so the bar for a stop is 0.35 in all eight.
- Sarvam 105B's drafts of the screens had wrong meanings and mixed scripts, so every text was written by hand.
- The safety lines were translated back with Sarvam Translate. That caught unclear wording, not every mistake: it is no fluent speaker.

**Decision for the user:** Spanish calls need another company's models, which breaks the Sarvam-only rule. The plan is Spanish screens at most, after the hackathon.

## M11: the times that really suit them (built)

- **Nothing is assumed.** The time zone must be chosen when adding someone. Until times are set, the app says it doesn't know what suits them. People saved earlier with "Any time" count as not set.
- **What can be set:** usual times (days, from and to), one-off times, and dates to avoid, all on their clock. The user's own time is shown beside it when it differs.
- **9 AM to 8 PM, consent and "stop calling me" still hold** on top of this, and confirming can't get past them.
- **Outside their times** Today doesn't suggest them, except after an emergency or two low calls. Making a call link needs the user to confirm, and the API checks that.
- **A date to avoid wins** over any other time. One-off times that have passed count for nothing.
- **A better time given on a call** is offered on the person's page. The user adds it with one tap, as one hour. After a chat with the AI it may only be a guess, and the page says so.
- The logic is in `core/availability.py`. `people.good_time` is no longer used. Drop the column once nothing live reads it.

## M12: age groups (built)

It used to be only "18 or over" or "under 18", and only decided whether mood was noted.

- **Groups, not birthdays:** under 13, 13 to 17, 18 to 39, 40 to 59, 60 to 74, 75 and over. This keeps less about a person.
- **What changes with the group:** how relaxed or formal the AI is, sentence length, and what it asks about when there is nothing of theirs to go back to. It never mentions or guesses their age.
- **Two switches for each person:** "speak slower" (0.85 of the usual pace, in every voice) and "wait longer" (0.9 s of silence ends a turn instead of 0.5 s, and 2.5 s more in the middle of a sentence instead of 1.2 s). They start switched on at 75 and over, because plenty of people need neither.
- **The voice stays the same.** The AI is one character, so its Bulbul voice doesn't change with age. This departs from the first plan.
- **The cloned voice stays the user's own.** Only its pace may change.
- **Under 18:** no mood and no chat with the AI. If the user can't join, the AI says so and ends the call. The user is asked to get a parent's yes too. India's data protection law (section 9) asks for a parent's consent and bans monitoring children's behaviour. We only ask the user to confirm it; we don't verify it.
- **Crossing 18** in an edit clears the person's consent, because what they agreed to has changed.
- People already saved keep "18 or over" or "Under 18" until the user picks a group.

## M13: try Sarvam Voice Agents (merged into M32)

Sarvam's own platform for calling agents (Samvaad), with phone numbers. A small trial beside the app, not a replacement.

| | LiveKit with Sarvam models (now) | Sarvam Voice Agents |
|---|---|---|
| Two people talk and the AI leaves, in the browser | Yes | Call transfer works on phone calls only |
| Opening in the user's cloned voice | Yes | Cloning is for enterprise customers only |
| Nothing recorded | Yes | Calls are recorded by default, and data is kept for at least a day |
| Prism reads every turn, and code decides every move | Yes | Sarvam's platform runs the conversation. Tools and hooks can call our code |
| Phone numbers | Needs a provider such as Vobiz or Plivo | Rent one: ₹59 for 30 days, after an identity check |
| Price before GST | Each model, about ₹15 for 10 minutes (estimate) | ₹3.50 a minute, plus ₹0.40 a minute for the phone line |

The Sarvam models are largely the same in both. LiveKit carries the sound and holds the room.

**The trial answers:** can the disclosure be a fixed line, can recording be switched off fully, does "stop calling me" reach our database during the call, and how good is it on a real phone line. It uses made-up people and the user's own phone. It decides which route M14 and M15 take.

**Decided on 25 December:** LiveKit stays for the app. LiveKit can ring real phones through a provider such as Vobiz, so phone numbers alone are no reason to switch.

**Checked again on 25 December, in Sarvam's docs.** We haven't built anything on it yet.

- **It can do:** browser calls through a web SDK, a fixed greeting that no model writes, and API calls during a chat. The key can stay on our server behind a proxy.
- **It can't do:** keep nothing (0 days isn't supported for Voice Agents, so 1 day is the shortest), hand over to the user in a browser call, use our own models or Prism inside the call, or use a cloned voice without an enterprise plan.
- Every connected call is recorded by default. The docs name a setting for the joined recording, `enable_stitched_audio`, but not how to turn it off.

**What Sarvam's assistant, Genie, says about the platform.** The user passed this on. We haven't tested it.

- **Voice:** library voices only, with pace and pitch. No cloning. (The docs offer cloning to enterprise customers.)
- **Transfer is one-way.** The AI leaves the call and can't come back. If nobody answers, the caller hears ringing until voicemail or the call ends. So "ring me for 20 seconds, else the AI carries on" can't be built there. This breaks our second ending.
- **The safe pattern:** the agent talks for the whole call and transfers only when the caller clearly asks. It first says what to do if nobody picks up: "hang up and call me back on this number".
- **Later hardening:** a status endpoint, so that it offers a transfer only when someone can answer, and voicemail on the agent's line. The platform handles language detection, so the agent shouldn't try to.
- **Build order:** define the conversation, set languages and voice, write the flow (opening, chat, transfer offer with the retry line, goodbye), set voicemail and silence prompts, then test in the playground before using a real number.

This suits M15, a line they can call, better than M14.

**New direction, 26 December.** The user wants the app to move onto Sarvam's own platform over time: one supplier, one bill, one place for phone numbers, languages and call logs. This is a goal for after the hackathon, not a start. Nothing is built before a go-ahead.

- **First step: M15, a number they can call.** It needs nothing that Voice Agents lacks. Someone calls, hears a fixed line that it is an AI, leaves a message, and says when a call would suit them. It reads out no earlier notes.
- **Second: M14, ringing their real phone.** Voice Agents can dial out, but can't do "you're busy, so the AI carries on". It would need another ending.
- **Stays on LiveKit until Sarvam offers it:** the browser call with two people, the cloned opening, Prism on every turn, live translation, and keeping nothing.
- **Kept apart:** settings and code go in `voice-agents/`, with setup steps and no keys. The main app doesn't depend on it.
- **What has to change at Sarvam first:** calls are recorded by default, and the shortest time they are kept is one day. Until recording can be switched off, only made-up people and the user's own phone, and the README says so.
- **To answer before building:** can `enable_stitched_audio` be switched off by us, and can a "stop calling me" reach our API during the call? A webhook after each call sends the transcript and the caller's number, which is personal data.
- **The two rented numbers** renew every 30 days from the same credits as the app. If the credits run short, a number is lost at once. They belong only in `.env`.

## M14: ring their real phone (merged into M32)

- Needs the phone numbers from M6, a rented number, an identity check and a budget.
- **Route A, preferred for now:** keep our worker, and connect LiveKit to an Indian provider. This keeps the cloned opening, Prism and no recording. Calls must stay inside India's network.
- **Route B:** Sarvam Voice Agents, if M13 goes well.
- The user also gets a call or a notification, so they needn't keep the page open.
- **Law first.** TRAI's rules of 18 September 2026 cover calls started by software or using an artificial voice. Each entity must tell its phone company beforehand, or the calls count as spam. Whether calls to family are covered isn't clear, so ask the provider before the first call.
- Consent, stop, calling hours and their own times (M11) apply as they do now.

## M15: a number they can call (online for the owner, the rest merged into M32)

The current design and the comparison with LiveKit are in [phone-line.md](phone-line.md). Where the points below differ, that file is right.

- They dial one number from any phone and the AI answers. This suits older relatives, who then need no link.
- The app knows them by their number (M6). An unknown caller hears that it's an AI, and nothing about the user.
- Caller numbers can be faked, so the AI never reads out earlier notes on an incoming call.
- The user is asked to join, as on outgoing calls. A "stop calling me" said here counts too.

## M16: two languages, one family (built 26 December)

They speak Bengali, and the user reads and hears Hindi or English.

**Settings.** There is one language for the user, the one their screens are in, chosen in setup or Settings. Recaps follow it too, so there is no second "language I understand" to set. Each person has a language for calls. When the two differ, the app offers to translate live, with a switch on the person's page. It is off at first, because many people read English screens and still talk Hindi at home.

**Part 1: everything written (built).** Recaps, messages, mood reasons, suggested questions and "call me at seven" arrive in the user's language. The notes are kept in English, and translated after the privacy checks, so a translation can never bring back something private. Sarvam 105B translates them, because it knows from the relation how to speak about someone. Sarvam Translate does what the person said themselves. Prism and plain code check every line, and one that fails stays in English.

**Part 2: the live call (built).** When the user joins, the AI stays as an interpreter instead of leaving.

- Each side hears the other's real voice, lower, then the translation in the AI's voice. Both also see it as text.
- **The cloned voice is never used for this.** It speaks only the opening and approved messages.
- **It changes a promise.** Today the AI leaves when the user joins and hears nothing more. With translation on it has to listen. Both people are told in a fixed line, the page shows the elephant for the whole call, and nothing said is saved, summed up or scored for mood. Either of them can send the interpreter away.
- "Stop calling me" and emergencies still count. In an emergency it says the 112 line and leaves the two people connected.
- With the same language on both sides, nothing changes: the AI leaves.
- Off for under 18.

**Measured on 26 December:** 105B translates a sentence in about 0.2 s, against 0.6 s for Sarvam Translate, which steps in when 105B fails. In test calls the translation was heard 1.5 to 1.9 s after the sentence ended. **Cost:** about ₹4 a minute (estimate), because both sides are heard, translated and spoken.

**Risks:** the echo of the interpreter being translated again, two people talking at once, and guesses about gender. In the test, Sarvam gave a speaker of unknown gender the feminine form in Hindi.

**Checks:** a live call between two synthetic people in different languages, a stop request and an emergency during translation, proof that nothing from it reaches the database, and that a same-language call still loses the AI.

## M17: a calendar of who to call, filled by voice (built)

Asked for on 26 December. Today picks one person for now. The calendar shows the days ahead, and the user can add to it by talking.

**The calendar.** A tab, "Calendar", with a strip of days that begins at today, and the whole month one tap away, from last month to a year ahead. It was a list of days at first; the user asked for months to swipe through, then for a strip with a card for each person. Marks show which days have something, because names don't fit in a cell on a phone. Tapping a day shows who to call and why. Days on which they talked are shaded, for the last month. It has three kinds of entry, and only the first is stored as new data:

- **Reminders** the user made: a person, a date, a time, an optional note ("ask about the knee") and an optional repeat (every day, every week).
- **Times they asked for** on a call ("call me at seven").
- **Suggestions**, worked out from how often the user wants to talk and the times that suit the person (M11). They look different, and one tap turns one into a reminder.

**Adding one by voice.** The user holds a button and says "remind me to call Mammi on Sunday evening".

- It uses **Sarvam Dictate**, `POST /v2/dictate`, for clips of up to 30 seconds. It returns finished text, and with `output_rules` it also fills in a form as JSON.
- We send the names of the user's people as its `vocabulary`, and today's date and their time zone in the rules, so that "Sunday" becomes a date.
- **Nothing is saved from speech alone.** The app shows what it understood in the form, and the user presses Save. Plain code checks the person, the date and the time. A name that matches nobody, or two people, is asked about.
- The form also works without voice.

**Rules that carry over.** A reminder never calls anyone by itself. It opens the usual screen, so consent, the 9 AM to 8 PM limit and "stop calling me" still decide. Someone who asked for calls to stop drops out of the calendar. The recording isn't kept. Dictation costs money, so it goes through `allow()` with a daily limit.

**How the user is reminded.** In two steps:

1. The entry shows on Today and in the calendar, and "Add to my calendar" gives a file that the phone's own calendar can open and ring for. This needs no permission.
2. Later, notifications from the website. On an iPhone they work only once the site is on the Home Screen. Writing straight into Google Calendar needs one more Google permission after M9, and Google may have to review the app first (to be checked).

**Work:** a `reminders` table, deleted with the person and the space; `core/reminders.py` for the days ahead; `sarvam/dictate.py`; the page and form in 11 languages; the privacy page.

**Check first:** how well Dictate gets days and times in Hindi, Tamil and Bengali, on a made-up set of sentences. 105B got spoken times wrong in M16. Sarvam's page uses a pre-release SDK for Dictate, so we would call it over plain HTTPS.

**Tests:** a stopped person never appears, a reminder can't skip a calling rule, nothing is saved before the user confirms, and an unknown name is never guessed.

## M18: "This month", something to remember (built)

**One thing to remember.** After a call, the user can say one thing they want to keep, for 30 seconds at most. Sarvam Dictate writes it down, with the names of their people as its `vocabulary`. They can edit it, and nothing is saved until they press Save. The recording isn't kept. If `degraded` isn't null, the text is only the raw transcript, and the screen says so.

**The page.** "This month" shows, for each person, the days they talked and up to three moments: lines the user saved, and notes from the AI's chats that they may already see. Fewer than two moments: no page.

**A job for Token Factory.** An open model on Sarvam's Token Factory (DeepSeek V4.1 Flash) chooses the moments and writes the title.

- **It chooses by number.** It gets a numbered list and returns up to three numbers and a title of six words at most. The page shows the lines exactly as they were saved, so the model can't invent a memory.
- **Only the title is its own writing.** Prism checks it against the chosen lines. If that fails, the title is "This month with Mammi", and plain code picks the newest three.
- **It sees only what the user already sees.** Never a transcript, a private subject, a mood or an `avoid` note. A test holds this.
- **Why here:** it is a new job, so nothing that works today depends on it, and the page still works when the model doesn't answer. Writing the recap question with it would cost more than 105B and show nothing new.
- **It changes a claim.** "No other AI models run in the app" becomes "Every model runs on Sarvam. An open model on Sarvam's Token Factory picks the moments for This month, from lines you can already see." The README, the landing page and the rule in `CLAUDE.md` change with it.
- `reasoning_effort="none"` on every request, because hidden reasoning is billed.

**As built:** the page covers the last 31 days, so it isn't empty on the first of a month. It opens from the calendar, below the days ahead. Someone's kept lines are also on their own page, where they can be deleted.

**Later:** a card for the other person, sharing, saving it as a picture, listening to it.

**Never on the page:** mood, private things, `avoid` notes, emergencies, a "stop calling me", missed calls, or a count that could make someone feel guilty.

## M19: a letter from home, with Document AI (built)

The user photographs a handwritten letter, a note or a family recipe. It becomes text they can keep as a moment in "This month" (M18), next to the person who wrote it.

**How it works**

1. The user takes or picks one photo. The browser makes it smaller and turns it into a JPEG, because iPhones save HEIC.
2. The API sends it to Document AI Parse: `POST /doc-ai/v1/job/parse` with `language`, `content_type="handwritten"` (or `mixed`) and `output_format="md"`. It is a job: we ask for its status until it is done, then fetch a ZIP with the text. The screen shows that it is reading.
3. The text appears beside the photo for correcting. **Nothing is saved until the user presses Save.**
4. The photo is never saved by the app.

**Rules**

- One page at a time, behind `allow()` with a daily limit. Parse costs ₹0.50 a page.
- The screen says before the photo: no medical, bank or identity papers. Prism checks the text, and the app refuses to keep one that looks like it.
- A letter is somebody else's words. It is shown only to the user, and the AI never brings it up on a call in this version.
- Deleting the person or the space deletes the text.

**What Sarvam keeps.** Its page on data retention says that everything is kept with no end date until the owner of the workspace sets a period, and that Document AI has no setting of its own yet, only the one for the whole workspace. So that has to be set first, and `/privacy` has to say what is true.

**As built:** the text comes from `get_results`, so there is no ZIP to open. Jobs take about 1.5 s. A letter is a longer row in `moments` (4,000 characters), and "This month" shows it as one line that opens. Since 26 December the user can let the AI bring up one kept thing at a time: for a letter, only a short note they approve. One of Sarvam's pages says 45 days for Document AI, so the app only says "for a time". Real handwriting still has to be tried.

**Check first:** ten made-up handwritten pages in Hindi, Bengali, Tamil and English, and how long a job takes. If handwriting comes out badly, the feature says "printed or clearly written" or stays off.

**Tests:** nothing is saved before Save, a refused paper is not kept, the photo is not kept, and deleting removes the text.

## M20: apps for Android and iPhone (Android rings, the rest merged into M31)

Asked for on 26 December. Not before the deadline.

**Recommendation: one cross-platform app, made with React Native and Expo.** Not two native apps, and not the website in a wrapper.

The reason to have an app is that **their phone can ring**. Today they have to tap a link. On an iPhone that needs Apple's CallKit and a special kind of push message, and on Android its Telecom library.

| Way | For | Against |
|---|---|---|
| **React Native with Expo** | One codebase for both. LiveKit has a React Native SDK. A community module, `expo-callkit-telecom`, covers ringing on both and works with LiveKit's. The rules, texts and API stay as they are | The screens are built again. The ringing module is young and made by one author, so test it first |
| Two native apps (Swift and Kotlin) | Most control over ringing | Everything twice, for a team of one |
| The website in a wrapper (Capacitor) | Fastest, reuses the screens | We found no ready plugin for ringing. Apple refuses apps that are only a repackaged website (guideline 4.2) |

**In this order:**

1. **The website on the Home Screen,** with notifications. Needs no store. On an iPhone, notifications work only after it is added there.
2. **A trial of ringing** on one iPhone and one Android phone: locked, in another app, and in silent mode. If this fails, stop.
3. **The app for the person who is called.** It only rings, connects and has "stop calling me". This is where an app helps most.
4. The user's screens in the same app.

**Rules that carry over.** Consent, 9 AM to 8 PM and "stop calling me" are decided on our server before a phone rings. The app must not ring for anything else. The opening still says that it is an AI.

**What the stores ask for**

- Both need a developer account, which costs money, so ask first. Check the price then.
- **Apple:** an app with Google sign-in must also offer a login that protects privacy, such as Sign in with Apple (4.8). It needs a privacy policy with a way to delete data (5.1.1), so the privacy page needs its contact address first. Every such push must show as a call at once.
- **Google Play:** a personal account made after 13 November 2023 needs a closed test with at least 12 testers for 14 days in a row before the app can go public.

**Goes with:** M6 (contacts, to invite people) and M14 (phone calls, for people without the app).

Sources, read on 26 December: Apple's App Review Guidelines, Google Play's testing requirements, and LiveKit's community forum. What the ringing module can do is its author's word, not tested by us.

## M21: call setup that survives Sarvam's limits (built)

At most 3 speech requests at a time in each call. Only the opening and the safety lines are waited for, and a refused line is asked for again. See `worker/clips.py`.

## M22: "Same time next week?" (built)

After a real talk, one press makes it weekly, at a time that suits them, with a file for the phone's calendar.

## M23: the thread, and one question (built)

- **The thread:** one bead for each day the user and that person really talked. Chats with the AI never add one, and no bead is ever taken away for a missed day. A tap shows the date and what the user kept that day. Small charms at 5, 10 and 25.
- **The question:** before a call, one light question from a fixed list, with separate ones for family and friends. The user can guess or skip. After the call: "I got it" or "They surprised me", and the answer can be kept.
- Nothing about health, money or people who have died. No points, ranks, streaks or guilt.

## M24: check how numbers sound (merged into M33)

`scripts/eval_spoken_numbers.py`: in each of the 11 languages, the AI's own voice and pace speak 5 made-up sentences with a time, date or amount. Saaras writes them down, `core/numbers.py` compares, and the mismatches are saved to listen to. About 110 short Sarvam requests, so ask first, and never during live calls.

## M25: the "Miss you" page (merged into M31, maybe not needed)

A simple page the other person can keep. One large button opens WhatsApp with a short message in their language and the app's link. They choose who gets it and press send. No login, nothing stored, and no names in the web address.

## M26: a memory card (built with M27, not online)

One line the user picks becomes an image for the phone's share menu, with a preview first. It reminds the user to share only what the other person would be happy with.

## M27: family together: messages in your voice, circles, the week plan (first version online, second not yet)

**Built on 26 December. The first version of the week plan is online, the second is not yet.**
- **Messages** work as below, off until `OWN_VOICE_MESSAGES=1`. They arrive by a link, not yet in the phone app, and go to one person, not to a circle. No sound is kept: it is made again each time, at most 5 times for each message.
- **Family and Friends** with the plan in plain code, under Calendar. The People tab keeps its name.
- **The whole plan in the calendar** (second version). "Use this plan" makes reminders of the user's own calls, as before, and shows the others' calls on their day in a lighter style.
- **The agent has a new job** (second version). It was first made to improve our plan. It works, but a search on our own computer found no better plan than ours for 3 of 4 families, and in the fourth the agent only matched it. Now it does what code can't: it understands a change in the user's own words, such as "Kavya is travelling till Thursday". Code still makes every plan. It stays off (`PLAN_AGENT_ID` isn't set) until the new version is at Sarvam and has been tried.
  - Known from the first version: a turn takes about 6 s and costs about ₹0.20. Sarvam answers a tool result with a stream, and adds about 9,000 tokens of its own to every step.
  - Sarvam attaches Web Search and four file skills to a new agent, whatever its settings say. `scripts/plan_agent.py make` takes them away and deploys nothing while one is left. The settings also refuse every tool but ours.
  - The first test of the new job (27 December, 34 sentences) gave no change at all: 31 questions and 3 times no answer. Nothing unsafe came back. Since then every field of its answer has a value, "none" in place of null, it says first what it understood, and the instructions have examples. Then `scripts/plan_agent.py compare` tried the same 34 sentences three ways: with a little thinking first 34 were right (7.5 s in the middle, 14.4 s at most), without thinking 19, and without `try_changes` or thinking 27, with days and people it had guessed. So it thinks first. These sentences were used to fix it, so only the other 31 say how good it is: 29 were right (8.1 s in the middle), all 27 everyday ones among them. In one with three wishes it mixed up who takes over from whom, and one got no answer within 25 s, which changes nothing. Code now refuses calls that would go to someone who has no time then.
  - It is a **Cowork** agent (Managed Agents): made through that API, it is listed in the user's account under Cowork > Agents.
- **Club is left out.** It needs its own list of questions, written and checked in 11 languages by someone fluent.

Three parts. Messages in the user's voice come first, because they need no circle. Then circles with the week plan, as described below. The memory card (M26) goes with them.

### Messages in your own voice

Asked for on 26 December, as part of this milestone.

1. The user types or speaks a short message to one person, or later to a circle.
2. If the other person's language is different, the app translates it and shows it back in the user's language too.
3. The user hears it in their cloned voice and presses **Send**. Changing one word means hearing it again.
4. It arrives in the app or by a link. A fixed line comes first, in the AI's voice: this is a message from the user, spoken by an AI copy of their voice.
5. They answer by talking. The user reads the answer in their own language. The answer's sound is not kept.

**Rules, each with a test**

- The voice says exactly what was approved, and nothing is sent without that press. Nothing is written or suggested by a model.
- The fixed line can't be skipped or reworded.
- Only to people who agreed to calls. A stop blocks messages too. Their quiet hours hold.
- Only the user's own voice, with the consent that is already needed. Deleting the voice also deletes every message made with it.
- An answer is checked for a stop and an emergency, like anything said to the AI.
- A daily limit, because each message costs speech.

### Circles and the week plan


Asked for on 26 December, then checked against Sarvam's pages and our code.

**Why.** In many families everyone calls the parents on Sunday and nobody on Wednesday. The app knows when each person likes to be called and when the user last talked to them. A plan for one week shares the calls out. The aim is more real calls, not more time in the app.

**What the user sees**

1. They add up to 5 adults who also make calls: a first name and when they are usually free. These need no account, and we contact none of them.
2. "Plan our week" shows up to 7 calls: the day, the time, who calls whom, and one thing to ask.
3. "Change something" marks what changed. They choose "Use this plan" or "Keep the old one".
4. The user's own calls become ordinary reminders. A reminder still never calls anyone.
5. "Send to the family" opens the phone's share menu with the plan as text. We send nothing ourselves.

**Three kinds of circle,** with the same screens and checks. Family first and finished, then Friends (new pairs each week), then Club (away from training and match times). Someone in two circles is counted once.

**In this order, each with a go-ahead**

1. **The plan in plain code.** Family only, opened from the Calendar. It needs no agent and is useful alone.
2. **The agent,** which suggests and changes plans. Code checks every line.
3. **The Circles tab** in place of People, with Friends and Club.

### Checked with Sarvam's pages (26 December)

| Question | Answer |
|---|---|
| JSON in a fixed shape? | Yes. One retry, then the turn fails with `schema_mismatch`, and we use our own plan |
| "Change something" in the same conversation? | Yes, a session remembers. It runs one turn at a time |
| A new package? | The first version used plain HTTP. The second uses Sarvam's own `sarvam-managed-agents`, loaded only when it is needed |
| Which model? | Set `sarvam-105b`. The default is an open DeepSeek model, which our rules allow only for "This month" |
| No web access and no tools? | **Must be set.** A new agent has every built-in tool on, web search included |
| Can we delete a session? | Yes, but **not one made with an end user ID**: that fails with `404`. So we don't use end user IDs. Our server knows whose session it is |
| How long does Sarvam keep it? | Not stated for Managed Agents. The data policy has no line for it, and without a workspace period data has no end date. So we delete each session when the plan is used, dropped or a day old, and test that it has also left the session log |
| What does it cost? | No price is given for Managed Agents. The model costs ₹10 for a million tokens in and ₹25 out, so a plan should cost far less than ₹1. Measure it |

### Changed from the first idea, and why

- **Code makes the plan first, the agent improves it.** The rules are exact, so code can always follow them. Sarvam itself advises a plain model call when one reply is enough. The agent earns its place by understanding changes in the user's own words, and by calling one function of ours, `try_changes`, to correct itself before it answers. It has no other tool.
- **Each caller needs a time zone.** Without it, "free after 7" means nothing for someone in Dubai.
- **Good times can be unknown.** Empty means the user hasn't said, never "any time". Such a call gets a day and "ask them what time suits", not an invented time.
- **Kept lines stay out of the first version.** They are only for the user, and the switch they have is for the AI, not for sending to the family. Questions come from our fixed list.
- **"Ask about her tulsi" can't be a question.** It isn't on the list, and it shows someone's gender. Club needs a new list, checked in 11 languages.
- **Changes by buttons first, and they stay.** In free text a name can be misspelt, or belong to someone we don't know. Names in the circle are found by their sound, in any script, and become labels. If a word could be two people, the user is asked and nothing is sent. A name that isn't in the circle can't be known, so it does reach the agent: the box and `/privacy` say so.
- **"My people" has no limit of 8,** because a space holds 20 people. It is the whole list. Other circles hold up to 8.
- **Renaming the tab touches more than the tab:** 11 languages, old links, the texts now being checked, and the film if the tab shows in it. So it comes last.

### Rules, each with a test

- The agent gets the user's sentence with labels such as P1 and C2 in place of names, the days, who calls whom, and the changes so far. Never a name from the circle, the circle's name, a number, a recap, a mood, a private or `avoid` note, a letter or a kept line. Nobody under 18.
- Code drops a line with an unknown person, someone who said stop, no recorded yes, a time outside 9 AM to 8 PM or their good times, a date to avoid, a caller who isn't free, or a second call to someone that day.
- Bad JSON, a timeout or no answer changes nothing, and the user has the buttons.
- A circle's name is shown as typed and never spoken, translated or sent to a model.
- Deleting a circle never deletes people, consent, calls or a stop.
- We don't know when two other people last talked, and never guess. Never show who called least. No scores or guilt.
- Plans and changes go through `allow()`, with a daily limit for each visitor and for everyone.
- `/privacy` says that callers' first names and free times are kept, and what Sarvam gets.

**Before the agent is switched on:** `scripts/plan_agent.py try` with 65 made-up sentences, 5 in each language and 10 difficult ones. Tune on one half and report the other. At least 9 of 10 are right or lead to a fair question, and no unsafe change gets through.

**Not in it:** shared accounts, invitations, group calls, or contacting anyone in a circle. A connector (MCP server) for Cowork comes later at best: it would open family data to other agents, and needs its own sign-in and consent.

Sources: Sarvam's pages on [structured outputs](https://docs.sarvam.ai/managed-agents/features/structured-outputs.md), [sessions](https://docs.sarvam.ai/managed-agents/features/sessions-and-history.md), [end users](https://docs.sarvam.ai/managed-agents/features/end-users.md), [built-in tools](https://docs.sarvam.ai/managed-agents/features/built-in-tools.md), [models](https://docs.sarvam.ai/managed-agents/features/models.md) and [data kept](https://docs.sarvam.ai/api/platform/data-retention.md).

## M28: only my people reach the AI (merged into M32)

Asked for on 26 December. Step 2 is built in M32, switched off.

**Why.** The user may get 100 calls a day. With forwarding on, every one they miss goes to the AI. Only family and others saved in the app should.

**What it costs without a filter.** Sarvam bills each answered call in whole minutes: ₹3.50, plus ₹0.20 for each 30 seconds on its phone line. So a stranger who hangs up after 5 seconds costs ₹3.70 before GST. A hundred a day is ₹370, about ₹11,000 a month.

**What can't be done**
- Jio's page describes forwarding for the whole number, not for chosen callers. We found no operator in India that forwards by caller.
- Sarvam's "known callers" list doesn't keep others out. It only helps the agent recognise someone.
- Our server is asked who is calling only once Sarvam has the call, so refusing there may not save the first minute.

**Four steps, each useful alone**

1. **Phone settings, no code.** Forward only "when busy". Switch off "when unanswered" and "when unreachable". Then a call reaches the AI when the user declines it, and a stranger's call just rings out. **Test** that the user's operator treats a declined call as busy. Strangers then cost nothing, as long as the user lets their calls ring out or silences them, and doesn't decline. Keep call waiting on, so that a second call rings and isn't sent on as busy. With the phone off nobody reaches the AI. The user has set this; the test is still to come.
   **Blocked calls may still get through.** The user's phone blocks many spam calls by itself. Pages from operators in the US say that a blocked call goes on to voicemail, which is the same path as "when busy". So each one could reach the AI and cost ₹3.70. Not tested on the user's phone. Today shows how many came. If there are many, turn forwarding off and give family the AI's number to ring directly: it costs nothing for strangers, who don't know the number. Blocking spam at the operator, before it reaches the phone, may also help.
2. **"Only my people", a switch in Settings.** Our server already looks up the number. For one that isn't saved it answers with a new mode: one fixed sentence that this line is for saved contacts and that 112 is the number for an emergency, then the AI hangs up. Nothing is written down, saved, shown on Today or notified. It stops the clutter, not the ₹3.70.
3. **Refuse before answering, so that strangers cost nothing.** Needs our own phone provider in front of Sarvam. Plivo's pages say that a rejected call isn't billed. That means a new number, identity papers and a new monthly cost, so only if step 1 isn't enough. **Test** that the call can then be handed to Sarvam with the caller's number.
4. **The Android app on the user's own phone.** Android lets one chosen app screen calls. In a "busy" mode it could decline saved people at once, so that they reach the AI, and leave other calls alone. **Test** whether a call that an app declines is forwarded at all: Android's pages don't say.

**Recommended:** step 1 now, then step 2. Steps 3 and 4 only if the bill shows a need.

**Rules, each with a test**
- "Saved" means someone in the app with a phone number. Someone who said "stop calling me" can still ring and leave a message.
- The AI still says first that it is an AI and that the call is recorded. Sarvam keeps the recording for a day even when we save nothing.
- If the lookup fails or is too slow, the caller can leave a message, as now. Family must never be turned away by our mistake.
- A hidden number, or family on someone else's phone, counts as a stranger. The switch says so. It is off until the user turns it on.
- We keep only a count of refused calls for the day, no numbers.

**Before it goes online:** ring from a saved phone, an unsaved one and a hidden number. Check what each heard, what was saved and what Sarvam billed.

Sources: Sarvam on [pricing](https://docs.sarvam.ai/voice-agents/pricing.md), [incoming calls](https://docs.sarvam.ai/voice-agents/deploy/inbounds.md) and [start-of-call lookups](https://docs.sarvam.ai/voice-agents/build/on-start-on-end-hooks.md), [Jio on forwarding](https://www.jio.com/help/faq/mobile/services/hd-voice/what-is-call-forwarding-service), [Plivo on calls](https://www.plivo.com/docs/voice/api/calls.md), [Android on screening calls](https://developer.android.com/develop/connectivity/telecom/dialer-app/screen-calls).

## M29: the important thing first (merged into M31; built, not online)

Asked for on 26 December. Built for all six screens. The film shows them since 27 December.

**Why.** Each feature added a block to a screen, so the screens grew long and what matters slid down. On a person's page the newest recap now comes after their times, number, app link, mood, kept things and stories.

**One rule for every screen:** the first thing you see answers "what do I need to know or do now?". There is one main button. Everything else is one line that opens with a tap. Nothing is removed, and nothing is more than two taps away.

| Screen | First | Then, one line each | Moves away |
|---|---|---|---|
| **Today** | An emergency, if there is one. Then who rang, one line for each person. Then the one person to call, with the button | Today's reminders | Calls from other numbers become one line, "3 other calls". The notification offer and "Finish setup" go below the button |
| **A person** | Name, when you last talked, **Call**, and the newest recap: how they seemed, what to tell you, what to ask | The thread, their good times, what you kept, older chats | Phone number, app link, language, details, consent and delete go to one page, "Kamla's settings" |
| **Calendar** | The days, and who to call on the chosen one | Good days to come, at most three | One **Add** button, by voice or by hand. "A letter from home" and "This month" become one line each |
| **People** | Anyone who needs you, then those you haven't talked to for longest | | |
| **Ring** | Who, and one button | The voice style and the question to ask | After the call: the recap first, then "Same time next week?" and "Keep this" |
| **Settings** | Language, notifications, your account | My voice | Call languages move to each person. "How it works", privacy and setup go under Help |

**Rules**
- An emergency is always first, open and in red. "Asked us to stop" and "hasn't agreed yet" are never folded away.
- A mood is never shown without its reason, and never on Today.
- Fold with the browser's own `details`, so that it works with a keyboard and a screen reader. Targets stay at least 48 px high.
- No new colours, no counts that push, no words about missed days.
- As few new texts as possible, because each one is written by hand in 11 languages.

**In this order, each with before and after pictures and a go-ahead:** Today, a person, Calendar, Ring, Settings and People. Today and a person's page bring most of the gain.

**Done when,** on a 360 × 740 phone in all 11 languages, the main button of each screen can be seen without scrolling, unless an emergency or a missing consent comes first. Someone who has never seen the app can say within 5 seconds what Today asks of them.

**Watch out:** the film shows these screens. If they change, it has to be made again, which costs a few Sarvam calls. The landing page isn't touched.

**When:** with step 1 of M31, because the Android app will show the same screens.

## M30: someone needs help, first (steps 1 and 2 built, not online)

Asked for on 26 December, to come before other work. Steps 1 and 2 are built and not online. Step 3 comes with M31.

**As built.** During a phone call the agent says "call 112" and then calls `POST /api/line/help`, which alerts once for each call. The check after the call sends the alert only if none reached the user. The agent at Sarvam still has to be given this tool: `voice-agents/README.md` has the steps. The notification opens `/help`. On a link call the AI says the 112 line to its end and leaves, and the line stays open for 5 minutes. Only then does the button appear. If they have gone, or rang from an ordinary phone, the screen says to ring them, that a busy line may mean they are talking to 112, and when to call 112 oneself. It never rings anyone by itself, not even their app: that would get in the way of their own call to 112.

**Before this.** The AI says to call 112 and ends the chat. The user gets a notification at once if they switched it on. Three gaps:

- When someone rings the phone number, the alert goes out only after that call has ended.
- A notification makes one sound. It is easy to miss.
- Nothing connects the two. The user has to find the person and ring them.

**The plan, in this order**

1. **Alert during a phone call.** Sarvam's agents can call an HTTPS address in the middle of a call. The AI says "call 112" first, then tells our server, which sends the alert. Our own check after the call stays, in case the AI missed it, and doesn't alert twice.
2. **One press to be together.** The notification opens a screen with one button. After a link or app call, the room stays open for a few minutes, and the button joins it if they are still there. If not, it rings their app. For someone who rang from an ordinary phone, it says to ring them back from the user's own contacts, because we keep only the last four digits.
3. **The user's own Android phone rings,** like a call, also when locked. Needs the user signed in there (M31, step 1).

**Rules, each with a test**

- 112 always comes first. Nothing waits for the alert, and nothing suggests that help is on its way.
- Whoever is in trouble must be able to hang up and dial 112. We never ring them within the first two minutes unless the user presses the button.
- The alert says who, and that they may need help. Never what was said.
- It rings through the user's own quiet hours, unless they switched that off.
- Not a medical or rescue service. The app says so where this is switched on.

**To test:** whether the agent calls the address every time, in several languages, and how long it takes. A few text chats at Sarvam. **Watch out:** handing the call over to the user's phone is possible at Sarvam, but their phone forwards calls to the AI when busy, so the call could come straight back.

## M31: one app, both ways (planned; the Android app's part is built, not online)

Asked for on 26 December. In `mobile/`: the website's screens inside the app, sign-in through the phone's browser, rings from another account and for help, and the contact picker. None of it has run on a phone, and it needs the server's part. It replaces today's split, where one person rings from the website and the other is only rung.

**The idea.** Everyone has the same app and their own account. Anyone can ring anyone they are connected with. The website and the Android app show the same screens. The link is a way back for someone who doesn't want an account or to share a number.

**A call, from then on**

1. Press Call in the app. Their phone rings. They answer, and the two talk. No AI is in it.
2. If they don't answer, are busy or have quiet hours, the AI offers to take a message or to chat. It says first that it is an AI.
3. The one who was rung gets the recap. Each person's recaps, notes, moods and kept things stay their own: the other never sees them.

The AI opening the call in the user's cloned voice stays, for relatives who have no account.

**Built, not online (26 December), on the server and the website:** steps 1 to 5: sign-in for the app, own hours, connecting two accounts, ringing each other, the AI's message when nobody answers, and the user's own phones ringing for a call or for help. Accounts are for people of 18 or over. The iPhone app isn't built.

**In this order, each useful alone**

1. **Sign up and sign in on Android, with all the screens.** The Android app shows our website inside it, and keeps its own code for what a website can't do: ringing, contacts, notifications. So both are always the same, in all 11 languages, and nothing is written twice. Needs one new package, `react-native-webview`. Google refuses its sign-in page inside such a view, so sign-in opens in the phone's browser and comes back with a code that works once.
2. **Their own hours instead of 9 to 8.** At setup everyone chooses when their phone may ring, any hours, for each day. 9 AM to 8 PM is only what the form suggests. Outside them the phone stays silent and the AI takes the message. People without an account can't tell us, so 9 to 8 stays for ringing them.
3. **Connect two accounts.** An invite, opened and accepted, connects both ways. Accepting is the consent, and either can end it at any time, for good. This is the largest change: people are now rows inside one user's space, and consent, stops, times, recaps and moods all hang on that.
4. **Ring each other directly,** as above.
5. **Invite from contacts.** The user ticks people in the phone's own picker, and the app receives only those. The invite goes out from their own WhatsApp or SMS: we send nothing. Android 17 has such a picker. Google asks new apps to use it for inviting people, and not to read all contacts. Older phones: one person at a time, or the picker in Chrome (M6).
6. **The iPhone app.** Needs Apple's paid account. Until then the website on the Home Screen.

**Rules that stay:** consent before any ring, "stop calling me" for good, the spoken AI disclosure whenever the AI speaks, no mood or chat for anyone under 18, a cloned voice only of oneself. **New tests:** nobody sees the other's notes, an ended connection ends both ways, quiet hours hold on the server, an invite works once.

**Changes a rule in `CLAUDE.md`** (9 AM to 8 PM). It stays as it is until step 2 is built, and the landing and privacy pages then need the same change.

**To decide:** from what age someone may have their own account. Suggested: 18 for now. Younger people are still reached as today.

## M32: a phone number for everyone (built, switched off, not online)

**Built on 26 December, on our server and the screens.** The agent at Sarvam doesn't have it, and no call was made. All of it is off without its own settings. Setup: [shared-line.md](../voice-agents/shared-line.md) and [ring-out.md](../voice-agents/ring-out.md).

- One shared number, "Only my people" (M28, step 2) and the AI ringing an ordinary phone on a press (M14, route B).
- Not built: a number for each user, M28's steps 3 and 4, and forwarding a call to the user.

Asked for on 26 December: every new user gets the same as the owner has. What it costs them is decided later, with a paid plan.

| Way | How it works | Cost |
|---|---|---|
| **One shared number** (first) | The AI sees who is calling and finds whose list they are on. On two lists, it asks who the call is for | Calls only |
| A number each (later, with a paid plan) | As the owner's works today. Strangers can leave a message too | ₹59 for 30 days each, and calls |

Calls cost ₹3.50 for each started minute and ₹0.20 for each 30 seconds on Sarvam's line, before GST.

**With one shared number**

- The greeting names who gets the message before anyone speaks, so nobody leaves one with the wrong person.
- A caller who is on no list is told so, and nothing is kept. That call is still billed.
- Forwarding works for saved people only.
- A daily limit for each account and for all together, from the first day. After it, the AI says to try tomorrow.

**First to settle:** Sarvam keeps recordings of phone calls for at least a day, and we can't switch that off. Until it can be, only made-up callers and the owner's phones may use the number, so it can't open to everyone. Ask Sarvam.

**Needs:** a yes to the cost, and Sarvam's answer. It doesn't depend on M31.

## M33: trust and quality (built, not online)

New on 26 December. It gathers what no other milestone covers. Built on 26 December: steps 1, 2 and 4, the second try and the test sets of step 3, and the script of step 7. **Not done:** no recap was scored, so "95% clean" is not shown, and the prompts are unchanged. Steps 5 and 6 need people: `docs/checks-with-people.md` is the list to follow.

**What the numbers say.** Counted on 26 December, without samples and without reading anything said. The live data is small and mostly our own tests, so it shows a direction, not a result. The ranges are 95% intervals.

| Measure | Result | Range |
|---|---|---|
| Calls from the app in which the two really talked | 4 of 14 | 12 to 55% |
| Calls from the app that ended in a chat with the AI | 8 of 14 | 33 to 79% |
| Spaces that finished setup | 7 of 11 | 35 to 85% |
| Prism reads a made-up reply correctly | 96 to 98%, 11 languages | 93 to 99% |
| Recaps with nothing wrong | 48 to 51 of 57 | 73 to 95% |
| Harmless news held back beside a secret, eight newest languages | 8 of 32 | 13 to 42% |

So understanding a reply is good, and the recap is the weakest part we measure. The aim is real talks, and most calls so far ended with the AI.

**The work, in this order**

1. **A measure of success:** the share of calls in which two people really talked, seen only by the owner, as counts. Every later change is judged by it.
2. **Alerts when something breaks:** a failed call, recap or notification tells the owner, as a count and a kind of error, never words. Today nobody would know.
3. **Better recaps:** 95% clean on conversations that were not used for tuning, and test sets for the eight languages that have none. If a recap breaks off, try once more.
4. **A stop always counts:** in one sentence with an emergency (lost today on calls from the app), and after a person is deleted and added again. That needs their number.
5. **Fluent speakers** check the calls and screens, language by language. None has, except for calls in Hindi and English.
6. **Real voices:** older people, noise, speakerphone, strong accents. With people who agreed, and nothing kept. So far everything was measured with made-up voices in quiet.
7. **How numbers sound** (M24).

**Costs Sarvam credits:** steps 3, 6 and 7. Ask before each.

## Order

**Before the deadline (29 December):**

1. Share button for the call link, and wording that doesn't suggest a phone will ring. **Built.**
2. M11, real times. It corrects a wrong assumption. **Built.**
3. M8, landing page. **Built.**
4. M10, English. **Built.**
5. M10, Bengali. **Built,** and marked as new until a fluent speaker has checked it.
6. 28 December: demo video, final checks and submission text. No new features after this.

**Asked for on 25 December, in this order, one at a time with a go-ahead between them:**

1. M10, the other eight languages, the language list and the Settings page. **Built.**
2. M16 part 1, recaps in the user's language.
3. M16 part 2, live translation.
4. M9, Google sign-in.

**Agreed on 26 December, for the 26th and 27th, one at a time:**

1. Times and numbers in live translation. **Built.**
2. M9, Google sign-in. **Built.**
3. M17 and M18 together: the calendar with reminders by voice, and "This month", on one page. **Built.**
4. M19, a letter from home, with Document AI. **Built.**
5. If there is time: try `sarvam-105b-conversations` for the AI's side of the chat, and switch only if it scores at least as well.

Whatever isn't finished and checked by the end of 27 December stays off for the submission.

**Added on 26 December:** M21, M22 and M23, put online together.

**All open work, merged on 26 December into five milestones.** The order goes by impact and by what depends on what, not by date.

| Order | Milestone | Also holds |
|---|---|---|
| 1 | **M30** Someone needs help, first | |
| 2 | **M33** Trust and quality | M24 |
| 3 | **M31** One app, both ways | M29 decluttering, M6 contacts, the rest of M20, M25 |
| 4 | **M27** Family together | Messages in the user's voice, circles, the week plan, M26 |
| 5 | **M32** The phone line for everyone | The rest of M15, M28, M13, M14 |

M33 can run beside the others. The iPhone app comes last in M31, and ringing ordinary phones last in M32.

**How the parts were ranked.** Each got 1 to 5 for new things people can do, for quality and safety, and for how many users it helps. The scores are a judgment, not a measurement. Impact is the mean of the first two, times the third. To see how much the scores matter, the ranking was repeated 20,000 times, each score moved by up to 1 and the weights between 30 and 70%.

| Part | Milestone | Impact, of 100 | Effort, 1 to 5 | Place in 8 of 10 runs |
|---|---|---|---|---|
| The Android app with every screen, sign-up, decluttered | M31 | 90 | 4 | 1 to 3 |
| Two accounts connect and ring each other | M31 | 90 | 5 | 1 to 3 |
| Help first | M30 | 64 | 2 | 2 to 7 |
| Checks with fluent speakers and real voices | M33 | 60 | 2 | 3 to 8 |
| Own calling hours | M31 | 60 | 2 | 3 to 8 |
| Messages in the user's own voice | M27 | 56 | 3 | 3 to 9 |
| Better recaps | M33 | 50 | 2 | 4 to 10 |
| Error alerts and a success measure | M33 | 50 | 2 | 4 to 10 |
| A phone number for everyone | M32 | 42 | 4 | 5 to 12 |
| Invites from contacts | M31 | 40 | 2 | 6 to 12 |
| Circles and the week plan | M27 | 36 | 4 | 7 to 13 |
| The iPhone app | M31 | 28 | 4 | 10 to 14 |
| The AI rings ordinary phones | M32 | 24 | 5 | 11 to 15 |
| Only my people reach the AI | M32 | 20 | 2 | 12 to 15 |
| Memory card, "Miss you" page | M27, M31 | 18 | 1 | 12 to 15 |

Only the first two places are clear. Places 3 to 8 are too close to call.

## How a real person is reached

Today the user sends the call link themselves, and the person opens it in a browser. The link works for an hour. Nothing makes their phone ring.

| Option | What it takes | Drawback |
|---|---|---|
| Share the link by WhatsApp or SMS from the phone's own share menu | A button (built) | They still have to tap it |
| Notifications from the website | The person sets it up once. An iPhone needs the site on its Home Screen | Hard for older relatives |
| A real phone call (M14) | A paid number from Sarvam or a provider such as Plivo, and keeping Indian calls inside India. LiveKit's own numbers are US only | Costs money, and phone sound is harder to understand |

## Later

Only with a go-ahead, in this order:

1. Family messages are now part of M27.
2. Sarvam Translate is now M16.

## Folders

```
app.config.json      the product name, in one place
web/                 Next.js app: my screens and the relative's call page
backend/src/elefonto/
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
