# Elefonto rings an ordinary phone

**Built, switched off, and never tried: no call has been placed.** Don't switch it on before the phone company has answered the question under "Law first" in [docs/phone-line.md](../docs/phone-line.md).

## What has to be true for one call

1. `RING_OUT=1` and all seven settings below are on the server, and the four of the phone line.
2. The user presses the button on that person's page, for this one call. Nothing else in the code can place one.
3. `why_not_call()` agrees: they said yes, never said stop, and it is 9 to 8 where they live. That counts for the practice person too. They are an adult, and their calls are in Hindi or English.
4. The user types the number. We keep only a keyed hash and four digits, which can't be dialled. What is typed must match that hash, so a slip can't ring a stranger. It goes to Sarvam in that one request. We never store or log it.
5. The day's one try for this person isn't used, and neither is the day's limit (2 for each account, 10 for all, the owner too).

There is never a second try, not even after an error. If Sarvam doesn't answer, the phone may be ringing, so the try counts as used.

## The agent

A **second** agent, because the first is told that the user called. Copy the first, then change:

| Setting | Value |
|---|---|
| Greeting | Ours replaces it for each call (`opening()` in `core/ring_out.py`). Put the English one there too, with "the person who asked for this call" as the name |
| Variables | `user_name`, and `ring`, which must not be sent to the model |
| On-start tool | None |
| `alert_someone` | The same, with one more field in its body: `"ring": <ring>` |
| Voicemail check | On: hang up and leave nothing. A connected voicemail is billed |

In its instructions, replace "Environment & Situation", "Objective" and the steps:

> ## Environment & Situation
> Elefonto placed this phone call, because {{user_name}} asked for it. The greeting has already said that Elefonto is an AI, that the call is recorded and that {{user_name}} gets a summary, and has asked when a talk with {{user_name}} would suit them. Someone else may have picked up the phone.
>
> ## Objective
> Find out when a talk with {{user_name}} would suit them, and take a message if they have one, in as few words as possible.
>
> ## Steps
> 1. They name a time: reply "Okay, I'll tell {{user_name}}. Bye!" and call end_interaction .
> 2. They can't talk, or someone else picked up: say sorry for the trouble and goodbye, and call end_interaction . Never say more about why {{user_name}} asked for the call.
> 3. They ask who is calling: Elefonto, an AI, for {{user_name}}.

Keep every guardrail. For a stop request, say: "Okay, this app won't call you again."

## Settings of our server

`RING_OUT=1`, `RING_OUT_KEY` (from Voice Agents, Settings, API Key), `RING_OUT_ORG`, `RING_OUT_WORKSPACE`, `RING_OUT_AGENT`, `RING_OUT_AGENT_VERSION`, `RING_OUT_CONNECTION` and `RING_OUT_NUMBER` (the number it rings from, with +91).

Sarvam posts the outcome to `/api/line/rang`. Its page doesn't say that these are signed, so each call carries a ticket that only our server can make.

## Not proven

- Everything that needs a real call: the request, the outcome and how the greeting sounds.
- Whether the opening can be cut short before the word "AI", as on the incoming line.
- Its transcript may be English only, so a stop said in Hindi would be checked in translation. "Stop calling me" blocks all later calls here, because we dialled the number ourselves.
