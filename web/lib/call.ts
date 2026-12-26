import { type RemoteTrack, Room, RoomEvent, Track } from "livekit-client";

export type Access = { url: string; token: string };

export type CallStatus = {
  state:
    | "waiting"
    | "opening"
    | "checking_them"
    | "checking_me"
    | "connected"
    | "translating"
    | "companion"
    | "sharing"
    | "wrap_up"
    | "ended"
    /** They were told to call 112. The AI has gone, and the line stays open for the user. */
    | "help";
  outcome?: string | null;
  note?: string | null;
  seconds_left?: number | null;
};

/** True when the browser refused the microphone, as opposed to a call failure. */
export function isMicrophoneDenied(error: unknown) {
  return error instanceof DOMException && error.name === "NotAllowedError";
}

type Handlers = {
  onAudio?: () => void;
  onStatus?: (status: CallStatus) => void;
  /** Whether the AI is in the room right now, taken from the room itself. */
  onAi?: (present: boolean) => void;
  /** Whether the other person is here, who is never the AI. */
  onOther?: (present: boolean) => void;
  /** What the other person just said, in this one's language. */
  onCaption?: (text: string) => void;
  onEnd: () => void;
  /** For the person who was called: when they may need help, stay a while even if alone. */
  waitsForHelp?: boolean;
};

// How long to wait alone in a call before hanging up, so a brief dropout doesn't end it.
const ALONE_MS = 4000;
// How long the line stays open for the user after someone was told to call 112.
const HELP_MS = 5 * 60_000;

const CAPTION_TOPIC = "caption"; // as in rooms.py
// Under the translation the other voice is still there, but low. iPhones ignore this.
const UNDER = 0.2;

/** Send the interpreter away. Either of the two may. */
export async function talkWithoutAi(id: string) {
  const path = `/api/calls/${encodeURIComponent(id)}/no-translation`;
  const response = await fetch(path, { method: "POST" });
  if (!response.ok) throw new Error("the AI could not be sent away");
}

/** Join a call with the microphone on, playing everyone else's audio. */
export async function joinCall({ url, token }: Access, handlers: Handlers) {
  const room = new Room({
    audioCaptureDefaults: {
      echoCancellation: true,
      noiseSuppression: true,
      autoGainControl: true,
    },
  });
  let alone: ReturnType<typeof setTimeout> | undefined;
  let openUntil = 0;

  const elements = new Map<RemoteTrack, { element: HTMLMediaElement; isAi: boolean }>();
  let status: CallStatus | null = null;
  const setVolumes = () => {
    for (const { element, isAi } of elements.values()) {
      element.volume = status?.state === "translating" && !isAi ? UNDER : 1;
    }
  };
  const checkAi = () => {
    const others = [...room.remoteParticipants.values()];
    handlers.onAi?.(others.some((person) => person.isAgent));
    handlers.onOther?.(others.some((person) => !person.isAgent));
  };
  const hangUp = () => {
    const left = openUntil - Date.now();
    if (left > 0) alone = setTimeout(hangUp, left);
    else void room.disconnect();
  };

  const readStatus = () => {
    if (!room.metadata) return;
    status = JSON.parse(room.metadata) as CallStatus;
    if (handlers.waitsForHelp && status.state === "help") openUntil ||= Date.now() + HELP_MS;
    setVolumes();
    handlers.onStatus?.(status);
  };

  room
    .on(RoomEvent.TrackSubscribed, (track, _publication, person) => {
      if (track.kind !== Track.Kind.Audio) return;
      const element = track.attach();
      element.hidden = true;
      document.body.append(element);
      elements.set(track, { element, isAi: person.isAgent });
      setVolumes();
      handlers.onAudio?.();
    })
    .on(RoomEvent.TrackUnsubscribed, (track) => {
      track.detach();
      elements.get(track)?.element.remove();
      elements.delete(track);
    })
    .on(RoomEvent.RoomMetadataChanged, readStatus)
    .on(RoomEvent.DataReceived, (data, person, _kind, topic) => {
      if (topic !== CAPTION_TOPIC || !person?.isAgent) return;
      handlers.onCaption?.(JSON.parse(new TextDecoder().decode(data)).text);
    })
    .on(RoomEvent.ParticipantConnected, () => {
      clearTimeout(alone);
      checkAi();
    })
    .on(RoomEvent.ParticipantDisconnected, () => {
      checkAi();
      if (room.remoteParticipants.size === 0) {
        alone = setTimeout(hangUp, ALONE_MS);
      }
    })
    .on(RoomEvent.Disconnected, () => {
      clearTimeout(alone);
      elements.forEach(({ element }) => element.remove());
      handlers.onEnd();
    });

  try {
    await room.connect(url, token);
    await room.localParticipant.setMicrophoneEnabled(true);
  } catch (error) {
    room.removeAllListeners();
    await room.disconnect();
    throw error;
  }
  readStatus();
  checkAi();
  return room;
}
