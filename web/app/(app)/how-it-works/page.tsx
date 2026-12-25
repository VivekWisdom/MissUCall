import type { Metadata } from "next";
import { heading, hint, title } from "@/lib/ui";

export const metadata: Metadata = { title: "How it works" };

const STEPS: [string, string][] = [
  ["It rings them", "The call opens in a copy of your voice, and says straight away that it’s an AI."],
  ["It checks they’re free", "If they’re busy, it asks for a better time and says goodbye."],
  ["It checks you’re free", "You get 25 seconds to join. Join, and the AI leaves the call."],
  ["Or Meera keeps them company", "She’s an AI with her own voice. She chats, and takes a message."],
  ["You get a recap", "How they seem and why, what they shared, and what to ask next time."],
];

const SARVAM: [string, string][] = [
  ["Instant Voice Cloning", "Speaks the opening in your voice, and nothing else."],
  ["Saaras v4", "Hears what they say, in Hindi mixed with English. Also checks your spoken consent."],
  [
    "Prism",
    "Reads every reply for “stop calling me”, an emergency or “I’m busy”. Checks each note for anything private, and works out the mood.",
  ],
  ["Sarvam 105B", "Holds the chat with them, then writes the notes for your recap."],
  ["Bulbul v4 Flash", "Meera’s voice."],
];

const PROMISES = [
  "Nobody real is called until you’ve noted that they agreed.",
  "It rings only between 9 AM and 8 PM where they live.",
  "“Stop calling me” ends all later calls.",
  "What they ask to keep private is never saved.",
  "This app doesn’t keep recordings or transcripts of calls.",
  "Mood comes from their words, not their tone. It’s never a diagnosis.",
];

function List({ items }: { items: [string, string][] }) {
  return (
    <dl className="flex flex-col gap-4">
      {items.map(([name, text]) => (
        <div key={name}>
          <dt className="text-xl font-semibold">{name}</dt>
          <dd className="text-xl">{text}</dd>
        </div>
      ))}
    </dl>
  );
}

export default function HowItWorksPage() {
  return (
    <>
      <h1 className={title}>How it works</h1>
      <List items={STEPS} />
      <section className="flex flex-col gap-4">
        <h2 className={heading}>What each Sarvam model does</h2>
        <List items={SARVAM} />
        <p className={hint}>
          Every model in a call is Sarvam’s. LiveKit carries the sound, and Supabase keeps the notes.
        </p>
      </section>
      <section className="flex flex-col gap-4">
        <h2 className={heading}>What it promises</h2>
        <ul className="flex list-disc flex-col gap-2 pl-6 text-xl">
          {PROMISES.map((promise) => (
            <li key={promise}>{promise}</li>
          ))}
        </ul>
      </section>
    </>
  );
}
