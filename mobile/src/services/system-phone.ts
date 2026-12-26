import * as system from "expo-callkit-telecom";
import type { Phone } from "../logic/calls";

const SPEAKER = "builtInSpeaker";

async function details(id: string) {
  const session = await system.getActiveCallSession();
  return session?.id === id ? (session.incomingCallEvent ?? null) : null;
}

/** CallKit and Telecom, through expo-callkit-telecom. */
export const systemPhone: Phone = {
  listen: (events) => {
    system.addIncomingCallReportedListener(async ({ id, meta }) =>
      events.onRing(id, await details(id), Date.parse(meta.timestamp)),
    );
    system.addCallAnsweredListener(async ({ id, requestId }) =>
      events.onAnswered(id, await details(id), requestId),
    );
    system.addOutgoingCallStartedListener(({ id }) => events.onCallingBack(id));
    system.addCallEndedListener(({ id }) => events.onOver(id));
    system.addReportedCallEndedListener(({ id }) => events.onOver(id));
    system.addSetMutedActionListener(({ isMuted }) => events.onMuted(isMuted));
    system.addAudioRouteChangedListener(({ currentRoute }) =>
      events.onSpeaker(currentRoute.outputs.some(({ portType }) => portType === SPEAKER)),
    );
  },
  answer: (id) => system.answerCall(id),
  callBack: ({ userName }) =>
    system.startOutgoingCall(
      { id: userName, displayName: userName },
      { hasVideo: false, supportsHolding: false, supportsDTMF: false },
    ),
  connected: (id, requestId) =>
    requestId
      ? system.fulfillIncomingCallConnected(requestId)
      : system.reportOutgoingCallConnected(id),
  hangUp: (id) => system.endCall(id),
  over: (id, why) => system.reportCallEnded(id, why),
  setMuted: (id, on) => system.setMuted(id, on),
  setSpeaker: (on) => system.setAudioSessionPortOverride(on),
};
