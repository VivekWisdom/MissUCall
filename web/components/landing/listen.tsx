"use client";

import { useEffect, useRef, useState } from "react";
import { Cup } from "./string-phone";

const FILE = "/example-opening.mp3";
const WAVE = `M0 0 ${Array.from({ length: 10 }, (_, n) => `Q${n * 10 + 5} ${n % 2 ? -100 : 100} ${n * 10 + 10} 0`).join(" ")}`;

/** Plays the example opening down the string. Nothing plays or loads until it is pressed. */
export function Listen() {
  const audio = useRef<HTMLAudioElement>(null);
  const [playing, setPlaying] = useState(false);
  const [failed, setFailed] = useState(false);

  // Next keeps this page alive after leaving it, so stop the sound then.
  useEffect(() => {
    const sound = audio.current;
    return () => sound?.pause();
  }, []);

  function toggle() {
    const sound = audio.current;
    if (!sound) return;
    if (playing) return sound.pause();
    setFailed(false);
    sound.currentTime = 0;
    sound.play().catch((error) => setFailed(error.name !== "AbortError"));
  }

  return (
    <div className="flex flex-col gap-8">
      <div aria-hidden className="on-dark flex items-center text-background">
        <Cup className="w-14 md:w-24" />
        <span className="relative block h-0 flex-1">
          <svg
            viewBox="0 0 100 100"
            preserveAspectRatio="none"
            data-playing={playing}
            className="humming absolute inset-x-0 top-0 h-4 w-full overflow-visible"
          >
            <path d={WAVE} className="thread-core" />
            <path d={WAVE} className="thread-twist" />
          </svg>
        </span>
        <Cup flip className="w-14 md:w-24" />
      </div>
      <audio
        ref={audio}
        src={FILE}
        preload="none"
        onPlay={() => setPlaying(true)}
        onPause={() => setPlaying(false)}
        onEnded={() => setPlaying(false)}
      />
      <button
        type="button"
        onClick={toggle}
        className="flex min-h-16 w-full items-center justify-center gap-4 rounded-full bg-background px-10 text-2xl font-semibold text-foreground focus-visible:outline-4 focus-visible:outline-offset-4 focus-visible:outline-background sm:w-auto sm:self-start"
      >
        <svg viewBox="0 0 20 20" aria-hidden className="w-5" fill="currentColor">
          <path d={playing ? "M3 3h14v14H3z" : "M4 1.5v17L18.5 10z"} />
        </svg>
        {playing ? "Stop" : "Hear it"}
      </button>
      {failed && (
        <p role="alert" className="text-xl">
          The sound didn’t play. Try again in a moment.
        </p>
      )}
      <noscript>
        <audio controls preload="none" src={FILE} className="w-full" />
      </noscript>
    </div>
  );
}
