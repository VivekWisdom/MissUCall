"use client";

import { Room, RoomEvent, Track } from "livekit-client";
import { useEffect, useRef, useState } from "react";

type Status = "ready" | "connecting" | "live" | "ended" | "blocked" | "failed";

const MESSAGE: Record<Status, string> = {
  ready: "आपके लिए एक कॉल है",
  connecting: "जोड़ रहे हैं…",
  live: "बात कीजिए, हम सुन रहे हैं",
  ended: "कॉल पूरी हुई। धन्यवाद।",
  blocked: "माइक्रोफ़ोन चालू कीजिए, फिर दोबारा दबाइए",
  failed: "कॉल नहीं जुड़ी। दोबारा कोशिश कीजिए।",
};

export function CallScreen() {
  const [status, setStatus] = useState<Status>("ready");
  const roomRef = useRef<Room | null>(null);
  const audioRef = useRef<HTMLDivElement>(null);

  useEffect(() => () => void roomRef.current?.disconnect(), []);

  async function answer() {
    setStatus("connecting");
    const room = new Room({
      audioCaptureDefaults: {
        echoCancellation: true,
        noiseSuppression: true,
        autoGainControl: true,
      },
    });
    roomRef.current = room;

    room.on(RoomEvent.TrackSubscribed, (track) => {
      if (track.kind !== Track.Kind.Audio) return;
      audioRef.current?.append(track.attach());
      setStatus("live");
    });
    room.on(RoomEvent.TrackUnsubscribed, (track) => {
      track.detach().forEach((element) => element.remove());
    });
    room.on(RoomEvent.Disconnected, () => {
      if (roomRef.current !== room) return;
      roomRef.current = null;
      setStatus("ended");
    });

    try {
      const response = await fetch("/api/calls", { method: "POST" });
      if (!response.ok) throw new Error("call was not created");
      const { url, token } = await response.json();
      await room.connect(url, token);
      await room.localParticipant.setMicrophoneEnabled(true);
    } catch (error) {
      roomRef.current = null;
      await room.disconnect();
      const denied = error instanceof DOMException && error.name === "NotAllowedError";
      setStatus(denied ? "blocked" : "failed");
    }
  }

  const inCall = status === "connecting" || status === "live";

  return (
    <main className="mx-auto flex w-full max-w-md flex-1 flex-col items-center justify-between px-6 py-14 text-center">
      <div className="flex flex-1 flex-col justify-center gap-4">
        <h1 aria-live="polite" className="text-4xl leading-snug font-semibold text-balance">
          {MESSAGE[status]}
        </h1>
        {status !== "ended" && (
          <p className="text-2xl text-muted">इस कॉल में एक AI आपसे बात करेगा</p>
        )}
      </div>
      <button
        type="button"
        onClick={inCall ? () => void roomRef.current?.disconnect() : answer}
        className={`min-h-20 w-full rounded-full px-8 text-3xl font-semibold text-white focus-visible:outline-4 focus-visible:outline-offset-4 focus-visible:outline-foreground ${
          inCall ? "bg-danger" : "bg-accent"
        }`}
      >
        {inCall ? "फ़ोन रखें" : status === "ready" ? "बात करें" : "फिर से बात करें"}
      </button>
      <div ref={audioRef} hidden />
    </main>
  );
}
