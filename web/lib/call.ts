import { type RemoteTrack, Room, RoomEvent, Track } from "livekit-client";

export type Access = { url: string; token: string };

export type CallStatus = {
  state:
    | "waiting"
    | "opening"
    | "checking_them"
    | "checking_me"
    | "connected"
    | "companion"
    | "sharing"
    | "wrap_up"
    | "ended";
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
  onEnd: () => void;
};

// How long to wait alone in a call before hanging up, so a brief dropout doesn't end it.
const ALONE_MS = 4000;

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

  const elements = new Map<RemoteTrack, HTMLMediaElement>();
  const checkAi = () => {
    handlers.onAi?.([...room.remoteParticipants.values()].some((person) => person.isAgent));
  };

  const readStatus = () => {
    if (room.metadata) handlers.onStatus?.(JSON.parse(room.metadata));
  };

  room
    .on(RoomEvent.TrackSubscribed, (track) => {
      if (track.kind !== Track.Kind.Audio) return;
      const element = track.attach();
      element.hidden = true;
      document.body.append(element);
      elements.set(track, element);
      handlers.onAudio?.();
    })
    .on(RoomEvent.TrackUnsubscribed, (track) => {
      track.detach();
      elements.get(track)?.remove();
      elements.delete(track);
    })
    .on(RoomEvent.RoomMetadataChanged, readStatus)
    .on(RoomEvent.ParticipantConnected, () => {
      clearTimeout(alone);
      checkAi();
    })
    .on(RoomEvent.ParticipantDisconnected, () => {
      checkAi();
      if (room.remoteParticipants.size === 0) {
        alone = setTimeout(() => void room.disconnect(), ALONE_MS);
      }
    })
    .on(RoomEvent.Disconnected, () => {
      clearTimeout(alone);
      elements.forEach((element) => element.remove());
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
