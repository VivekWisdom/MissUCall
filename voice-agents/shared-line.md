# The newer agent: turning callers away, and one number for everyone

**Built on our server, not on the live agent, and not tried on a real call.** Until the steps here are done, leave `LINE_CLOSES` and `LINE_SHARED` out of `.env` and Vercel. The owner's line then works exactly as before.

| Setting | What it allows |
|---|---|
| `LINE_CLOSES=1` | The agent below is live, so it can turn someone away. "Only my people" appears in the owner's Settings, switched off |
| `LINE_SHARED=1` | One number for everyone. Needs `LINE_CLOSES`. Everyone, the owner too, first switches it on in their own Settings |
| `LINE_NUMBER` | The number that Settings shows to those who switched it on |

**Don't open it to everyone yet.** Sarvam keeps every call for at least a day, and we can't switch that off. Until we can, only made-up callers and the owner's phones may ring it.

## Who gets the message

| The caller's number is saved | What happens |
|---|---|
| By one user who switched it on | The greeting says who gets the message |
| By two to four | Elefonto asks who the call is for. It offers only first names. Without a clear answer nobody gets a message, but a stop or an emergency counts for each of them |
| By more, or two of the names sound alike | A fixed sentence. Someone could save your mother's number and call themselves by your name, so a message is lost rather than given to them |
| By nobody, or it is hidden | A fixed sentence with 112, and nothing is kept |

Anyone can fake a number. Whoever does hears first names of the users who saved it, and nothing else.

## 1. Variables

| Name | Default on the owner's line | Default on the shared line |
|---|---|---|
| `mode` | `message` | `closed` |
| `user_name` | the owner's first name | empty |
| `says_hi`, `says_en` | the sentence "one" below, with the owner's name | the sentence "unclear" below |
| `choices` | empty | empty |
| `for_whom` | empty | empty. An **output** variable, filled in at the end of the call: "The number in front of the name in `choices` that the caller said this call is for. Only the digit. Empty if they didn't say or it isn't clear." |

The on-start tool saves every field of the answer into the variable of the same name. The finished call has to carry the variables (`final_agent_variables`). Without them nobody on the shared line gets a message.

## 2. Greeting

**Hindi**

नमस्ते! मैं एलेफ़ोंटो हूँ, एक AI। यह कॉल रिकॉर्ड होगी। {{says_hi}}

**English**

Hello! I'm Elefonto, an AI. This call is recorded. {{says_en}}

The sentences are in `SAYS` in `core/incoming.py`.

## 3. Instructions

Use [instructions.md](instructions.md), and add this before "Steps in mode message":

> ### Steps in mode choose
> The greeting asked who this call is for. The names are: {{choices}}. In this mode "{{user_name}}" is empty: wherever these instructions name that person, use the name the user chose.
> 1. If the answer isn't clearly one of these names, ask once more, with only these names. If it still isn't clear, say you can't take a message and to try again later, then call end_interaction .
> 2. Once they chose, say "Okay, for" and that name, and ask what they would like to say. Then follow the steps in mode message.
> Never say why someone is or isn't among the names. Never add a name.
>
> ### Steps in mode closed and in mode full
> The greeting already said that no message can be taken. Whatever the user says, say goodbye in a few words and call end_interaction . Take no message and promise nothing. In an emergency, say only to hang up and call 112 now, never that anyone will be alerted.

## 4. Try it before switching on

1. In Sarvam's text chat, with made-up names: one name, two names, an unclear answer, closed, full, and an emergency in each.
2. One real call from the owner's phone in each mode.
3. Put the server online with its migration (`20261227094000_shared_line.sql`), then the agent, then `LINE_CLOSES`. `LINE_SHARED` comes last.
