import { type RemoteTrack, Room, RoomEvent, Track } from "livekit-client";
import type { CallStatus } from "../logic/call";
import type { Join } from "../logic/calls";

// These four match web/lib/call.ts.
const ALONE_MS = 4000; // so a brief dropout doesn't end the call
const HELP_MS = 5 * 60_000; // the line stays open after someone was told to call 112
const CAPTION_TOPIC = "caption";
const UNDER = 0.2; // the other voice, under its translation

/** Join a call with only the microphone. Phones play the others by themselves. */
export const joinRoom: Join = async ({ url, token }, events) => {
  const room = new Room({
    audioCaptureDefaults: {
      echoCancellation: true,
      noiseSuppression: true,
      autoGainControl: true,
    },
  });
  let alone: ReturnType<typeof setTimeout> | undefined;
  let openUntil = 0;
  let status: CallStatus | null = null;
  const voices = new Map<RemoteTrack, boolean>(); // and whether each is an AI

  const setVolumes = () => {
    for (const [track, isAi] of voices) {
      if (track.kind !== Track.Kind.Audio) continue;
      (track as RemoteTrack & { setVolume: (volume: number) => void }).setVolume(
        status?.state === "translating" && !isAi ? UNDER : 1,
      );
    }
  };
  const checkAi = () =>
    events.onAi([...room.remoteParticipants.values()].some((person) => person.isAgent));
  const hangUp = () => {
    const left = openUntil - Date.now();
    if (left > 0) alone = setTimeout(hangUp, left);
    else void room.disconnect();
  };
  const readStatus = () => {
    if (!room.metadata) return;
    const before = status;
    status = JSON.parse(room.metadata) as CallStatus;
    // Only for whoever was told so. The one who came to help has nobody else to wait for.
    if (before && status.state === "help") openUntil ||= Date.now() + HELP_MS;
    setVolumes();
    events.onStatus(status);
  };

  room
    .on(RoomEvent.TrackSubscribed, (track, _publication, person) => {
      if (track.kind !== Track.Kind.Audio) return;
      voices.set(track, person.isAgent);
      setVolumes();
      events.onAudio();
    })
    .on(RoomEvent.TrackUnsubscribed, (track) => void voices.delete(track))
    .on(RoomEvent.RoomMetadataChanged, readStatus)
    .on(RoomEvent.DataReceived, (data, person, _kind, topic) => {
      if (topic !== CAPTION_TOPIC || !person?.isAgent) return;
      events.onCaption(JSON.parse(new TextDecoder().decode(data)).text);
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
      events.onEnd();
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
  return {
    leave: () => room.disconnect(),
    setMuted: async (on) => void (await room.localParticipant.setMicrophoneEnabled(!on)),
  };
};
