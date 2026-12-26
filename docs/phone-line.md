# The phone line: two numbers on Sarvam Voice Agents

Decided on 26 December 2026. Facts about Sarvam come from its docs, read that day. Anything marked **test** isn't proven yet.

## Number 1: the AI answers when you can't (building now)

1. Someone calls your usual number. If you don't pick up, your mobile network forwards the call to the rented number. They can also dial that number directly.
2. A fixed greeting says that it is an AI and that the call is recorded.
3. An adult on your list can chat and leave a message. Anyone else can only leave a message.
4. Sarvam sends us the transcript. It goes through the same privacy checks as every recap, and is then dropped.
5. You see the summary in the app. "Stop calling me" blocks our calls to them, and an emergency goes to the top of Today.

**Limits**
- The AI never reads out earlier notes, because a caller's number can be faked. No mood is noted.
- We keep a scrambled form of each number and its last four digits, never the number itself.
- Forwarding sends every missed call here, strangers too. The operator may charge for it.
- The caller's own number survived forwarding in the user's test on 26 December (one phone, one operator). Where it doesn't, everyone counts as a stranger.

## Number 2: the AI rings you back (after the hackathon)

1. After a call on number 1, the AI rings you: "Mammi called and is free at 7. Shall I connect you now?"
2. If you say yes, it transfers you to her, so a message becomes a real conversation.

**Before building:** ask Sarvam whether India's rules on automated calls cover this, and test what you hear if she doesn't pick up. Number 1 may be able to make these calls too. If so, cancel the second number.

## Does ringing out need another number?

Read on 26 December 2026. **No, not technically.** Sarvam lets one rented number both answer and ring out ([numbers](https://docs.sarvam.ai/voice-agents/deploy/telephony/manage-numbers.md)).

- **Cost:** a second one is ₹59 for 30 days, from the 11, 79 or 80 series, after an identity check. Calls cost ₹3.50 a minute and ₹0.20 for each 30 seconds ([prices](https://docs.sarvam.ai/voice-agents/pricing.md)).
- **Why take one anyway:** if people mark the calls as spam, the number that family rings isn't harmed.
- **140 and 1600** are for promotional calls, and for service, transactional and government calls. A call to one's own family seems to be neither.
- **Law first.** Since 18 September 2026, whoever makes calls by software or with an artificial voice must tell the phone company beforehand, with the numbers used, or the calls count as spam ([TRAI](https://www.trai.gov.in/sites/default/files/2026-09/PR_No119of2026.pdf)). It doesn't say whether private calls to family are covered. Sarvam leaves this to its customers ([campaigns](https://docs.sarvam.ai/voice-agents/deploy/campaigns/create-campaign.md)). So **ask Sarvam to declare the number before the first call.**

## Compared with LiveKit

| | LiveKit (now) | Voice Agents |
|---|---|---|
| How they reach you | A link, open for an hour | An ordinary phone number, any time |
| Who starts the call | You | They do, or the AI (number 2) |
| Opening in your cloned voice | Yes | **Lost.** Enterprise customers only |
| Both of you in one browser call | Yes | **Lost.** Transfers work on phone calls only |
| You don't join, so the AI carries on | Yes | **Lost after a transfer** (test). Forwarding avoids the need |
| Live translation between you | Yes | **Lost** |
| Nothing recorded | Yes | **Lost.** Recorded by default, kept for at least a day |
| Prism checks every reply during the call | Yes | **Lost.** The agent's instructions act during the call; Prism checks afterwards |
| Our code decides every step | Yes | **Partly lost.** Sarvam's model runs the chat |
| Recap, privacy checks, calendar, thread | Yes | Kept |
| Cost before GST | About ₹15 for 10 minutes (estimate) | About ₹39 for 10 minutes, and ₹59 per number for 30 days |

**What we gain:** no link, no app, works on any phone, one supplier and one bill.

## Leaving LiveKit

Both run side by side until the hackathon entry is in. After that, LiveKit can go if the number becomes the main way in, and if losing the lines above is acceptable. Until recording can be switched off, the number is only for made-up callers and the user's own phone.

## Sources

[Incoming calls](https://docs.sarvam.ai/voice-agents/deploy/inbounds.md) · [Transfers](https://docs.sarvam.ai/voice-agents/build/tools/call-transfer.md) · [Recordings](https://docs.sarvam.ai/voice-agents/monitor/call-recordings.md) · [Data kept](https://docs.sarvam.ai/api/platform/data-retention.md) · [Voices](https://docs.sarvam.ai/voice-agents/build/voice-language.md) · [Prices](https://docs.sarvam.ai/voice-agents/pricing.md)
