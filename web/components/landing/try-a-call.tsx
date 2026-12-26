"use client";

import { useEffect, useRef, useState } from "react";
import { Held } from "./string-phone";
import { MESSAGE, OPENING, RECAP, STARTS } from "./words";

const focus =
  "focus-visible:outline-4 focus-visible:outline-offset-4 focus-visible:outline-foreground";
const main = `min-h-16 rounded-full bg-foreground px-9 text-2xl font-semibold text-background ${focus}`;
const other = `min-h-16 rounded-full border-2 border-foreground/50 px-9 text-2xl font-semibold ${focus}`;
const title = "text-4xl font-semibold tracking-tight text-balance focus:outline-none md:text-5xl";

type Scene = "sent" | "answered" | "joined" | "busy";

/** Marigold petals, once, when you join. The numbers only spread them out. */
function Petals() {
  return (
    <div aria-hidden className="petals pointer-events-none absolute inset-x-0 top-40 bottom-0 overflow-clip md:top-52">
      {Array.from({ length: 26 }, (_, n) => (
        <span
          key={n}
          className="petal absolute top-0 h-5 w-3.5 rounded-[80%_10%_80%_10%]"
          style={
            {
              left: `${(n * 37) % 100}%`,
              background: ["#f2b134", "#f08a24", "#fdf8f1"][n % 3],
              "--time": `${2.4 + ((n * 7) % 10) / 6}s`,
              "--wait": `${((n * 5) % 12) / 14}s`,
              "--drift": `${((n * 29) % 9) - 4}rem`,
              "--turn": `${((n * 83) % 720) - 360}deg`,
            } as React.CSSProperties
          }
        />
      ))}
    </div>
  );
}

/** A pretend call to press through. Its only sound is the example opening, when they answer. */
export function TryACall() {
  const audio = useRef<HTMLAudioElement>(null);
  const result = useRef<HTMLHeadingElement>(null);
  const drawing = useRef<HTMLDivElement>(null);
  const [scene, setScene] = useState<Scene>("sent");
  const [playing, setPlaying] = useState(false);
  const [line, setLine] = useState(0);
  const [silent, setSilent] = useState(false);

  // Next keeps this page alive after leaving it, so stop the sound then.
  useEffect(() => {
    const sound = audio.current;
    return () => sound?.pause();
  }, []);

  // The button that was pressed is gone, so whoever uses a keyboard goes on from the new heading.
  useEffect(() => {
    if (scene === "sent") return;
    result.current?.focus({ preventScroll: true });
    // The string is what changes, and on a phone the buttons are a long way below it.
    const still = matchMedia("(prefers-reduced-motion: reduce)").matches;
    drawing.current?.scrollIntoView({ behavior: still ? "auto" : "smooth" });
  }, [scene]);

  function answer() {
    setScene("answered");
    setSilent(false);
    setLine(0);
    const sound = audio.current;
    if (!sound) return;
    sound.currentTime = 0;
    sound.play().catch((error) => setSilent(error.name !== "AbortError"));
  }

  function choose(next: Scene) {
    audio.current?.pause();
    setScene(next);
  }

  return (
    <section
      className="stage on-green relative overflow-clip pt-14 pb-16 md:pt-20 md:pb-24"
      data-scene={scene}
      data-playing={playing}
    >
      <audio
        ref={audio}
        src="/example-opening.mp3"
        preload="none"
        onPlay={() => setPlaying(true)}
        onPause={() => setPlaying(false)}
        onEnded={() => setPlaying(false)}
        onTimeUpdate={(event) => {
          const now = event.currentTarget.currentTime;
          setLine(STARTS.findLastIndex((start) => now >= start));
        }}
      />
      <header className="mx-auto max-w-3xl px-6 text-center">
        <h2 className="text-4xl font-semibold tracking-tight md:text-6xl">Try a pretend call</h2>
        <p className="mt-3 text-xl opacity-80">Made-up people, and a stock AI voice.</p>
      </header>
      <div ref={drawing} className="relative mx-auto mt-6 max-w-3xl scroll-mt-4 px-6 md:mt-10">
        <div className="mb-1 flex justify-between text-lg">
          <span>You</span>
          <span>Mammi</span>
        </div>
        <Held
          size="[--cup:3.5rem] [--hang:7rem] [--jumbo:6rem] md:[--cup:5.5rem] md:[--hang:12rem] md:[--jumbo:9rem]"
          you="text-foreground"
          them="text-[#e0ab74]"
        />
      </div>
      {scene === "joined" && <Petals />}

      <div className="mx-auto flex min-h-88 max-w-3xl flex-col items-center gap-6 px-6 pt-8 text-center">
        {scene === "sent" && (
          <>
            <p className="text-2xl text-balance md:text-3xl">
              You’re Rohan. You’ve sent Mammi a link, the way you always message her.
            </p>
            <button type="button" onClick={answer} className={main}>
              Mammi taps it
            </button>
            <p className="text-lg opacity-80">With sound, in Hindi</p>
          </>
        )}

        {scene === "answered" && (
          <>
            <h3 ref={result} tabIndex={-1} className="sr-only">
              Mammi hears
            </h3>
            <div className="flex flex-col gap-3">
              {OPENING.map(([hindi, english], at) => (
                <p
                  key={hindi}
                  className={`flex flex-col transition-opacity ${playing && at !== line ? "opacity-60" : ""}`}
                >
                  <span lang="hi" className="text-2xl leading-tight font-semibold md:text-4xl">
                    {hindi}
                  </span>
                  <span className="text-lg md:text-xl">{english}</span>
                </p>
              ))}
            </div>
            {silent && <p role="alert">The sound didn’t play, but these are the words.</p>}
            <p className="mt-2 text-2xl font-semibold md:text-3xl">
              Mammi is free. You have 25 seconds. Are you?
            </p>
            <div className="flex flex-wrap justify-center gap-4">
              <button type="button" onClick={() => choose("joined")} className={main}>
                Yes!
              </button>
              <button type="button" onClick={() => choose("busy")} className={other}>
                Not now
              </button>
            </div>
          </>
        )}

        {scene === "joined" && (
          <>
            <h3 ref={result} tabIndex={-1} className={title}>
              It’s just the two of you.
            </h3>
            <p className="text-xl text-balance md:text-2xl">
              Jumbo says one line, then leaves. It hears nothing after that.
            </p>
          </>
        )}

        {scene === "busy" && (
          <>
            <h3 ref={result} tabIndex={-1} className={title}>
              Jumbo keeps Mammi company.
            </h3>
            <p className="text-xl text-balance md:text-2xl">
              It’s an AI with its own voice, and says so. It chats, takes a message and asks what it
              may pass on. Then you get a recap:
            </p>
            <dl className="drop-in on-paper w-full max-w-xl -rotate-1 rounded-3xl p-6 text-left md:p-8">
              <dt className="text-lg text-muted">A message for you</dt>
              <dd className="font-display text-3xl leading-tight font-semibold md:text-4xl">
                {MESSAGE}
              </dd>
              {RECAP.map(([name, text]) => (
                <div key={name} className="mt-4">
                  <dt className="text-lg text-muted">{name}</dt>
                  <dd className="text-xl">{text}</dd>
                </div>
              ))}
            </dl>
          </>
        )}

        {(scene === "joined" || scene === "busy") && (
          <div className="flex flex-wrap justify-center gap-4">
            <button
              type="button"
              onClick={() => choose(scene === "joined" ? "busy" : "joined")}
              className={main}
            >
              {scene === "joined" ? "And if you’re busy?" : "And if you’re free?"}
            </button>
            <button type="button" onClick={() => choose("sent")} className={other}>
              Start again
            </button>
          </div>
        )}
      </div>
    </section>
  );
}
