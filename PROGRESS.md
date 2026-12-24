# Progress

**Now:** The user tried M2 and liked it. Their feedback on interruptions and memory within a call is done and waiting for another try. Next is M3: memory between calls, mood and the recap.

## 25 December
- Repo, web app, Python package and Supabase config set up. Vercel project created, with nothing deployed.
- LiveKit approved as the call transport. The repo stays private for now.
- **M0 done.** Voice cloning is enabled on the account. Sarvam's latest TTS model is enabled too.
- **M1 done.** A browser call opens in the cloned voice, then the companion chats in Hindi. Tried by the user and approved.
- Supabase project `missucall` created in Mumbai and linked. It is empty until M3.
- **M2 built.** `/ring` starts a call and shows a 25-second join prompt. If the user joins, the AI says one line and leaves the room. If not, the companion takes over, and the user can still join late.
- Prism reads every turn for stop requests and emergencies, including words spoken over the AI, during its goodbye, or just before hanging up.
- **After trying M2:** the companion handles interruptions, listening sounds and pauses better. She remembers everything said in the call and stays out of recipes and advice. The handover line is shorter.

## Measured with synthetic callers in a quiet setting
- 18 live scenarios pass (`scripts/live_calls.py`).
- Replies take 1.5 to 1.7 s as heard, with up to four calls running at once. Prism adds about 0.1 s of that.
- Prism gets 131 of 134 made-up replies right, with no missed stop request or emergency. The question wording was tuned on this same set, so expect lower on real speech.
- When someone cuts in, she stops after about 1 s.
- The AI is gone from the room about 5 s after the user joins. It stops listening as soon as they join.

## Known gaps
- She remembers only the current call. Memory between calls is M3.
- Not tried yet with real people, noisy rooms or strong accents. The 10-minute limit has not been run live.
- An emergency shows on the user's `/ring` page only. If that page is closed, nobody is alerted.
- The better time they give is shown to the user but not saved. Saving needs the database (M3).
- A stop request is stored in a local file for one person until M3.
- Consent and calling hours are not enforced yet. Only run calls to yourself.
- The call API has no login or rate limit. Don't deploy it as it is.
