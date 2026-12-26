import { en } from "@/lib/words/en";

/** What the landing page says. Every promise here is held in code and has a test. */

/** "Hindi, English, Bengali" and so on. */
export const callLanguages = new Intl.ListFormat("en-GB").format(
  Object.values(en.callLanguages),
);

/** Hello, as the elephant says it at the top of the page. */
export const HELLOS: [lang: string, word: string][] = [
  ["hi", "नमस्ते!"],
  ["bn", "নমস্কার!"],
  ["en", "Hello!"],
  ["ta", "வணக்கம்!"],
  ["te", "నమస్కారం!"],
  ["kn", "ನಮಸ್ಕಾರ!"],
  ["ml", "നമസ്കാരം!"],
  ["mr", "नमस्कार!"],
  ["gu", "નમસ્તે!"],
  ["pa", "ਸਤ ਸ੍ਰੀ ਅਕਾਲ!"],
  ["or", "ନମସ୍କାର!"],
];

/** The words in example-opening.mp3, as core/openings.py writes them. A test compares the two. */
export const OPENING: [string, string][] = [
  ["नमस्ते मम्मी।", "Hello, Mammi."],
  ["यह रोहन का AI असिस्टेंट है।", "This is Rohan’s AI assistant."],
  ["रोहन को आपकी याद आ रही थी।", "Rohan has been missing you."],
  ["क्या आपके पास कुछ मिनट हैं?", "Do you have a few minutes?"],
];

/** When each of those lines starts in the recording, in seconds. */
export const STARTS = [0, 1.1, 3, 4.6];

/** Made up, in the shape the app really sends. */
export const MESSAGE = "There is a jar of mango pickle put aside for you.";
export const RECAP: [string, string][] = [
  ["Mood, from their words", "Okay. Goes for a short walk with a neighbour every evening."],
  [
    "What they shared",
    "As a girl, shared one umbrella with sister Kamla all monsoon, walking to school.",
  ],
  ["Next time", "Ask how the evening walks are going."],
];

/** The first three are always in view. */
export const PROMISES: [string, string][] = [
  ["It says it’s an AI", "at the start of every call. That line is fixed. No AI writes it or skips it."],
  [
    "Once you join, the AI is gone.",
    "It leaves the call and hears nothing more. It stays only if you asked it to translate, and then it tells you both, keeps nothing, and either of you can send it away.",
  ],
  [
    "Private stays private.",
    "What they ask to keep between them and the AI is left out of your recap and never saved. If it can’t tell, it leaves the note out.",
  ],
  ["Your copied voice says only the opening.", "It never chats."],
  ["Nobody real is called", "until you’ve noted that they agreed."],
  ["It calls real people only from 9 AM to 8 PM", "where they live."],
  ["“Stop calling me” ends all later calls.", "You can’t switch them back on."],
  [
    "Under 18, the AI never chats.",
    "It only connects the two of you, notes no mood, and asks you to check with a parent first.",
  ],
  [
    "Mood comes from words, not tone.",
    "Adults only, and they can say no to it. When unsure, it says so. It’s never a diagnosis.",
  ],
];

export const NOT_YET: [string, string][] = [
  [
    "Their phone doesn’t ring by itself, unless they have our app.",
    "The app is new: we’ve tried it on one Android phone, it isn’t in any store, and there is none for iPhone yet.",
  ],
  [
    "The phone number isn’t open to everyone.",
    "The AI can answer a real number when you can’t pick up. So far only the maker of this app has one. Sarvam records those calls and keeps them for a day.",
  ],
  [
    "Most of the languages are new.",
    "No fluent speaker has checked the calls in any language but Hindi and English, or the screens in any but English. An AI translates the recap notes, so expect mistakes.",
  ],
  [
    "Live translation is new too.",
    "You hear each sentence a second or two late, and it can get things wrong. Best with headphones.",
  ],
  [
    "It may misread handwriting.",
    "We’ve tried mostly made-up letters, and few real ones. Compare the text with the photo.",
  ],
  ["It’s new.", "It hasn’t been tested with many real people, noisy rooms or strong accents."],
  [
    "About one recap in seven has a mistake,",
    "usually a missed note. That’s from our own tests with made-up chats in Hindi, English and Bengali, so expect more in other languages and with real ones.",
  ],
  [
    "It isn’t a safety service.",
    "If someone describes an emergency, it tells them to call 112 and ends the call. You see it only if you have the app open.",
  ],
  ["It can’t check anyone’s age.", "You choose their age group, and it trusts you."],
  ["It can’t check whose voice you record.", "You tick a box and say that it’s yours."],
  [
    "“Stop calling me” is lost if you delete someone",
    "and add them again. Deleting removes everything about them, so the app can’t know that it’s the same person.",
  ],
  ["A space lasts three days unless you sign in.", "Until then it lives in one browser. Clear its cookies and it’s gone."],
];

export const SARVAM: [string, string][] = [
  ["Instant Voice Cloning", "Speaks the opening in your voice, and nothing else."],
  [
    "Saaras v4",
    "Hears what they say in 11 languages, even when Hindi and English are mixed. Also checks your spoken consent before a voice is copied.",
  ],
  [
    "Prism",
    "Reads every reply for “stop calling me”, an emergency or “I’m busy”. Checks each note for anything private, and works out the mood.",
  ],
  [
    "Sarvam 105B",
    "Holds the AI’s side of the chat, then writes the notes for your recap and puts them in your language. Translates between the two of you, if you ask for that.",
  ],
  ["Sarvam Translate", "Puts “call me at seven” into your language."],
  ["Bulbul v4 Flash", "The AI’s voice."],
  [
    "Sarvam Dictate",
    "Writes down a reminder you say aloud, or one thing you want to remember. Nothing is saved until you’ve checked it.",
  ],
  [
    "Document AI",
    "Reads a letter or a recipe from home that you photograph. You correct the text before it’s saved.",
  ],
  [
    "Voice Agents",
    "Answers a phone number when you can’t pick up, takes a message, and chats with people on your list. One number so far.",
  ],
  [
    "Cowork (Managed Agents)",
    "Understands a change to your week plan, such as “Kavya is travelling till Thursday”. It sees labels instead of your group’s names. Our own code makes the plan, and nothing changes until you use it.",
  ],
  [
    "DeepSeek on Token Factory",
    "An open model, running at Sarvam. Picks the moments for This month from lines you can already see, and gives them a title.",
  ],
];
