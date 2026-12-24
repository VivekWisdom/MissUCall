# Project guide

An app that gets people talking to family and friends. It rings someone in the user's cloned voice, connects both people if they are free, and otherwise lets an AI companion chat and send a recap. The goal is real conversations between people, not AI minutes.

See `docs/plan.md` for the design and `PROGRESS.md` for status. The full brief is `PROMPT.md`, kept local and out of git.

## Commands

| Task | Command |
|---|---|
| Web app | `cd web && pnpm install && pnpm dev` |
| Web checks | `cd web && pnpm lint && pnpm build` |
| M0 voice test | `uv run --project backend scripts/m0_voice.py record`, then `run`, then `delete` |
| Run a call (3 terminals) | `cd backend && uv run uvicorn missucall.api.app:app --port 8000`; `cd backend && uv run python -m missucall.worker dev --log-level info`; `cd web && pnpm dev`, then open `/ring` |
| Live call scenarios with synthetic people | `uv run --project backend scripts/live_calls.py`, then the same with `stops` (needs the API and worker) |
| Score Prism on labelled replies | `uv run --project backend scripts/eval_prism.py` |
| Check the companion's memory and scope | `uv run --project backend scripts/eval_companion.py` (not during live calls: Sarvam limits requests) |
| Backend tests | `cd backend && uv run pytest` |
| Backend lint | `cd backend && uv run ruff check . && uv run ruff format --check .` |

## Rules that must hold in code, not only in prompts

- Every call starts with the spoken AI disclosure. It is a fixed template that no model can rewrite or skip.
- The cloned voice speaks only the opening and messages the user typed or approved. Never open conversation.
- Users clone only their own voice, after a recorded consent sentence and a ticked box. Store the time.
- Never call anyone without recorded consent. "Stop calling me" blocks all later calls.
- Asked whether it is the user, or "Are you a real person?", the AI always says it is an AI.
- No medical, legal or financial advice. Emergency: say to call 112, end the chat, alert the user at once.
- Call only between 9 AM and 8 PM in the person's time zone.
- People can delete their data. Deleting a user also deletes the cloned voice at Sarvam.
- Private items never appear in the recap, including through the mood reason.
- Mood comes from words, not tone. Below the threshold it is `not_sure`. Adults only. Never a diagnosis.

Each rule needs an automated test.

## Working rules

- Work one milestone at a time, then stop for a go-ahead.
- Ask before spending money, signing up for a service, calling a real number, making the repo public, deploying or deleting data.
- Sarvam models only at run time.
- Never log audio, transcripts or keys. Never commit real names, voices or recordings.
- Sarvam's latest TTS model is confidential. Its ID lives only in `.env` as `SARVAM_EXPRESSIVE_TTS_MODEL`. Never write its name, ID or docs link in code, docs, commits, logs or the demo. Call it "Sarvam's latest TTS model".
- The repo stays private until the user says otherwise.
- LiveKit sessions must start with `record=False`, and interruptions must stay in `vad` mode. The defaults upload recordings and use a non-Sarvam model.
- `core/flow.py` decides every move in a call. Models only supply answers. Thresholds live in `core/decisions.py`; after changing a question or threshold, rerun the Prism score.
- Put a yes/no question's full definition in `instructions`. Prism ignored `criteria` for them when tested.
- Keep `discard_audio_if_uninterruptible=False` and `aec_warmup_duration=None`. The defaults mute the caller, so a stop request or an emergency would be lost.
- The companion is company, not an assistant: no recipes, how-tos or suggestions. The user asked to keep it that way. She never asks again what they have already said, or about someone they don't know.
- Turn-taking: she talks through "हाँ" and "अच्छा", stops for real interruptions, and waits when they pause mid-sentence.
- LiveKit drops a turn from memory when it gets no reply. `Companion.on_user_turn_completed` puts it back.
- `private/stopped.json` records a stop request until the database exists. While it exists, no call can start.
- The product name lives only in `app.config.json`.
- Never backdate or pad commits.
