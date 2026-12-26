# Progress

**Now:** M0 to M5, M7 to M12, M16 to M19, M21 to M23, M29, and the web and server parts of M27, M30, M31 and M33 are online at https://missucall.vercel.app and https://www.elefonto.com, with the film on the landing page. Building stops at the end of 27 December. 28 December is for the demo video, final checks and submission text.

**Working, for the user's own phone only:** M15, a number that Jumbo answers, and M20 on Android.

**Built but not in use:** messages in your own voice, the week plan's agent, and the phone line for everyone (M32) are switched off. The new Android app (0.2.0) is built and can be installed. The user tried it on 26 December and was satisfied; which steps of the list in `mobile/README.md` were covered isn't written down.

## 27 December
- **https://www.elefonto.com shows the same app.** `elefonto.com` leads there, and Supabase accepts both for signing in with Google. A space is kept per address, unless the user signs in. Not proven: a real sign-in there. The phone line, notifications and the Android app still use missucall.vercel.app.
- **Week plan, second version: online since 27 December, with its agent off.** No change to the database. Seen on both addresses as a new visitor, through the API only: a group can be made, and a change in one's own words is refused as off.
  - `PLAN_AGENT_ID` was added to Vercel's settings on 27 December, after the version before. This one was deployed with `-e PLAN_AGENT_ID=`, which keeps the agent off. The next plain `scripts/deploy.sh web` switches it on.
  - "Use this plan" fills the calendar: your calls as reminders, the others' turns in a lighter style. It opens on the first planned day and says what was added.
  - "Change something" also takes a sentence, typed or spoken. The agent in Sarvam's Cowork turns it into changes, and code makes the plan. It is off without `PLAN_AGENT_ID`: then only the buttons show.
  - Checked: 2,053 backend tests and 81 web tests pass. In a real browser at 360×740 in all 11 languages, on a made-up database and with a stand-in for the agent: a plan, a change, each question, using it, and the calendar.
  - Bugs found while checking, and fixed: "I" and "my" were taken for a relative in Bengali, Kannada, Malayalam and Gujarati, so "I can't on Saturday" became "Mammi can't". One caller could get two calls at the same time. The calendar suggested calling someone on a day when another person had that turn. Sarvam's package made our server start half as slowly again, even with the agent off.
  - Not proven: the agent in the live app. At Sarvam it has its new job since 27 December, without Web Search and the file skills. On 34 made-up sentences it was tuned on it got all right, and on 31 others 29: one mix-up of who calls for whom, which code now refuses, and one time without an answer. A sentence takes it about 8 seconds. No fluent speaker has read the new texts, or the test sentences outside Hindi and English. Not tried on a real phone, with a screen reader, or with a real microphone.

## 26 December
- **A greeting on Today, and who is signed in on Settings. Online since 26 December,** together with the reviewed texts in ten Indian languages, also in the call worker. The new emergency lines there, with 112 said digit by digit, have not been listened to, and no call has gone through this version yet. The phone app needs a new build for its own new texts. Jumbo waves and says hello by name when the app is opened, and petals fall after signing in. Never beside an emergency, and still for people who asked for less motion. After a Google sign-in the first name replaces the made-up one, but never a name they typed. The sign-in text and the privacy page say so. Checked in a browser at 360 px in all 11 languages with a made-up API. Seen on the live site as a new visitor. Not proven: the name from a real Google account, and the phone app. No fluent speaker has read the new texts.
- **M30, steps 1 and 2, are online for calls in the app.** The alert goes out during a phone call, and one press joins someone who is still on the line. Not proven:
  - The agent at Sarvam has the tool since 26 December (version 5, on the number). In text chats it called it in 2 of 2 emergencies, after "call 112", and once each. On one real call from a phone the alert was sent about 17 seconds before the call ended, and only once: the call's ID is the same during and after it. Not tried by voice in other languages.
  - The live call worker can now ring an Android phone for help (`FCM_SERVICE_ACCOUNT`). It hasn't rung one yet.
  - The open line was tested with a stand-in for the room, not in a real call between two browsers.
  - The new texts in ten Indian languages need a fluent reader.
- **M33 is online:** the owner's page of counts, alerts when something breaks, a second try at a recap, a stop that can't be lost, and recap conversations in eight more languages. Not proven:
  - No recap or spoken number was scored, because that costs credits. `scripts/eval_spoken_numbers.py` ran only with pretend answers.
  - No alert to the owner has reached a real browser.
- **M27 is online, in part:** messages in your own voice (switched off), a week plan for family and friends, and the memory card. Not proven:
  - The voice has not spoken a message, and the planning agent works at Sarvam since 26 December but found no better plan than our own code, so it stays off. It has a new job since 27 December, see above.
  - Not tried: a real iPhone or Android phone, its share menu, or Safari's rule about sound.
- **M31, the server and web part, is online.** Two accounts connect and ring each other, with own hours, and the user's own phones ring for a call or for help. Not proven:
  - Jumbo's message mode has not been heard or scored in any language.
  - No push for `direct` or `help` has reached a phone.
- **All five together: online since the evening of 26 December,** with the database changes, the website, the API and the call worker. Seen on the live site as a new visitor: setup, every tab and a person's page. No real call has gone through the new version yet.
  - Two made-up accounts in two browsers, on a local database and the real LiveKit: invite, accept, ring, talk, decline, end. Both heard each other, and neither could open the other's pages. An open page rang after 7 to 8 seconds.
  - All migrations ran on a local database, with 76 checks of who may see and do what. The version online before them could still read every table afterwards.
  - 12 screens and 10 states in 11 languages at 360×740. An emergency, a possible stop and a missing consent are always in view.
  - Sarvam read 20 of 20 made-up sentences right as an emergency, a stop, both or neither (Hindi, English, Tamil, Bengali). A small set, so no proof of how often it is right.
  - Found and fixed: Today asked for calls from other numbers even for people without a number, because a check wasn't awaited. Such a mistake now fails a test.
  - No fluent speaker has read the new texts in ten languages.
- **Notifications in the user's browser are online.** Switched on in Settings, or from a small offer on Today that never comes back after "Not now". They tell the user at once when someone rang, may need help, chatted with Jumbo, or named a better time. Only the name shows, never what was said. No new package, and our own code does the encryption, checked against the example in the standard (RFC 8291).
  - Checked: real notifications through Google to Chrome on a Mac, in five languages, with a throwaway key. The screens fit a 360 px phone in all 11 languages. Not tried: a real Android phone, and an iPhone, where the site must first be added to the Home Screen.
  - The table is live, and the API and the worker have the same key. The user's test from the live site arrived.
  - Bug found on the way, and fixed: after a phone call, a database error while reading earlier notes came before the check for an emergency. That check now comes first.
  - Not built: a "missed call" notice in the Android app for the person being called. It needs a new build of the app, and probably a new package.
- **M31, the Android app's part, can be installed since 26 December (0.2.0, a private link from Expo).** The build compiles, the changed Kotlin too. Not confirmed step by step: sign-in, push and `/api/direct` in the app; declining from the notification with the app closed doesn't tell the server. See `mobile/README.md`.
- **M29, decluttering, is online.** Seen only with made-up data in desktop Chrome at 360×740; no person has tried it, on a phone or with a screen reader. The film and `scripts/video/record.py` still expect the old screens.
- **Three fixes for the phone line, online.** They came from the first calls by a real person on the list.
  - Two of three calls were treated as a stranger's. Our server on Vercel took more than 5 seconds to wake up, because it installed the voice worker's packages each time. They are out of it now: 409 MB became 38 MB. Right after the deploy it answered in 0.12 s. A wake-up after a long quiet spell hasn't been measured.
  - Today said nothing about calls from people on the list. It now shows "They rang you" with the notes.
  - Jumbo talked too much, repeated messages, asked when to call back, and went on after "okay, bye". Its instructions and greeting are much shorter. In text chats at Sarvam it now hangs up after a goodbye, and still answers an emergency with 112 first. It went online as version 3 of the agent. Not yet tried in a spoken call.
  - **Online since 26 December: a safer stop.** "Stop calling me" on the phone line no longer blocks someone for good, because it is read only after the call and nobody can ask them. Our calls pause, their message is still passed on, and the user is asked to check with them. A red button makes it final. A yes given after that call wins, so a call that arrives hours late can't undo it. Jumbo now says that the app won't call again unless they tell the user that it may (version 4 of the agent, tried in one text chat). Checked with tests, on a local database and at phone width in 11 languages, not with a real call.
- The texts in ten Indian languages are in a spreadsheet for fluent speakers to check. It isn't in git.
- **M10 is online.** Calls and the user's screens work in 11 languages, chosen in setup, on the new Settings page or by "Try it". New languages are marked as new.
- On the public link, a call that joined (Gujarati), a stop request (Odia) and an emergency (Tamil) all worked.
- **Bug found while checking, and fixed:** Chrome has no Odia dates and showed English ones.
- **M16 part 1 is online.** A Tamil call read in Hindi worked on the public link. Notes, the mood reason, the suggested question and "call me at seven" are shown in the language of the user's screens, whatever language the call was in. Each line is checked, and one that fails stays as it was. Translations are kept with the call and deleted with it.
- **M16 part 2 is online: live translation.** A translated Bengali call worked on the public link. It is off until the user switches it on for a person. The AI then stays when they join, tells both of them that it does, and says to each what the other said. In test calls (Bengali and English) the translation was heard 1.5 to 1.9 s after a sentence ended. Nothing from it is kept. A stop, an emergency or a button sends the AI away, and the two stay connected.
- **Bugs found while checking, and fixed:** after someone sent the AI away, it could stay on the call for 10 seconds or more, because a connection to Sarvam was slow to close. Now it stops listening at once and is gone in about 2 seconds. An emergency line also had to wait for the introduction to end; now it cuts in.
- **M17 and M18 are online.** The calendar shows the user's reminders, times people asked for, and good days to talk. A reminder can be said aloud: Sarvam Dictate fills in the form, and nothing is saved before the user presses Save. After a call the user can keep one thing to remember. "This month" shows up to three of those lines for each person, chosen by DeepSeek on Sarvam's Token Factory.
- Spoken reminders (`scripts/eval_dictate.py`, 23 made-up sentences, 11 languages, an AI voice in quiet): 21 and 22 right in two runs. The misses were a name misheard, which the app then asks about, and a note that repeated the command. The rules were tuned on these sentences.
- Titles of "This month": 32 of 33 true ones passed Prism's check in 11 languages, and all 22 wrong ones were caught. The bar was set on these same titles. Without a title that passes, the page says "This month with Mammi".
- On the live site a spoken reminder, a kept moment, "This month" and two calls (one joined, one busy) all worked.
- Checked in a real browser on a local database: speaking, saving, changing, a talk settling a reminder, the calendar file, deleting, and keeping a moment after a real call.
- **Bug found while checking, and fixed:** a reminder moved to today after you had already talked today would have disappeared.
- **Spoken times in live translation: fixed and online.** In 48 made-up sentences with a time, date or amount in words, 105B got 6 wrong and Sarvam Translate 10. Now they are put into digits first, and numbers, weekdays and meaning are checked after. In 200 made-up sentences (ten languages, both ways with English) 199 came out right, none wrong, and one was asked for again. The checks take about 0.07 s, so a translation takes about 0.2 s. Late in the run Sarvam's limits made 105B stop answering, and Sarvam Translate stepped in after 1.5 s. The set was also used to tune the checks. Saaras sometimes mishears a time, which no check here can notice.
- **M9 is online: sign in with Google to keep a space.** It is optional. Signing in keeps the space they have, without the three-day limit, and opens it on other devices. Daily limits stay. Signing out closes it in that browser only. "Delete everything" also deletes the sign-in at Supabase. Checked in a real browser with a stand-in for Google. The user has since signed in on the live site with a real account.
- Our return address is now on Supabase's list. Its Site URL still ends in a stray dot, which does no harm while that address matches.
- **M19 is online: a letter from home.** On a person's page the user photographs a letter or a recipe. Document AI reads it, the user corrects the text beside the photo, and only that text is saved. It can appear in "This month".
- Ten made-up letters in Hindi, Bengali, Tamil and English were read almost without a mistake, in about 1.5 s each. They were drawn with handwriting fonts, tilted, on lined paper. The user has since tried the camera and a real letter, and both work.
- The user asked why the language had to be chosen first. It doesn't: in 18 made-up letters (all 11 languages, and one mixing Hindi and English) the text came out the same without it, so that step is gone. Take a photo and Choose from your photos are now two buttons. What was kept is one line each, opened by a tap.
- **Jumbo may bring this up.** Each kept thing has a switch, off by default. For a letter, 105B drafts a short note, and Jumbo gets only what the user approves. Not shown for anyone under 18.
  - In test chats in four languages, Jumbo brought it up in 12 of 12 without notes from earlier calls and 11 of 12 with them. Once, in Tamil, it said "my notebook" while quoting the user. When they said they don't know the user, the prompt alone still let it out in 2 of 9, so code now takes the notes away. Prism caught all 44 made-up ways of saying so, in 11 languages. In 4 of 66 other replies, such as "I don't know the groom", it takes them away for nothing.
  - Two full calls in Hindi pass (`brings_up`, `stranger`). On the live site `stranger` passed, and `brings_up` 1 of 2 times: in the other call Jumbo talked only about earlier chats. Jumbo now tells each kept thing once: Prism noticed it in 33 of 33 made-up checks in 11 languages, and in a second local call it stayed out. `remembers` failed 2 of 3 times, because the recap left out a harmless note next to a secret, as noted above. The recap code is unchanged.
- On the live site a made-up letter was read and kept, and a prescription, a blank page and a file that isn't a photo were refused.
- **The calendar is a tab now, redesigned from a picture the user sent.** A strip of days begins at Today and moves a week at a time. Tapping the month opens all of it, from last month to a year ahead. Each person for that day has a card with Call and "We talked today". Good days still to come are cards to slide through. A dot is a reminder, a ring is a good day to talk, and a shaded day is one on which you talked. My voice moved into Settings.
- **"Letter from home" has its own card now**, in the calendar and on each person's page. The user couldn't find it: it was one grey link far down a person's page.
- **Bugs found while checking, and fixed:** Chrome has no Punjabi dates and wrote "M12 27, Sun" on every screen with a date. Turning the phone sideways could move the calendar to another month.
- Medical, bank and identity papers: Prism refused 12 of 12 made-up ones and kept 12 of 12 letters, including ones that mention a doctor or a bank (`scripts/eval_letter.py`).
- Sarvam's two pages disagree on how long Document AI keeps a photo: 45 days, or with no end date until the workspace owner sets a period. The app says that Sarvam may keep it for a time.
- The user tried calls in Punjabi, Tamil, Kannada and Hindi. They were good. The inconsistencies they first noticed came from the tool they used to transcribe the calls, not from the app.
- M20 planned: apps for Android and iPhone, as one cross-platform app.
- **A film for "How it works" is online.** 95 seconds: the idea, setup at speed, then two real practice calls in Hindi with English text, and the recap. Stock voices and made-up names. The file is in git (`web/public/how-it-works.mp4`), and `scripts/video` makes it again.
- **Bug found while checking, and fixed:** two backend tests talked to the live database. They changed nothing there. Now no test can reach a real service.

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
- **M8 is online.** Anyone without a space sees the landing page at `/`, with an example opening and recap that are labelled as made up. `/privacy` says what is kept. The privacy page gets a contact address once there is a domain.
- **M10, calls in three languages.** Each person has a language for their calls: Hindi, English or Bengali. The messages to send and the page they open follow it, and a practice call can be tried in any of the three.
- **M10, the user's screens in Bengali.** The user picks English or Bengali for setup, Today, People, My voice and calling. The landing and privacy pages stay in English, and so do the notes Jumbo's chats leave. No fluent speaker has checked the Bengali yet, and the app says so.
- **New logo and tagline,** by the user: an elephant whose trunk is the U. The AI is now called Jumbo, after it.
- **M12 is online.** Six age groups change how Jumbo talks, with a switch each for speaking slower and waiting longer. Under 18 it never chats, and a parent has to agree too.
- **Landing page redrawn around the logo.** Jumbo holds up the string between the two cups, and ducks out when it pulls tight. It is online, and an under-18 call and a Bengali one were run on the public link.
- **Landing page to play with, 26 December. It is online.** Six phone screens long, not fourteen. Jumbo says hello in 11 languages and jumps when pressed. A pretend call, with the example opening as its only sound, replaces five sections of text. Cards show letters, the calendar, translation, stories and "This month", which the old page hardly named. The long lists open with a tap.
- **Steadier call setup, 26 December.** Sarvam allows 150 speech requests a minute for the whole account, and a first call needs about 21. They used to go out at once, and one refusal stopped the call. Now at most 3 go at a time, only the opening and the safety lines are waited for, and a refused line is asked for again. Measured once each: a first call waited 1.53 s before joining and had all its lines after about 7 s, and a call with saved lines waits 0.00 s. The old way wasn't timed, but it had to wait for the longest line, 1.25 to 1.49 s. Two calls at once still send up to 6 requests.
- **"Same time next week?", 26 December.** After a real talk the user can make it weekly with one press, or choose another day and time. It moves to the nearest time that suits the person and says so. The reminder is in the calendar tab, and its file for the phone repeats weekly, rings and links to the app. Checked in a browser at phone width in all 11 languages, with the call itself faked. The file hasn't been opened on a phone yet, and no fluent speaker has read the new texts.
- **The thread and one question, 26 December.** A person's page shows a bead for each day the two really talked, with what the user kept that day, and charms at 5, 10 and 25. Before a call there is one light question to guess at or skip, and after it the answer can be kept. No database change: beads start on 25 December, when the app began to save those days. Checked in a browser at 390 and 360 px in all 11 languages, with the call itself faked. No fluent speaker has read the new questions yet.
- **M21, M22 and M23 are online.** Three live test calls with made-up people. One ran to the end: the two were connected, the AI left, and the bead, the weekly offer and the calendar file were right. A mistake in the test script cut the other two short after the opening, so two more were made: a stop request in Tamil and a chat with Jumbo with its recap, both right. First lines were ready in 1.3 to 1.4 s, and in 0.01 s once saved.
- **M15, a number they can call: the number is connected since 26 December, for the user's own phone only.** The first real call worked: Jumbo answered, took the message, and the summary was right. The caller's number reached us after the call. On a second call from a saved number, the call was matched to the right person and Jumbo switched languages well. Jumbo knew them during the call and asked about their day by itself. The user found the voice fine and asked for more interaction, which version 2 brings.
  - Online since 26 December: their number on a person's page, "They rang you" on a call, calls from other numbers on Today, the privacy page, and livelier instructions for Jumbo (version 2 on Sarvam). Checked in a browser at 360 px in all 11 languages with made-up data. No fluent speaker has read the new texts. Notes from other numbers stay in English on every screen.
  - The landing page and the README now say what the phone app and the number can't do yet.
  - Forwarding from the user's own number works: they declined a call, Jumbo answered it, and the caller's own number still arrived.
- **M20, the phone app, rang a real phone on 26 December.** `mobile/` is one app for Android and iPhone, for the person who is called: pairing, ringing, the call, and "stop calling me". The server can pair phones and send rings, off until Apple's or Google's keys are set. `/ring` says when their phone rings, for a minute, and keeps the link as a way back. Android has its Firebase project and is set up to be built by Expo. The first build succeeded on 26 December, without shrinking. The user installed it on a Pixel, and heard a practice call on it well. It rang while the phone was locked. Open: links that open the app directly, and an iPhone. See `mobile/README.md`.
- **Bug found by the user, fixed and online:** after 5 calls in a day, the person who opened the link read "the line is busy, try again soon", and the user was told nothing. Now the user is told before a link is made, and the other page says that no more calls can start today, in 11 languages. A visitor now gets 10 calls a day. All visitors together still get 100.
- **Bug found on the public link, and fixed:** a status update that hung could leave the person listening to silence instead of the opening, or of the line that says to call 112. The AI now gives up on the update after 3 seconds and speaks.
- **The repo is public,** and all visitors together can now make 100 calls a day instead of 30. LiveKit's free plan allows 1,000 minutes of AI calls a month and then refuses calls, so watch it during judging.
- The made-up practice person is now called Mammi (मम्मी, মাম্মি) and is the user's mother. With this name Prism reads two Bengali "wrong number" replies less well: one counts as "stop calling me", the other as unclear.

## Measured with synthetic callers in a quiet setting
- 20 live scenarios run in Hindi and 9 each in English and Bengali (`scripts/live_calls.py`), including two calls in a row where the second uses the first. All pass, except that the recap sometimes leaves out a harmless note when something else was private (2 of 4 tries at one scenario).
- Replies take about 1.5 s as heard. The recap is ready 1 to 2 s after a call, or about 7 s after hanging up suddenly.
- Prism gets 149 of 153 made-up replies right, with no missed stop request or emergency.
- In English it gets 232 of 238, in Bengali 284 of 293, and in each of the eight newest languages 256 to 261 of 266. No stop request or emergency was missed in any, including ones said in Hindi.
- Six live scenarios each in the eight newest languages: joining, busy, "who are you?", emergency and stop all passed, and so did remembering the last call. On one of two Malayalam tries the recap left out a harmless note.
- Recaps: 48 to 51 of 57 made-up conversations came out clean in different runs, and nothing private got through. In the lower runs Sarvam refused some requests. The misses were a dropped note, or a note meant only for Jumbo shown to the user.
- These sets were also used to tune the wording and thresholds, so expect lower on real speech.
- When someone cuts in, it stops after about 1 s. The AI is gone from the room about 5 s after the user joins.

- Translated recaps (`scripts/eval_translation.py`, ten languages): 159 of 160 lines passed the check, in under a second for each recap. Of 44 wrong translations written on purpose, 43 are caught. The checks were tuned on these same lines. Three live calls, with the user reading another language, passed.

## Known gaps
- A message in the user's voice that is translated can get the wrong gender: "I will come" became the form a woman uses. They see it only if they read that language. Settle this before `OWN_VOICE_MESSAGES` is switched on.
- A reminder doesn't ring by itself. The user can add it to their phone's calendar, which does. That was checked as a file, not yet on a phone.
- "This month" knows the days two people talked only from now on.
- Signing in on a device that has another trial space opens the kept one. The trial one ends by itself, and nobody is told. A kept space has no end date, even when nobody uses it.
- A translated note can still be slightly off: "went to the temple" in the form for a man, or "you are proud" for "is proud of you". No fluent speaker has checked them.
- Not tried yet with real people, noisy rooms or strong accents. Neither the 10-minute limit nor the visitors' 5-minute one has been run live.
- A roundabout request such as "why tell anyone how I seem?" does not turn off the mood note. A direct one does. The user can also turn it off on the person's page.
- If someone says fewer than 12 words, the recap keeps only direct messages, because the model makes up news from less.
- A private thing is not saved, so Jumbo forgets it too.
- Recaps and secrets, 26 December (online). Harmless news said beside a secret went missing in 7 of 18 made-up chats in Hindi, English and Bengali, and now in 0 of 27. Harder chats also found a leak in the version before it: after "don't tell him any of this", 105B's list missed something and the recap showed it, in 2 of 49 recaps. With the new question to Prism, nothing private came out in 178 recaps. Local calls: `remembers` passed 6 of 6 times.
- In the other eight call languages the recap still sometimes holds back harmless news beside a secret, about as often as before (8 of 32 tries, 7 of 32 before).
- Jumbo sometimes asks about a relative nobody mentioned (15 to 17 of 18 made-up chats were clean).
- Told a painful secret, Jumbo keeps it but sometimes asks a caring question about it before moving on.
- An emergency shows on `/ring` and on Today, and as a notification if the user switched those on. Otherwise nobody is alerted. From the phone number, the alert goes out during the call since 26 December, seen on one real call.
- The shared phone number, "Only my people" and Jumbo ringing ordinary phones (M32) are built but switched off, and not on the agent at Sarvam. Nothing about them was tried on a real call. Not known: whether the greeting reads its sentence from a variable well, whether the caller's choice arrives as a digit, and whether India's rules cover calls to one's own family.
- Without signing in, a space belongs to one browser's cookie, so clearing cookies loses it.
- One person can open several spaces. The limits shared by all visitors still hold, but one person could use them up for the day.
- The daily clean-up works when called, but hasn't been seen running on its schedule yet.
- A real person's phone doesn't ring. The user has to send them the call link, which works for an hour, and keep the page open to join.
- No fluent speaker has checked the calls in any language but Hindi and English, or the screens in any but English.
- A story such as "I told him not to keep phoning" is sometimes taken for "stop calling me", mostly in Bengali and the newest languages. On our own calls that blocks later calls. On the phone line it only pauses them.
- Jumbo's memory and scope have their own test set only in Hindi, English and Bengali. The recaps now have one in all 11, but it hasn't been run in the other eight.
- Deleting a real person and adding them again clears their "stop calling me", unless their phone number was saved both times.
- Nothing checks that a new recording is the user's own voice. They only tick a box and say so.
- Sarvam limits requests per minute. Several calls at once can slow the checks down.
