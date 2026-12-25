# Progress

**Now:** M4 (Today, People, My voice) is built and waiting for the user to try it. Next is M5: deployed link, sample data and README.

## 25 December
- Repo, web app, Python package and Supabase config set up. Vercel project created, with nothing deployed.
- LiveKit approved as the call transport. The repo stays private for now.
- **M0 done.** Voice cloning is enabled on the account. Sarvam's latest TTS model is enabled too.
- **M1 done.** A browser call opens in the cloned voice, then the companion chats in Hindi. Tried by the user and approved.
- Supabase project `missucall` created in Mumbai and linked.
- **M2 built.** `/ring` starts a call and shows a 25-second join prompt. If the user joins, the AI says one line and leaves the room. If not, the companion takes over, and the user can still join late.
- Prism reads every turn for stop requests and emergencies, including words spoken over the AI, during its goodbye, or just before hanging up.
- **After trying M2:** the companion handles interruptions, listening sounds and pauses better. She remembers everything said in the call and stays out of recipes and advice. The handover line is shorter.
- **M3 built.** Meera starts a later call from something she was told before. After a chat, `/ring` shows a recap: mood with its reason, messages, what they shared, what to ask next and a good time to call.
- Stop requests, consent, calling hours, better times and the date you last talked now live in the database..
- **M3 tried by the user and approved.**
- **M4 built.** Today suggests one person and why. People holds details, consent and past recaps. My voice records consent and a voice for each opening style, plays the opening, and deletes voices here and at Sarvam. The opening style can be chosen per person or just before a call.

## Measured with synthetic callers in a quiet setting
- 20 live scenarios pass (`scripts/live_calls.py`), including two calls in a row where the second uses the first.
- Replies take about 1.5 s as heard. The recap is ready 1 to 2 s after a call, or about 7 s after hanging up suddenly.
- Prism gets 149 of 153 made-up replies right, with no missed stop request or emergency.
- Recaps: 37 of 42 made-up conversations came out clean, and nothing private got through. The misses were a dropped note, or a note meant only for Meera shown to the user.
- These sets were also used to tune the wording and thresholds, so expect lower on real speech.
- When someone cuts in, she stops after about 1 s. The AI is gone from the room about 5 s after the user joins.

## Known gaps
- Not tried yet with real people, noisy rooms or strong accents. The 10-minute limit has not been run live.
- A roundabout request such as "why tell anyone how I seem?" does not turn off the mood note. A direct one does. The user can also turn it off on the person's page.
- A private thing is not saved, so Meera forgets it too.
- Told a painful secret, Meera keeps it but sometimes asks a caring question about it before moving on.
- If the call breaks off while the recap is being written, there is no second try.
- An emergency shows on `/ring` and on Today. If neither is open, nobody is alerted.
- The API has no login or rate limit, so anyone with the address could read every recap. Don't deploy it as it is.
- Calls are in Hindi only.
- Deleting a real person and adding them again also clears their "stop calling me". Nothing identifies them until there is a phone number.
- Nothing checks that a new recording is the user's own voice. They only tick a box and say so.
- Sarvam limits requests per minute. Several calls at once can slow the checks down.
