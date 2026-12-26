import { en } from "@/lib/words/en";

/** What the landing page says. Every promise here is held in code and has a test. */

/** How many languages calls work in. */
export const LANGUAGES = Object.keys(en.callLanguages).length;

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

/** A made-up week. The last day is the one that goes well. */
export const WEEK: [day: string, thought: string][] = [
  ["Mon", "I’ll call Mammi tonight."],
  ["Tue", "The meeting ran late."],
  ["Wed", "She must be asleep by now."],
  ["Thu", "Tomorrow. Definitely."],
  ["Fri", "Groceries, dishes, one more email."],
  ["Sat", "Where did this week go?"],
  ["Sun", "“Beta! You called!”"],
];

export type Moment = { when: string; said: string; answer: string; rest: string };

/** The three that matter most. The README has them all. */
export const PROMISES: Moment[] = [
  {
    when: "Mammi picks up",
    said: "Who is this?",
    answer: "I’m an AI.",
    rest: "It says so at the start of every call. That line is fixed, so no AI can rewrite or skip it.",
  },
  {
    when: "A little later",
    said: "Don’t tell him about my knee.",
    answer: "Then it won’t.",
    rest: "What they ask to keep private is left out of your recap and never saved. If it can’t tell, it leaves the note out.",
  },
  {
    when: "You join",
    said: "Is it still listening?",
    answer: "No, it has left.",
    rest: "It stays only if you asked it to translate. Then it tells you both, and keeps nothing.",
  },
];

export const LIMITS: Moment[] = [
  {
    when: "Someone is in trouble",
    said: "I fell, and I can’t get up.",
    answer: "Call 112 now.",
    rest: "It says that, and tries to alert you. But it can’t send help. It’s company, not a safety service.",
  },
  {
    when: "You read the recap",
    said: "Did it get everything?",
    answer: "Not always.",
    rest: "In our tests with made-up chats, about one recap in seven had a mistake, usually a missed note.",
  },
  {
    when: "Nani prefers Marathi",
    said: "Does it speak my language?",
    answer: `Yes, and ${LANGUAGES - 1} more.`,
    rest: "So far, fluent speakers have checked the calls only in Hindi and English. Expect slips in the others.",
  },
];

/** Where it works today. */
export const PLACES: [where: string, when: string, how: string][] = [
  ["Any browser", "Now", "The people you call need no app and no account. They just open your link."],
  ["Android", "Now, as an early version", "It makes their phone ring like a normal call. It isn’t in the Play Store yet."],
  ["iPhone", "Very soon", "Until the app is here, call links open in the browser."],
];

/** Every AI model runs at Sarvam. The last tile is the part that isn't AI. */
export const TOOLS: [name: string, job: string][] = [
  ["Instant Voice Cloning", "Says hello in your voice"],
  ["Saaras v4", `Listens in ${LANGUAGES} languages`],
  ["Prism", "Checks every reply and note"],
  ["Sarvam 105B", "Chats, and writes the recap"],
  ["Bulbul v4 Flash", "The AI’s own voice"],
  ["Sarvam Translate", "Carries their words into your language"],
  ["Sarvam Dictate", "Writes down what you say"],
  ["Document AI", "Reads letters from home"],
  ["Voice Agents", "Answers a phone number, one so far"],
  ["Cowork", "Understands changes to your week plan"],
  ["Token Factory", "Picks the moments of your month"],
  ["Our own code", "Decides every move in a call"],
];
