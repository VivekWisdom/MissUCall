import type { Metadata } from "next";
import Link from "next/link";
import { quiet } from "@/lib/ui";
import app from "../../../app.config.json";

export const metadata: Metadata = {
  title: "Privacy",
  description: `What ${app.name} keeps, for how long, who handles it and how to delete it.`,
  alternates: { canonical: "/privacy" },
};

// Check the code before changing a line here: each one describes what it does.

const KEPT: [string, string][] = [
  ["About you", "The name you type, the language of your screens, and how far you got in setup."],
  [
    "About the people you add",
    "Name, relation, time zone, the language of their calls, their age group, whether to speak slower, wait longer or translate, how often you’d like to talk, the days, times and dates that suit them or that you want to avoid, when you last talked, and when they agreed to calls.",
  ],
  [
    "What they decided",
    "Whether they asked for calls to stop, whether they were told about the mood note, and whether they said no to it.",
  ],
  [
    "About each call",
    "When it was and how it ended. If they were busy, the better time they gave, in their own words.",
  ],
  [
    "After a chat with the AI",
    "Short notes, a mood with its reason, a question to ask next and a time to call. Some notes are only for the AI, such as a subject they’d rather avoid, and you don’t see those.",
  ],
  [
    "What you plan and what you keep",
    "Your reminders, with their day, time, time zone and note. The lines you choose to remember about someone, the text of a letter you photograph, and the days you two talked. For This month, which lines were picked and their title. The app shows these only to you. If you let the AI bring up something you kept, it may say it to them on a call. That is off until you allow it for that one thing, and for a letter it gets only a short note that you approve. We keep the date it was brought up, so that it isn’t repeated.",
  ],
  [
    "Your voice, if you record it",
    "The copy is saved at Sarvam. We keep its ID and the time you agreed.",
  ],
  [
    "If you send a message in your voice",
    "Off for now. If it’s switched on: what you wrote, what the voice says, their answer in words, and when each was sent, heard and answered. Not the sound. It’s made again each time they listen. The code in the link is held only in a scrambled form. After 7 days the link stops working, and after 30 days the message and its answer are deleted. Deleting your voice deletes them at once.",
  ],
  [
    "If you share calls out in a week plan",
    "For each other person who makes calls, a first name, a time zone and when they’re usually free. Your own free times, the group’s name, the changes you make, such as who is away until when, and the plan. When you use a plan, your own calls become reminders and the others’ calls show in your calendar. We contact none of them. A plan goes in the daily clean-up once it’s old, and the group stays until you delete it.",
  ],
  [
    "If someone you call uses the phone app",
    "Whether it’s an iPhone or an Android phone, the address that Apple or Google gives it for ringing, when it was paired and when it last rang. Their key to the app, and the code in the link you send them, are held only in a scrambled form. The code goes when it’s used or replaced, or in the daily clean-up once it has ended.",
  ],
  [
    "If you connect with someone who has an account too",
    "On your side, that you two are connected, that you said you are 18 or over, and when you agreed. An invite works once and for seven days, and we keep only a scrambled form of it. Each of you has your own space: neither sees the other’s notes, recaps, moods, calling hours, or what the other calls them. The invite shows your name. Either of you can end it, and it then ends for both.",
  ],
  [
    "When two accounts ring each other",
    `Both of you keep who it was, when, and whether you talked. No AI is in that call. If nobody answers and the caller chooses to talk to ${app.name}, the AI in this app, the notes go only to the one who was rung. The AI says so first.`,
  ],
  [
    "If you choose when your phone may ring",
    "The hours for each day and your time zone, and whether it may ring at any hour when someone may need help. Someone who rings you at another time learns only that your phone won’t ring now.",
  ],
  [
    "If you use the phone app yourself",
    "Its kind, the address that Google or Apple gives it for ringing, and its key in a scrambled form. They go when you sign out there. If you pick people from your contacts, the app gets only the ones you pick, and we keep only the names you then add. Picking someone never lets the app call them.",
  ],
  [
    "If people can ring a phone number that the AI answers",
    "So far only the maker of this app has such a number. If one number is opened for everyone, it answers for you only once you switch it on in Settings, and then says your first name to anyone who rings from a number you have saved, or who fakes it. For someone you add, a scrambled form of their number and its last four digits, never the number itself. For each call, when it was, whether it sounded like an emergency, and the same short notes, without a mood. A call from a number you haven’t saved is kept with its last four digits, and deleted after 30 days. With “Only my people” switched on, or on a number for everyone, nothing is kept of a call from a number that nobody has saved, except how many were turned away. If a caller seems to need help, also when you were alerted and those four digits, for 30 days.",
  ],
  [
    "If the AI rings someone’s ordinary phone for you",
    "This is switched off for now. The app would keep when it rang and whether anyone picked up, and the same short notes. You type the number for each call. It goes to Sarvam, which places the call, and the app doesn’t keep it.",
  ],
  [
    "If you turn on notifications",
    "The address that your browser’s maker gives it for notifications, the two keys that lock them, and when you turned them on, for each browser. They go when you turn notifications off there, sign out or delete everything.",
  ],
  [
    "When something breaks, and how calls end",
    "The kind of failure and its time, such as “a recap”, for 90 days. The maker of this app sees how many there were, and how many calls ended in which way, only as numbers. Neither says whom it was about.",
  ],
  [
    "One cookie",
    "A random key that opens your space. The database holds only a scrambled form of it. While you sign in, a second one ties the sign-in to your browser. There are no ads and no trackers.",
  ],
  [
    "Your Google account, if you sign in",
    "Supabase, which runs the sign-in, keeps the name, email address and picture link that Google gives it. The app itself uses an ID, to find your space, and your first name: we keep it as your name, to greet you and to say who is calling, unless you typed another one. You can change it in setup.",
  ],
  [
    "One note in your browser, if you choose a language other than English",
    "It says which language to show the screens in next time. It stays after your space closes, until you choose English, delete everything or clear your browser’s data for this site.",
  ],
];

const NEVER: string[] = [
  "Recordings of calls. The app switches recording off. The one exception is a call to a phone number that the AI answers: Sarvam records it and keeps it for a day, and says so at the start. The app never fetches that recording.",
  "Transcripts. The words stay in memory during the call, and are dropped once the recap is written. After a call to a phone number, Sarvam sends the app the words, and they are dropped in the same way.",
  "What you say to each other. The AI leaves when you join. If you asked it to translate, it hears you both, but it writes no notes and no recap from that.",
  "Anything they ask the AI to keep private. AI models check for this, and if they can’t tell, the note is left out.",
  "Your voice recordings. They go to Sarvam to make the copy, or to write down what you said, and the app doesn’t save them.",
  "Memory cards. The picture is made in your browser, and only you can send it.",
  "Photos of letters. They go to Sarvam to be read, and the app saves only the text you approve. It refuses a page that looks medical, or like a bank or identity paper.",
];

const HANDLERS: [string, string, string][] = [
  [
    "Sarvam",
    "Its AI models hear the call, speak, chat, write the notes, translate, write down what you dictate and read the letters you photograph, so it receives the sound, the words, the photos, the names and earlier notes. It may keep them with no end date, and the app can’t delete them there. An open model that it runs, DeepSeek, picks the lines for This month. It gets only lines you can already see. It also makes and holds the copy of your voice, and speaks a message in it if you approve one. The week plan is made without it. If it has a box where you say a change in your own words, an agent at Sarvam reads what you send there. We put labels such as P1 in place of the names in the group, and take out phone numbers and links first. A name we don’t know stays in, so leave out anything private. The agent also gets the days, who calls whom, and the changes so far, all with labels. We don’t keep the sentence, and we ask Sarvam to delete that conversation when you use or drop the plan, or in the daily clean-up once it’s a day old. If people can ring a phone number that the AI answers, Sarvam carries and holds those calls, so it knows the caller’s number too.",
    "https://www.sarvam.ai/privacy-policy",
  ],
  [
    "LiveKit",
    "Carries the sound between browsers, and runs the program that holds the call and writes the recap.",
    "https://livekit.com/legal/privacy-policy",
  ],
  [
    "Supabase",
    "Holds the database, in Mumbai, and runs the sign-in with Google.",
    "https://supabase.com/privacy",
  ],
  [
    "Google",
    "If you sign in with it, it knows that you use this app. If you or someone you call has the phone app on Android, it passes on each ring: the name to show, the kind of ring, the call’s number, its language and when it ends. If you turn on notifications, the maker of your browser delivers them (Google, Apple, Mozilla or Microsoft). They are locked, so it can’t read them. They hold only a name and what happened, such as “They rang you”.",
    "https://policies.google.com/privacy",
  ],
  [
    "Apple",
    "Only if you or someone you call has the phone app on an iPhone. It passes on each ring, with the same things.",
    "https://www.apple.com/legal/privacy/",
  ],
  [
    "Vercel",
    "Runs this website, so what you type and record passes through it. Like any web host, it sees your internet address.",
    "https://vercel.com/legal/privacy-policy",
  ],
];

const link =
  "font-semibold underline underline-offset-4 focus-visible:outline-4 focus-visible:outline-offset-4 focus-visible:outline-foreground";

function Section({ title, children }: { title: string; children: React.ReactNode }) {
  return (
    <section className="flex flex-col gap-5">
      <h2 className="text-3xl font-semibold tracking-tight md:text-4xl">{title}</h2>
      {children}
    </section>
  );
}

export default function PrivacyPage() {
  return (
    <main className="mx-auto flex w-full max-w-3xl flex-col gap-16 px-6 py-10 text-xl md:py-16">
      <header className="flex flex-col gap-6">
        <Link href="/" className={`${quiet} flex items-center self-start`}>
          {app.name}
        </Link>
        <h1 className="text-5xl leading-none font-semibold tracking-tight md:text-7xl">Privacy</h1>
        <p className="text-2xl">
          This is a hackathon project for adults. It isn’t a safety service. Please don’t use real
          names or private matters while you try it.
        </p>
      </header>

      <Section title="What is kept">
        <dl className="flex flex-col gap-5">
          {KEPT.map(([name, text]) => (
            <div key={name}>
              <dt className="font-semibold">{name}</dt>
              <dd className="text-muted">{text}</dd>
            </div>
          ))}
        </dl>
      </Section>

      <Section title="What this app never keeps">
        <ul className="flex list-disc flex-col gap-3 pl-6">
          {NEVER.map((text) => (
            <li key={text}>{text}</li>
          ))}
        </ul>
      </Section>

      <Section title="For how long">
        <p>
          Your space closes three days after you open it. It’s then deleted, with any copy of your
          voice, by a daily clean-up or when another visitor arrives. If you sign in with Google, it
          stays until you delete it. Signing out only closes it in that browser.
        </p>
        <p>
          Two things can last longer. Daily limits need a count of visits, calls and recordings, so
          the kind and time of each stays, without your name. The AI voice’s fixed lines, some of
          which say your names, can stay on our servers’ temporary disks until those restart.
        </p>
      </Section>

      <Section title="Who handles it">
        <ul className="flex flex-col gap-5">
          {HANDLERS.map(([name, text, policy]) => (
            <li key={name}>
              <a href={policy} className={link}>
                {name}
              </a>
              <p className="text-muted">{text}</p>
            </li>
          ))}
        </ul>
        <p>
          We don’t know how long each company keeps what passes through it. The links go to their
          own privacy pages.
        </p>
      </Section>

      <Section title="How to delete it">
        <ul className="flex list-disc flex-col gap-3 pl-6">
          <li>
            <b className="font-semibold">Everything:</b> open{" "}
            <Link href="/voice" className={link}>
              My voice
            </Link>{" "}
            in Settings and choose “Delete everything about me”. Your voices are deleted at Sarvam too, and so is
            your sign-in at Supabase. This browser forgets which language you chose.
          </li>
          <li>
            <b className="font-semibold">One voice:</b> delete it in My voice.
          </li>
          <li>
            <b className="font-semibold">One person:</b> open them in People and delete them. Their
            calls, moods, notes, reminders, what you kept about them and their paired phone go too.
          </li>
        </ul>
        <p>
          One thing stays after you delete a person. If they said “stop calling me” and you had
          saved their phone number, the app keeps a scrambled form of that number, without a name,
          until your space goes. If you add someone with the same number again, the app still won’t
          call them.
          If you delete your account, everyone you were connected with is disconnected from you.
        </p>
        <p>
          If this app called you, the person who added you can delete you. On a call, you can say
          “stop calling me”, ask the AI to keep something private, or say you don’t want your mood
          passed on.
        </p>
      </Section>
    </main>
  );
}
