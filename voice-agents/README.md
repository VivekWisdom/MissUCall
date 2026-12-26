# A number people can call

Sarvam Voice Agents answers a phone number when the user can't. Why, and what it can't do: [docs/phone-line.md](../docs/phone-line.md).

Nothing else in the app depends on this folder. Without the settings below, the line doesn't exist.

## How a call flows

1. The agent asks `POST /api/line/start` who is calling. The answer is only `mode` (`chat` or `message`) and the user's first name.
2. It says the [greeting](greeting.md) and follows the [instructions](instructions.md).
3. If someone describes an emergency, the agent first says to call 112, and then calls `POST /api/line/help`. The user is alerted at once. **Built, but the agent online doesn't have it yet:** see below.
4. When the call ends, Sarvam posts it, signed, to `POST /api/line/done`. `phone_line.py` checks every reply for a stop or an emergency, writes the recap and drops the transcript. If the alert in step 3 never came, or reached nobody, it is sent now.

## Settings of the agent

| Setting | Value |
|---|---|
| Starting language | Hindi. Allowed: Hindi and English |
| Voice | "Roopa - AI Companion", the voice Jumbo has in the app |
| Variables | `mode`, default `message`. `user_name`, default the user's first name, so that the greeting is right even if our server doesn't answer. It is set at Sarvam, never here |
| On-start tool | `POST https://missucall.vercel.app/api/line/start`, bearer token from Sarvam's secret store, body `{"phone": <User Identifier>}`, replies saved into both variables, longest wait 5 seconds. Our server once took longer to wake up, and someone on the list was treated as a stranger: keep the worker's packages out of it (`backend/pyproject.toml`) |
| Longest call | 5 minutes |
| Silence | Ask once after 8 seconds, say goodbye after 10 more, then hang up |
| Eagerness to respond | Patient (`silence_duration_frames` 12) |
| Memory of earlier calls, voicemail check, background sound | Off |
| Call transfer | Off |
| Protect sensitive info | On |
| Webhook | A saved one, so that it is signed: `https://missucall.vercel.app/api/line/done` |
| Data kept | 1 day, the shortest for Voice Agents. Public recording links stay off |

Set through Sarvam's MCP server, all but these three, which need Sarvam's console: the bearer token on the on-start tool, the saved webhook and how long data is kept.

## The alert during a call

**Not on the live agent yet.** Until these steps are done there, the user is alerted only once the call has ended, as before. Our server is ready either way. Put the server online first (with its migration, `20261227090000_help.sql`), then change the agent.

1. In Sarvam's console, open the agent, then **Tools**, and create an API tool (a real one, not a mock).

   | Field | Value |
   |---|---|
   | Name | `alert_someone` |
   | Description | `Alerts the person this phone belongs to that the caller may need help. Use it once, in an emergency, right after telling the caller to hang up and call 112.` |
   | When should this tool run? | During conversation (`run`) |
   | Method and URL | `POST https://missucall.vercel.app/api/line/help` |
   | Auth | Bearer token, the same saved secret as the on-start tool (`LINE_HOOK_SECRET`). Pick it from the secrets, never type it |
   | Body, JSON | `{"interaction": <Interaction ID>, "phone": <User Identifier>}`. Type `@` to pick both. They are filled in by Sarvam, not by the model |
   | What the agent gets back | `Say nothing about this. If they are still there, tell them again to hang up and call 112.` |
   | Max wait | 5 seconds |
   | If it fails | `Please hang up and call 112 now.` |
   | Save reply into variables | Nothing |

   Never add the call transcript, or a field that the model fills in. Our server reads only those two fields and ignores the rest, so nothing a caller says can reach a notification.
2. Press **Test**. It should answer `{"ok": true}`, and a test alert reaches the owner's browsers.
3. Switch the tool on for the agent, and copy [instructions.md](instructions.md) into it, below its line.
4. Try it in Sarvam's text chat, in Hindi and English, with made-up emergencies. Check that the words "call 112" come first, that the tool runs once, and that the agent doesn't promise anything. Then do the same on one real call from your own phone.
5. Take the two notes "not yet" out of this file and `instructions.md`.

If Sarvam's assistant writes the tool instead, check the body afterwards: an extra field would send Sarvam's side more than it needs.

## Not on the live agent yet, and switched off

- [shared-line.md](shared-line.md): "Only my people", and one number for everyone.
- [ring-out.md](ring-out.md): Jumbo rings an ordinary phone when the user presses for it.

## Settings of our server

In `.env` and on Vercel, never here: `LINE_USER_ID` (whose line it is), `LINE_HOOK_SECRET` (the agent's bearer token), `LINE_WEBHOOK_SECRET` (shown once by Sarvam when the webhook is saved) and `PHONE_KEY_SECRET` (turns numbers into keys; changing it forgets every saved number). Each secret needs at least 24 characters.

## Not proven yet

- Whether the agent calls `alert_someone` every time, in each language, and how long that takes. The check after the call covers a miss.
- Whether the Interaction ID that a tool gets is the same as `interaction_id` in the finished call. If it isn't, the user is alerted twice for one call.
- Whether a caller's own number survives call forwarding with every operator. It did in the one test, on 26 December.
- Whether the transcript arrives in the caller's language or only in English.
- How long after a call the summary appears.
- Sarvam's model could ignore an instruction. Our check after the call can't undo what was said.
