"use client";

import { useEffect, useRef, useState } from "react";

type State = "none" | "loading" | "ready" | "playing";

/**
 * One sound with no way to skip through it. `heard` is true once it has played to its end.
 * `ready` means that the browser wants another press before it plays, as Safari does after a wait.
 */
export function useClip() {
  const audio = useRef<HTMLAudioElement | null>(null);
  const turn = useRef(0); // a sound that arrives after `clear` is not the one they want
  const [state, setState] = useState<State>("none");
  const [heard, setHeard] = useState(false);

  function drop() {
    turn.current += 1;
    audio.current?.pause();
    if (audio.current) URL.revokeObjectURL(audio.current.src);
    audio.current = null;
  }

  useEffect(() => drop, []);

  /** `load` is called only for the first press. It gives a URL that this then owns. */
  async function play(load: () => Promise<string>) {
    const mine = turn.current;
    if (!audio.current) {
      setState("loading");
      let url: string;
      try {
        url = await load();
      } catch (error) {
        if (mine === turn.current) setState("none");
        throw error;
      }
      if (mine !== turn.current) return URL.revokeObjectURL(url);
      audio.current = new Audio(url);
      audio.current.onended = () => {
        setHeard(true);
        setState("ready");
      };
      // Another app or a call can stop it before the end.
      audio.current.onpause = () => setState("ready");
    }
    audio.current.currentTime = 0;
    try {
      await audio.current.play();
      if (mine === turn.current) setState("playing");
    } catch {
      if (mine === turn.current) setState("ready");
    }
  }

  function clear() {
    drop();
    setState("none");
    setHeard(false);
  }

  return { state, heard, play, clear, stop: () => audio.current?.pause() };
}
