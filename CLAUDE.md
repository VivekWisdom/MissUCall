# Project guide

An app that gets people talking to family and friends. Two people with accounts ring each other directly, with no AI in the call. For someone without an account, it rings them in the user's cloned voice and connects both people if they are free. When someone can't talk, an AI companion chats and sends a recap. The goal is real conversations between people, not AI minutes.

See `docs/plan.md` for the design and `PROGRESS.md` for status. The full brief is `PROMPT.md`, kept local and out of git.

## Commands

| Task | Command |
|---|---|
| Web app | `cd web && pnpm install && pnpm dev` |
| Web checks | `cd web && pnpm lint && pnpm test && pnpm build` |
| M0 voice test | `uv run --project backend scripts/m0_voice.py record`, then `run`, then `delete` |
| Run a call | `scripts/dev.sh` starts the API, worker and web app; Ctrl+C stops them. Then open `/ring`. Add `--visitor` to see what a new visitor sees |
| Live call scenarios with synthetic people | `uv run --project backend scripts/live_calls.py` (needs the worker; makes and deletes its own test users). Add `--language en` and so on for the others |
| Score Prism on labelled replies | `uv run --project backend scripts/eval_prism.py` (`--language ta` and so on for the others; the next two know Hindi, English and Bengali) |
| Check the companion's memory and scope | `uv run --project backend scripts/eval_companion.py` (`--kept` for what the user lets it bring up; not during live calls: Sarvam limits requests) |
| Check that a told story is noticed | `uv run --project backend scripts/eval_told.py` (same limit) |
| Check the notes drafted from letters | `uv run --project backend scripts/eval_letter_note.py` (same limit) |
| Score recaps: privacy, mood, notes | `uv run --project backend scripts/eval_recap.py` (`--language ta` for the others, `--sample 3` for a small, cheap run; same limit) |
| Check how spoken numbers sound | `uv run --project backend scripts/eval_spoken_numbers.py` (`--language ta` for one, `--pretend` calls nothing; same limit) |
| The agent for changes to the week's plan | `uv run --project backend scripts/plan_agent.py try --pretend` calls nothing, `look` only reads. `make`, `tidy`, `compare` and `try --half tune` change something at Sarvam or cost credits, so ask first |
| Make the film again | `scripts/video/record.py <folder>`, `narrate.py <folder>`, `edit.py <folder>`, each with `uv run --project backend --with playwright` (needs the local stack; costs a few Sarvam calls) |
| Check spoken reminders in 11 languages | `uv run --project backend scripts/eval_dictate.py` |
| Check which photographed papers are refused | `uv run --project backend scripts/eval_letter.py` |
| Score translated recaps | `uv run --project backend scripts/eval_translation.py` (`--show ta` prints the lines; same limit) |
| Check times and amounts in live translation | `uv run --project backend scripts/eval_numbers.py` (`--language ta --show` for one; same limit) |
| Change the database | `supabase migration new <name> </dev/null`, edit the file, `supabase db push --linked` (without `</dev/null` it waits for input) |
| Put the last commit online | `scripts/deploy.sh [worker\|web]`. Ask first. Pushing never deploys |
| Backend tests | `cd backend && uv run pytest` |
| Backend lint | `cd backend && uv run ruff check . && uv run ruff format --check .` |

## Rules that must hold in code, not only in prompts

- Every call starts with the spoken AI disclosure. It is a fixed template that no model can rewrite or skip.
- The cloned voice speaks only the opening and messages the user approved after hearing them. Never open conversation.
- Users clone only their own voice, after a recorded consent sentence and a ticked box. Store the time.
- Never call anyone without recorded consent. "Stop calling me" blocks all later calls.
- Asked whether it is the user, or "Are you a real person?", the AI always says it is an AI.
- No medical, legal or financial advice. Emergency: say to call 112, end the chat, alert the user at once.
- Ring people only within their hours: the ones they chose themselves if they have an account, otherwise 9 AM to 8 PM in their time zone. The server decides. Only a call for help may ring the user's own phone outside them, and they can switch that off.
- People can delete their data. Deleting a user also deletes the cloned voice at Sarvam.
- Private items never appear in the recap, including through the mood reason.
- Mood comes from words, not tone. Below the threshold it is `not_sure`. Adults only. Never a diagnosis.

Each rule needs an automated test.

## Working rules

- Work one milestone at a time, then stop for a go-ahead.
- All work happens on `develop`, never directly on `main`. Commit there as you go without pushing. When a piece of work is finished, push `develop` to GitHub once, then open a pull request from `develop` to `main`. After it is merged, bring `main` back into `develop` before the next work.
- Ask before spending money, signing up for a service, calling a real number, making the repo public, deploying or deleting data.
- Every model runs on Sarvam. Only "This month" uses an open one, on its Token Factory, and only with lines the user can already see: never a transcript, a mood, a private subject or an `avoid` note.
- Never log audio, transcripts or keys. Never commit real names, voices or recordings.
- Sarvam's latest TTS model is confidential. Its ID lives only in `.env` as `SARVAM_EXPRESSIVE_TTS_MODEL`. Never write its name, ID or docs link in code, docs, commits, logs or the demo. Call it "Sarvam's latest TTS model".
- The repo is public, since 25 December 2026. Before every push, check for keys, real names, recordings and the confidential model ID: anything pushed stays public.
- LiveKit sessions must start with `record=False`, and interruptions must stay in `vad` mode. The defaults upload recordings and use a non-Sarvam model.
- `core/flow.py` decides every move in a call. Models only supply answers. Thresholds live in `core/decisions.py`; after changing a question or threshold, rerun the Prism score in every language it touches.
- Put a yes/no question's full definition in `instructions`. Prism ignored `criteria` for them when tested.
- `worker/clips.py` makes the fixed lines, at most `AT_ONCE` (3) requests at a time in each call: LiveKit gives every call its own process. `SPOKEN_FIRST` (the opening, stop, emergency, technical, goodbye) must be ready before the AI joins, or there is no call and both screens say so. Adding to it makes a first call start later. The rest are made while the opening plays, and again when needed. If one still fails, the AI apologises and hangs up, never leaves silence. Nothing is translated until every translating line is ready.
- Before the AI joins, `ctx.room` has no name. Use `ctx.job.room.name`.
- Keep `discard_audio_if_uninterruptible=False` and `aec_warmup_duration=None`. The defaults mute the caller, so a stop request or an emergency would be lost.
- The companion is company, not an assistant: no recipes, how-tos or suggestions. The user asked to keep it that way. It never asks again what they have already said, or about someone they don't know.
- Turn-taking: it talks through "हाँ" and "अच्छा", stops for real interruptions, and waits when they pause mid-sentence.
- LiveKit drops a turn from memory when it gets no reply. `Companion.on_user_turn_completed` puts it back.
- The database is Supabase, reached only from `store.py` with the secret key. No table has a browser policy. If it doesn't answer, no call starts.
- `core/rules.py` decides who may be called. A practice person is played by the user, so only the stop rule applies to them. Real people always need consent and calling hours.
- `core/availability.py` holds the times that suit someone. It only narrows `core/rules.py`. Empty means the user hasn't said, never "any time". Outside those times the API needs `confirmed`. Don't read `people.good_time`.
- Transcripts stay in memory and are dropped once the recap is written. Private things are never saved, not even marked as private.
- `core/recap.py` drops private notes first. The mood reason and the question are built only from what is left. 105B and Prism must both agree that a note may be shared, and a failed check keeps it out.
- 105B's list of what is private can miss something, so Prism is asked twice: does a note match the list (without the conversation, or safe notes score as private too), and did they ask to keep this very note private (`keep_questions`, with it). Never drop the second: "tell him none of this" leaked without it.
- With the chat in view, 105B also marks harmless news said beside a secret. `_look_again` shows it each marked note alone. Never add a note to the list of secrets before that, or it is compared with itself.
- The AI brings up earlier notes, so `is_old` drops a note that only repeats one. Test any change to the notes prompt with `eval_recap.py`: one rewording made harmless notes count as private.
- Recap work runs in `after_call`, once the AI has left the room.
- Notes stay in English in the database, because the AI's memory uses them. The API translates what the user may already see, when they open it, into the language of their screens (`core/translation.py`), and keeps it in `calls.translations`. A line that fails a check is shown as it was. `avoid` notes never get there.
- 105B translates the notes. What the person said themselves (`better_time`) goes to `sarvam-translate`.
- Both models get spoken times wrong in words ("quarter to nine"), and right in digits. `core/numbers.py` turns them into digits first, then plain code compares numbers and weekdays. In live translation it also takes out a time of day only the model added, and Prism checks that the meaning is the same. If both models fail, whoever spoke is asked to say it again.
- Sample chats have translations written by hand in `core/words/samples.py`. A changed sample line needs all ten.
- Tests can't reach real services (`tests/conftest.py`). Keep it that way: `.env` holds the live keys.
- `core/language.py` lists the 11 languages and which of them calls are offered in. One stays off while its Prism set misses any stop request or emergency. Everything said in a language is in `core/words/<language>.py`.
- People switch to Hindi on calls in other languages, so those also ask Prism about a stop in Hindi. "Phone mat karo" in any script lowers the bar to 0.1 (`says_dont_phone`). `STOP` is 0.35 in the eight newest languages, because a plain stop once got 0.42.
- Sarvam calls Odia `od-IN`, except for live listening (`or-IN`, `live_code()`). Browsers call it `or`. Chrome has no Odia or Punjabi dates, so `lib/times.ts` has its own. Node has both, so a test there can't notice.
- Every fixed line exists in every language. A missing one fails a test. The Hindi wording stays as it is.
- Words on the user's screens live in `web/lib/words` and reach a screen through `useWords()`. English and Bengali are TypeScript. The other nine are flat files in `words/more`, fetched when chosen, with a text for each case of a number (`flat.ts`). `pnpm test` compares every language with the English. Write whole sentences, never joined pieces; `Marked` puts a link inside one. Outside `Screens` everything is English, as on the landing page.
- Write screen texts by hand. Sarvam 105B's drafts had wrong meanings and mixed scripts. A user's gender is unknown, so avoid verbs that show it.
- The user's screen language is on Settings, in setup and by "Try it". Each person's call language is separate. Before setup is done, choosing a screen language also moves the practice call to it.
- Everything the called person reads is in `web/lib/to-them.ts`, in the language of their calls, never the language of the user's screens.
- `core/openings.py` holds every opening. The voice and wording go together: one recording per style. All of them disclose the AI right after the greeting and end with the same question.
- A voice is saved only after consent (ticked box and spoken sentence). Delete it at Sarvam before its row, so that a failure never hides a voice that still exists.
- The person's own decisions (consent, stop, `mood_refused_at`) can't be set through `PersonEdit`. Consent is refused after a stop.
- `core/reminders.py` works out the calendar. A reminder never calls anyone, and someone who said stop is never in it. Its day and time are on the user's clock. A talk after it was made settles it. The API gives only the next day of a repeated one, and `isOn` in `web/lib/calendar.ts` works out the rest.
- "Same time next week?" (`our-time.tsx`, `same_time_next_week`) shows after a call in which the two really talked, never after a chat with the AI, for the practice person or beside a repeated reminder. It makes an ordinary weekly reminder. Only `usual` times decide what suits them, on their clock. The offer keeps the hour if it can, and starts once they are back.
- The thread (`core/thread.py`, `thread.tsx`) has one bead for each day in `talks`. Never a bead for a chat with the AI, and never a removed one. No counts, countdowns or words about missed days. The practice person has an example, labelled as a sample. Its drawing is worked out in `lib/thread.ts`.
- The question before a call (`one-question.tsx`) comes from the fixed list in `lib/words`, never from a model: 8 for family, 8 for friends, 5 of those for someone under 18. The guess never leaves the page. The answer is saved as a moment only when the user presses Keep, with its question. A new question must avoid health, money and people who have died, and must not show anyone's gender.
- The link in a calendar file has the person's number, never a name.
- The calendar tab shows a week from today on, or a whole month (`calendar/days.tsx`). Both are pages that the browser scrolls (`slider.tsx`), and the chosen day decides which one shows. "Call" there only opens `/ring`, which still decides who may be rung. People have a letter for a picture (`avatar.tsx`): the app keeps no photos.
- `LetterFromHome` is the way in to a letter, on a person's page and in the calendar. My voice is a page inside Settings.
- What is said to Sarvam Dictate (`sarvam/dictate.py`) only fills in a form. Nothing is saved until the user presses Save, the recording is never kept, and an unknown or shared name is asked about. The SDK has no method for it, so it is plain HTTP. Leave out empty fields: they are refused.
- In "This month" (`core/month.py`) the model chooses by number, so lines show exactly as saved. Its title needs Prism's yes (0.4). If either fails, plain code picks and the title is plain. Always send `reasoning_effort="none"`. Never show mood, emergencies, stop requests or missed calls there.
- A letter from home (`core/letter.py`, `sarvam/letter.py`) is a photo that Document AI reads, whatever language it is in. The camera and the photo library are separate buttons, because Android offers only the library otherwise. The browser makes it smaller first, which also drops the place it was taken. The photo and its file name are never kept. Prism refuses medical, bank and identity papers, and a page it couldn't check. Parts of the page that Document AI only describes, such as a drawing, are left out.
- What the user keeps (`moments`, letters too) is only for them, unless they switch on "The AI may bring this up" for that one thing. It is off by default. `moments.for_jumbo` then holds exactly what the AI gets: the line itself, or a short note about a letter that the user approved, never the letter. The worker reads only that column (`store.for_jumbo`).
- The AI tells each of them once. After the call Prism says which came up (`note_what_was_told`), `told_at` is set, and later calls leave them out. Changing the switch clears it.
- If they don't seem to know the user, or Prism doesn't answer that question, `Call.take_back` removes those notes for the rest of the call. The prompt alone told them to a stranger in 2 of 9 test chats. LiveKit begins a reply before the turn is checked, so the turn's own copy must change too.
- `store.they_talked` also adds a row to `talks`, for the days in "This month".
- `core/today.py` picks who to call. The practice person is suggested only while there is no real one.
- Next.js keeps visited pages mounted but hidden. Wrap each page in `Fresh`, and in browser tests look only at visible elements.
- `avoid` notes (people they don't know, subjects they don't want) are for the companion only. The API never returns them.
- Signing in with Google is optional and runs on the server only (`sign_in.py`). The browser never gets Supabase's tokens. We keep only the account's ID, and the first name if they still have the made-up one (`is_made_up`): a name they typed always wins, and no name ever stops a sign-in. `/api/sign-in` is a plain link, because Next would fetch its own ahead of a press.
- `is_owner` decides who has no daily limits, never a missing end date: a space kept with Google has no end date either. `is_visitor` in the API's `Me` means the space ends by itself.
- `user_key()` decides whose space a browser sees. Never set `LOCAL_OWNER` on a server: it makes every visitor the owner.
- `HOSTED=1` is set only on Vercel and in the worker's Dockerfile. A local worker uses the agent name `elefonto-call-local`, so it never answers public calls.
- Run `supabase db push` before deploying code that reads a new column.
- Two connected accounts each keep their own `people` row, joined by `linked_user_id`. Never read or show anything from the other one's space. The few reads that cross are in `stores/accounts.py` and `stores/direct.py`, and what they find only answers whether someone may be rung. `why_not_call` stays the one place that says no.
- `people.linked_user_id` has no foreign key on purpose: a second one to `users` makes every `people(*,users(...))` request ambiguous. `forget_user` clears it.
- Accepting an invite is the consent, and needs a Google account, 18 or over, and "I agree". Ending it sets `stopped_at` on both rows. Only a new invite and a new yes undo that. An invite works once, for 7 days, never for its sender. We never send one.
- Nobody may learn the hours of a connected person (`hides_hours`): no screen or route says "outside hours", only "silent" after they press Call.
- `core/hours.py` holds the hours each user chose. Null means not chosen, so 9 AM to 8 PM.
- A direct call (`api/direct.py`) is two rows in `calls`, one in each space. The one who was rung gets the incoming one, and the AI's message hangs only on that. Use `/talk` for connected people, and `/ring` for everyone else and for "Send a link instead".
- When nobody answers, `worker/message.py` runs the same companion and safety checks for the caller: the AI disclosure first, no cloned voice, no mood, nothing from earlier calls, and nothing the other one wrote about them.
- Emergencies ring the user's own phones through `notify.tell` (`rings.for_help`), never for a number that isn't on their list. `api/help_ring.py` lets the user in only after the AI has said to call 112. The worker needs `FCM_SERVICE_ACCOUNT` for that.
- `web/lib/phone-app.ts` is the bridge to our Android app. In a normal browser it does nothing. People picked from contacts are only names to tick: nothing is saved before Add, and it is never consent.
- `tests/world.py` has two accounts on a made-up database (`tests/fake_db.py`). Test there what each may see. A new column needs a default in `fake_db.py`.
- `core/setup.py` lists the setup steps, and `STEPS` in `web/lib/people.ts` must match. A step only says where someone is. It never grants consent.
- Anything that costs money for a visitor goes through `allow()` in the API, with its limit in `core/limits.py`. Usage rows outlive the visitor, so deleting a space doesn't reset the shared limit.
- A visitor at the daily call limit is told when making the link (`store.used_up`, which counts nothing). The call itself is counted when it is answered. On the called person's page only `busy` means "try again soon".
- Sample chats (`core/samples.py`) are made up, and the app must always label them.
- Relations are stored in lower case, because sentences and the AI's prompt use them. Capitalise only for display.
- The landing page (`/welcome`) is what `/` and `/how-it-works` show without the `space` cookie, through `next.config.ts`. Every claim there and on `/privacy` must match the code: when a rule changes, change `components/landing/words.ts` too. The number of call languages comes from `callLanguages` in `web/lib/words/en.ts`.
- "Powered by" on the landing page uses Sarvam's own wordmark file, unchanged: black on light, linked, smaller than our logo, and never with their symbol or in one lockup with ours (sarvam.ai/brand-guidelines).
- `web/public/example-opening.mp3` and `how-it-works.mp4` are the only sound in git: stock voices and made-up names.
- `scripts/video` makes the film: `record.py` films the app on a local database, `narrate.py` speaks `script.py`, `edit.py` cuts it. The film makes claims too: when a rule or a screen in it changes, film it again. Until then, `SHOW_FILM` in `landing.tsx` takes it off the page. The practice person has sample notes, so what Mammi says on camera must not be about anything in them: the recap once mixed the two.
- Live translation is the one time the AI stays after the user joins. It is off until the user switches it on for a person (`translate_calls`), and only for adults and two different languages (`wanted()` in `core/interpreter.py`). `ON` there switches it off for everyone.
- While translating, the companion's session is closed and `worker/interpreter.py` takes over. Each person can hear only their own track. Nothing said is kept, logged or used for a recap. Their words are still checked for a stop or an emergency, and then the AI leaves but the two stay connected. The user's own words are never checked.
- The phone line (`voice-agents/`, `phone_line.py`, `core/incoming.py`) is off unless its four settings are there. Sarvam's agent holds the call, so Prism checks every reply only afterwards. If that check fails, nothing is passed on. No mood, and from someone under 18 only the message. The agent is told only `chat` or `message`, never anything about the caller, because numbers can be faked. We keep a keyed hash of a number and its last four digits. Calls are recorded at Sarvam for a day, so only made-up callers and the user's own phone until that can be switched off.
- `LINE_CLOSES` and `LINE_SHARED` say that the agent at Sarvam knows the modes `choose`, `closed` and `full` (`voice-agents/shared-line.md`). Without them the owner's line answers exactly as before. Never set them before the agent is changed.
- On the shared line `stores/line.on_lists` is the only query across spaces, and only for users who switched `line_on` on. A caller hears first names, never more: numbers can be faked. If two names sound alike, or the choice isn't clear, nobody gets the message. A stop or an emergency still counts for everyone it may be for.
- "Only my people" keeps nothing about a stranger except a count. If the look-up fails, the caller can leave a message.
- The AI rings an ordinary phone (`api/ring_out.py`) only with `RING_OUT=1` and a press for that one call. `sarvam/ring_out.place` has one caller, and a test counts it. `why_not_ring` starts with `why_not_call`, one try a day for each person, never a retry. The user types the number each time, and it must match the saved hash. Never store or log it.
- On the phone the AI is brief: at most twelve words, never repeats a message back, and never asks for a callback time or "anything else". "Okay, bye" ends the call in that same reply. Keep `voice-agents/instructions.md` word for word the same as the agent at Sarvam.
- Never make `worker` a default dependency group in `backend/pyproject.toml`. It puts 160 MB of voice packages into the API on Vercel, which then takes longer to wake up than the 5 seconds Sarvam waits for `/api/line/start`, and someone on the list is treated as a stranger.
- Notifications (`notify.py`, Web Push) are off without `WEB_PUSH_KEY`, which the API and the worker share. They say only who and what happened, never a note, a mood or what was said: a locked screen shows them. Our server sends only to the push services listed there, because the address comes from a browser. An emergency is sent at once, before anything is saved, and nothing replaces it on the screen. A failed notification never breaks a call.
- `web/app/sw.js/route.ts` shows them, with its texts from `notify` in `lib/words`. It never moves an open page, which may be in a call. Ask for permission only after a press. Signing out ends them in that browser.
- "Stop calling me" said on the phone line is read only after the call, so nobody can ask whether they meant it. It sets `stop_heard_at` to the time of that call, never `stopped_at`. Our calls pause until the user has asked them. A yes given after that call wins, because a call can reach us late. Only the user's red button (`/stopped`, refused unless a stop was heard) then makes it final. A stop on our own calls or in the phone app is still final at once, and the user can't undo it.
- An emergency on a call: `Event.EMERGENCY` plays the 112 line to its end, and only then does `Event.TOLD_112` open the line (`State.HELP`), so nobody can talk over it. The AI leaves, and the person's page waits 5 minutes (`HELP_MS`). Pressing 112 there also leaves the call. The notification opens `/help#<call>`, and its button joins only while they are there. Nothing rings them by itself, and no text may suggest that help is coming.
- `POST /api/line/help` (`api/help.py`) is the agent's alert during a phone call. It reads only the call's ID and number, never anything a caller said. `help_alerts` makes it one alert for each call, and `sent_at` is set only when a browser was reached, so the check after the call knows whether to send it. If the database fails, send twice rather than not at all.
- Calls to the number from people on the list show on Today for two days (`store.rang_lately`), until the two have talked. A call from any other number stays there until it is removed.
- The app and the AI in it have one name, Elefonto. It lives only in `app.config.json`, except where it is written in another script: `companion=` in `core/words`, `lib/words`, `to-them.ts` and `mobile/src/words.ts`, with one spelling for each language. Write "the AI" where a sentence could mean either, or where "Elefonto rang" could sound like a person. The phone line's agent says it too: `voice-agents/` has its words, and a change of name has to be made at Sarvam as well. Hidden names such as `for_jumbo` stay. Two hidden names are there too, and neither follows the name by itself. LiveKit's agent name is built from `id`, so the worker and the website must go online together after a change of it. `phoneId` is the link scheme and the app ID of the phone app, and its name at Expo. It stays the app's first name for good: with another one, installed apps would no longer open. `test_app_name.py` lists the few places where that first name may still stand. The main address is its `site`: use that, never a written address. The first address, on vercel.app, is gone since 27 December 2026, so links sent from it and the phone app before 0.3.0 no longer work. Before giving up an address, take its browsers off the notification list: their script could never change again.
- The logo is drawn from outlines in `web/components/logo/shapes.ts`, so a new name needs a new drawing. A thread hangs from the first o to the last, red with yellow stripes, and yellow with red ones on green. It has no beads: those are for the string on a person's page. The elephant is not a letter: it is in the green icon beside the name, and never beside it on a green ground.
- The elephant's amber trunk is part of him, and he holds the receiver. His shapes are in `shapes.ts` and his poses in `web/lib/logo-motion.ts`, for the web and the phone app (`mobile/src/logo.tsx`) alike. The icon files are drawn from the same shapes, and `logo-motion.test.ts` compares them. After a change of icon, count up the `?v=` in `manifest.ts` and `sw.js/route.ts`, or browsers keep the old one.
- The elephant in the icon is the AI. `LogoMark` shows it only while the AI is in the call: use `aiHere`, not the call state alone. Once the AI has left, only the line between two receivers is drawn, with less motion too. Hide the logo when someone may need help.
- Outside a call the elephant also greets the user on Today (`hello.tsx`, `lib/greeting.ts`): a wave each time the app is opened, petals after a sign-in, and still after that. Nobody is greeted by the made-up name. Mark anything there that says someone may need help with `data-urgent`, which hides the greeting.
- `core/age.py` holds the age groups. They only set where a call starts: speaking slower and waiting longer are saved for each person. The groups in `web/lib/people.ts` must match.
- Under 18, the companion never chats and no mood is noted. `Flow(may_chat=...)` decides it. An edit that crosses 18 clears their consent, because they agreed to something else.
- On the landing page `--drop` moves the string and the elephant together, so the elephant is always gone once the string is tight. `--hop` makes both jump. Don't animate one without the other.
- The landing page is short on purpose: a made-up week (`story.tsx`), a pretend call to press through (`try-a-call.tsx`), the film, cards, three promises and three limits as things people say (`promises.tsx`), and one line for each Sarvam tool. The README has the full lists, and the page links to its headings "Rules held in code" and "What doesn't work yet", so keep those names. The pretend call calls nobody. `STARTS` in `words.ts` holds when each line of `example-opening.mp3` begins, so measure again if the recording changes.
- `/numbers` (`core/success.py`, `api/trust.py`) is for the owner only, and holds counts only. The database does the counting, so no row about a person leaves it for that page. Sample calls are left out and practice calls are apart.
- `faults.note` counts a failure by its kind, never whose it was, and tells the owner at most once an hour. It never raises. The notification that tells the owner goes through `notify.send`, which counts nothing, or a failing push service would loop.
- `recap.write` tries a whole recap once more, whatever went wrong. A recap whose worker went down is marked as failed by the daily clean-up.
- An emergency hides a stop in the same sentence from `decisions.read`. Use `Reading.stops` (`asks_to_stop`), so that both count.
- `stopped_phones` holds a stop after the person is deleted: a keyed hash of their number, in one space. Call `remember_stop` before deleting someone or changing their number, and `keep_a_stop` wherever a number is saved.
- The recap conversations in the eight newest languages were not used for tuning. Keep it so.
- The app (`mobile/`) shows only our own site in its web view, and hears only that origin (`logic/bridge.ts`, matching `web/lib/phone-app.ts`). The sign-in verifier comes from the web view's WebCrypto, never `Math.random`. A ring's `kind` is `call`, `direct` or `help`; missing means `call`. A paired phone rings only for `call`, a signed-in one only for the others.
- A screen shows what to know or do now, one main button, and a line for each of the rest (`components/fold.tsx`, the browser's `details`). An emergency, "may have asked us to stop" and a missing consent are never folded. On Today the question and good times sit below the buttons. People are in `lib/order.ts`'s order.
- Commits here use the private GitHub address set in this repo's git config. Never commit with another email.
- Never backdate or pad commits.
- Messages in the user's own voice (`core/message.py`, `api/messages.py`) are off without `OWN_VOICE_MESSAGES=1`. An approval fits only the exact text, language and voice they heard, for an hour. Listening again checks the same hash before it speaks. No model writes or suggests one.
- The AI's fixed line (`before_message`) and the message are one clip, so the line can't be skipped. The clip is never saved. The code in the link sits after the `#` and is stored only as a keyed hash.
- `why_not_call` decides whether a message may be sent, `why_not_reach` (the same without calling hours) whether its link still opens. An answer is checked for a stop and an emergency before anything is passed on, and a stop there is final.
- A message belongs to the voice it was approved in. The database deletes it with the voice, or when that voice is recorded again.
- A circle (`core/week.py`, `api/circles.py`) never contacts anyone. Its callers are first names of adults, a time zone and free times. A plan has only adults who said yes, and a day without a time when we don't know what suits. Never show who called least.
- Plain code makes every week plan. The agent in Sarvam's Cowork (`sarvam/planner.py`, Managed Agents) is off without `PLAN_AGENT_ID`. It only turns a sentence of the user's into changes from a fixed list (no time, a part of the day, one caller for another), or picks one question from a fixed list. Code checks each change, the app shows its own words, and nothing changes before "Use this plan". Any failure leaves the plan as it was.
- Before a sentence goes to that agent, `core/names.py` puts labels such as P1 and C2 in place of the circle's names, by their sound, in every script. If a word could be two people, ask and send nothing. "I", "my" and other everyday words sound like Mammi or Nani in several languages: keep them in `_EVERYDAY`, and add each new one to `tests/test_names.py`. Never log or keep the sentence. Never send a note, a mood, a phone number or the circle's name.
- Load `sarvam_managed_agents` only inside the functions that use it. At the top of a module it made the API take half as long again to wake up, and a phone call waits for that.
- Calls that others make are shown in the calendar only from a plan in use, with no Call button, no notification and nothing about whether they took place. On such a day the app doesn't also suggest calling that person.
- The memory card (`lib/card.ts`) is drawn in the browser from one kept line. It has no name on it and is never uploaded.
