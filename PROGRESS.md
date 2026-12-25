# Progress

**Now:** M0 to M5, M7, M8, M10 (English and Bengali), M11 and M12 are online at https://missucall.vercel.app. 28 December is for the demo video, final checks and submission text. Anything new needs a go-ahead.

**Planned, not started** (see `docs/plan.md`, with the order): M6 contacts, M9 sign-in, M10 more languages, M13 a trial of Sarvam Voice Agents, M14 outgoing phone calls, M15 incoming phone calls. Family messages and Sarvam Translate are under "Later".

## 25 December
- Repo, web app, Python package and Supabase config set up. Vercel project created, with nothing deployed.
- LiveKit approved as the call transport. The repo stays private for now.
- **M0 done.** Voice cloning is enabled on the account. Sarvam's latest TTS model is enabled too.
- **M1 done.** A browser call opens in the cloned voice, then the companion chats in Hindi. Tried by the user and approved.
- Supabase project `missucall` created in Mumbai and linked.
- **M2 built.** `/ring` starts a call and shows a 25-second join prompt. If the user joins, the AI says one line and leaves the room. If not, the companion takes over, and the user can still join late.
- Prism reads every turn for stop requests and emergencies, including words spoken over the AI, during its goodbye, or just before hanging up.
- **After trying M2:** the companion handles interruptions, listening sounds and pauses better. It remembers everything said in the call and stays out of recipes and advice. The handover line is shorter.
- **M3 built.** Jumbo starts a later call from something it was told before. After a chat, `/ring` shows a recap: mood with its reason, messages, what they shared, what to ask next and a good time to call.
- Stop requests, consent, calling hours, better times and the date you last talked now live in the database.
- **M3 tried by the user and approved.**
- **M4 built.** Today suggests one person and why. People holds details, consent and past recaps. My voice records consent and a voice for each opening style, plays the opening, and deletes voices here and at Sarvam. The opening style can be chosen per person or just before a call.
- **M4 tried by the user and approved.** They have recorded only the warm voice so far.
- **M5 built, not deployed.** Each visitor gets a private space with labelled sample chats, deleted after three days with any voice they cloned. Daily limits cover calls, cloning and listening. "How it works" shows which Sarvam model does what.
- **Bug found while checking M5, and fixed:** from the second call on, the recap could list old news as new, because Jumbo had mentioned it.
- **Online.** Website and API on Vercel, worker on LiveKit Cloud in Mumbai. Both endings of a call were run on the public link, and the worker's logs held no words from the calls.
- Vercel deployed the website by itself on a push, shortly before the go-ahead. That is now off: only `scripts/deploy.sh` deploys.
- **M7 built.** Setup opens by itself in a new space: how it works, what is kept, name, sound check, voice, people, a practice call, ready. Every step can be skipped, and Today offers a way back.
- **Bug found while checking M7, and fixed:** if someone hung up before saying anything to Jumbo, the page said "Writing your recap…" for a minute.
- **M7 is online,** and the user has tried the app on their phone.
- The relation is now a dropdown, with wife, husband, daughter, son and more.
- **Sharing the call link.** For a real person the main button opens the phone's share menu, or WhatsApp where there is none, with a short Hindi message. The app no longer suggests that a phone will ring by itself.
- **M11 is online.** Each person has usual times, one-off times and dates to avoid, on their own clock. Today respects them, and calling outside them asks first. The time zone is no longer assumed.
- **M8 is online.** Anyone without a space sees the landing page at `/`, with an example opening and recap that are labelled as made up. `/privacy` says what is kept. The privacy page still needs a contact address.
- **M10, calls in three languages.** Each person has a language for their calls: Hindi, English or Bengali. The messages to send and the page they open follow it, and a practice call can be tried in any of the three.
- **M10, the user's screens in Bengali.** The user picks English or Bengali for setup, Today, People, My voice and calling. The landing and privacy pages stay in English, and so do the notes Jumbo's chats leave. No fluent speaker has checked the Bengali yet, and the app says so.
- **New logo and tagline,** by the user: an elephant whose trunk is the U. The AI is now called Jumbo, after it.
- **M12 is online.** Six age groups change how Jumbo talks, with a switch each for speaking slower and waiting longer. Under 18 it never chats, and a parent has to agree too.
- **Landing page redrawn around the logo.** Jumbo holds up the string between the two cups, and ducks out when it pulls tight. It is online, and an under-18 call and a Bengali one were run on the public link.
- **Bug found on the public link, and fixed:** a status update that hung could leave the person listening to silence instead of the opening, or of the line that says to call 112. The AI now gives up on the update after 3 seconds and speaks.
- **The repo is public,** and all visitors together can now make 100 calls a day instead of 30. LiveKit's free plan allows 1,000 minutes of AI calls a month and then refuses calls, so watch it during judging.
- The made-up practice person is now called Mammi (मम्मी, মাম্মি) and is the user's mother. With this name Prism reads two Bengali "wrong number" replies less well: one counts as "stop calling me", the other as unclear.

## Measured with synthetic callers in a quiet setting
- 20 live scenarios run in Hindi and 9 each in English and Bengali (`scripts/live_calls.py`), including two calls in a row where the second uses the first. All pass, except that the recap sometimes leaves out a harmless note when something else was private (2 of 4 tries at one scenario).
- Replies take about 1.5 s as heard. The recap is ready 1 to 2 s after a call, or about 7 s after hanging up suddenly.
- Prism gets 149 of 153 made-up replies right, with no missed stop request or emergency.
- In English it gets 232 of 238 and in Bengali 282 of 293, with no missed stop request or emergency in either, including ones said in Hindi.
- Recaps: 48 to 51 of 57 made-up conversations came out clean in different runs, and nothing private got through. In the lower runs Sarvam refused some requests. The misses were a dropped note, or a note meant only for Jumbo shown to the user.
- These sets were also used to tune the wording and thresholds, so expect lower on real speech.
- When someone cuts in, it stops after about 1 s. The AI is gone from the room about 5 s after the user joins.

## Known gaps
- Not tried yet with real people, noisy rooms or strong accents. Neither the 10-minute limit nor the visitors' 5-minute one has been run live.
- A roundabout request such as "why tell anyone how I seem?" does not turn off the mood note. A direct one does. The user can also turn it off on the person's page.
- If someone says fewer than 12 words, the recap keeps only direct messages, because the model makes up news from less.
- A private thing is not saved, so Jumbo forgets it too.
- When someone keeps one worry private, the recap sometimes holds back a harmless one too.
- Jumbo sometimes asks about a relative nobody mentioned (15 to 17 of 18 made-up chats were clean).
- Told a painful secret, Jumbo keeps it but sometimes asks a caring question about it before moving on.
- If the call breaks off while the recap is being written, there is no second try.
- An emergency shows on `/ring` and on Today. If neither is open, nobody is alerted.
- There is no login. A space belongs to one browser's cookie, so clearing cookies loses it. The owner gets in with a private code.
- One person can open several spaces. The limits shared by all visitors still hold, but one person could use them up for the day.
- The daily clean-up works when called, but hasn't been seen running on its schedule yet.
- A real person's phone doesn't ring. The user has to send them the call link, which works for an hour, and keep the page open to join.
- Calls work in Hindi, English and Bengali, but no fluent speaker has checked the Bengali lines. In our tests "someone else keeps phoning me" is sometimes taken for "stop calling me" in Bengali, which blocks later calls.
- Deleting a real person and adding them again also clears their "stop calling me". Nothing identifies them until there is a phone number (planned in M6).
- Nothing checks that a new recording is the user's own voice. They only tick a box and say so.
- Sarvam limits requests per minute. Several calls at once can slow the checks down.
