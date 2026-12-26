# A number people can call

Sarvam Voice Agents answers a phone number when the user can't. Why, and what it can't do: [docs/phone-line.md](../docs/phone-line.md).

Nothing else in the app depends on this folder. Without the settings below, the line doesn't exist.

## How a call flows

1. The agent asks `POST /api/line/start` who is calling. The answer is only `mode` (`chat` or `message`) and the user's first name.
2. It says the [greeting](greeting.md) and follows the [instructions](instructions.md).
3. When the call ends, Sarvam posts it, signed, to `POST /api/line/done`. `phone_line.py` checks every reply for a stop or an emergency, writes the recap and drops the transcript.

## Settings of the agent

| Setting | Value |
|---|---|
| Starting language | Hindi. Allowed: Hindi and English |
| Voice | "Roopa - AI Companion", the voice Jumbo has in the app |
| Variables | `mode`, default `message`. `user_name`, default `मेरे दोस्त`, which fits the Hindi greeting if our server doesn't answer |
| On-start tool | `POST https://missucall.vercel.app/api/line/start`, bearer token from Sarvam's secret store, body `{"phone": <User Identifier>}`, replies saved into both variables, longest wait 5 seconds |
| Longest call | 5 minutes |
| Silence | Ask once after 8 seconds, say goodbye after 10 more, then hang up |
| Eagerness to respond | Patient (`silence_duration_frames` 12) |
| Memory of earlier calls, voicemail check, background sound | Off |
| Call transfer | Off |
| Protect sensitive info | On |
| Webhook | A saved one, so that it is signed: `https://missucall.vercel.app/api/line/done` |
| Data kept | 1 day, the shortest for Voice Agents. Public recording links stay off |

Set through Sarvam's MCP server, all but these three, which need Sarvam's console: the bearer token on the on-start tool, the saved webhook and how long data is kept.

## Settings of our server

In `.env` and on Vercel, never here: `LINE_USER_ID` (whose line it is), `LINE_HOOK_SECRET` (the agent's bearer token), `LINE_WEBHOOK_SECRET` (shown once by Sarvam when the webhook is saved) and `PHONE_KEY_SECRET` (turns numbers into keys; changing it forgets every saved number). Each secret needs at least 24 characters.

## Not proven yet

- Whether `user_identifier` is Sarvam's name for the caller's number. Its docs show only the label "User Identifier", and it saves any name without a complaint. If it is wrong, every caller is treated as unknown and Jumbo only takes a message.
- Whether a caller's own number survives call forwarding.
- Whether the transcript arrives in the caller's language or only in English.
- How long after a call the summary appears.
- Sarvam's model could ignore an instruction. Our check after the call can't undo what was said.
