# Progress

**Now:** M1 was tried on a real call and approved. Next is M2, the two endings, waiting for a go-ahead.

## 25 December
- Repo, web app, Python package and Supabase config set up. Vercel project created, with nothing deployed.
- LiveKit approved as the call transport. The repo stays private for now.
- **M0 done.** Voice cloning is enabled on the account. Sarvam's latest TTS model is enabled too.
- **M1 done.** A browser call opens in the cloned voice, then the companion chats in Hindi. Replies take 1.41 s. Timings are in `docs/plan.md`.
- Supabase project `missucall` created in Mumbai and linked. It is empty until M3.

## Known gaps
- Emergency, "stop calling me" and "is this a good time" are not checked in code yet. The companion only has instructions for emergencies. Prism checks come in M2.
- Consent and calling hours are not enforced yet, because there is no database. Only run calls to yourself.
- The call API has no login or rate limit. Don't deploy it as it is.
- The 1.41 s figure comes from a synthetic caller in a quiet setting, not from real people or noisy rooms.
