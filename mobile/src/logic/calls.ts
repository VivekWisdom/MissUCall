import type { Access, Server } from "./api.ts";
import { type Call, type CallEvent, type CallStatus, inCall, next, type Phase, whyNot } from "./call.ts";
import { cameTooLate, type Kind, readRing, type Ring, type SystemCall } from "./ring.ts";

/** What the phone's own call screen tells us. `id` is the phone's name for the call. */
export type PhoneEvents = {
  onRing: (id: string, call: SystemCall | null, rangAt: number) => void;
  onAnswered: (id: string, call: SystemCall | null, requestId: string) => void;
  /** "Talk again" is under way. */
  onCallingBack: (id: string) => void;
  /** Declined, hung up or given up, wherever that was pressed. */
  onOver: (id: string) => void;
  onMuted: (on: boolean) => void;
  onSpeaker: (on: boolean) => void;
};

/** CallKit on an iPhone, Telecom on Android. */
export type Phone = {
  listen: (events: PhoneEvents) => void;
  answer: (id: string) => Promise<void>;
  callBack: (ring: Ring) => Promise<string>;
  /** `requestId` is null when calling back. */
  connected: (id: string, requestId: string | null) => Promise<void>;
  hangUp: (id: string) => Promise<void>;
  /** The call ended, and not because this person hung up. */
  over: (id: string, why: "failed" | "remoteEnded") => Promise<void>;
  setMuted: (id: string, on: boolean) => Promise<void>;
  setSpeaker: (on: boolean) => void;
};

/** The LiveKit room, microphone only. */
export type Line = { leave: () => Promise<void>; setMuted: (on: boolean) => Promise<void> };
export type LineEvents = {
  onAudio: () => void;
  onStatus: (status: CallStatus) => void;
  /** Whether an AI is in the room right now, taken from the room itself. */
  onAi: (here: boolean) => void;
  onCaption: (text: string) => void;
  onEnd: () => void;
};
export type Join = (access: Access, events: LineEvents) => Promise<Line>;

type Needs = {
  phone: Phone;
  join: Join;
  server: Pick<Server, "answer" | "withoutAi" | "answerDirect" | "declineDirect" | "directState">;
  /**
   * The phone rings only for someone who agreed: a paired person for the AI's call, a signed-in
   * account for the rest. Not known at once: it is read from storage.
   */
  mayRing: (kind: Kind) => Promise<boolean>;
  /** This phone's own token. Null when nobody is signed in. */
  accountToken: () => Promise<string | null>;
};

/** How often to ask whether another account's ring is still ringing. */
export const ASK_EVERY_MS = 3000;

/** One call at a time: from the ring, through the phone's own screen, to the room and back. */
export function makeCalls({ phone, join, server, mayRing, accountToken }: Needs) {
  let call: Call | null = null;
  let id: string | null = null;
  let line: Line | null = null;
  /** A ring can be declined while we still look at it. It must not come up afterwards. */
  const declined = new Set<string>();
  const watchers = new Set<() => void>();
  let asking: ReturnType<typeof setInterval> | undefined;

  const stopAsking = () => clearInterval(asking);

  /** Nobody pushes that the caller gave up, or that another of their devices answered. So we ask. */
  function askWhileRinging(rang: string, ring: Ring) {
    stopAsking();
    asking = setInterval(async () => {
      const token = await accountToken().catch(() => null);
      if (!token) return;
      const found = await server.directState(ring.callId, token).catch(() => null);
      if (!found || found.state === "ringing" || id !== rang || call?.phase !== "ringing") return;
      stopAsking();
      id = null; // or the phone's own "it ended" would count as declining
      tell({ type: "over", phase: "ended" });
      void phone.over(rang, "remoteEnded").catch(() => null);
    }, ASK_EVERY_MS);
  }

  function decline(ring: Ring) {
    if (ring.kind === "call") return;
    void accountToken()
      .then((token) => (token ? server.declineDirect(ring.callId, token) : null))
      .catch(() => null);
  }

  async function answer(ring: Ring) {
    if (!(await mayRing(ring.kind))) throw new Error("this phone isn't connected to anyone");
    if (ring.kind === "call") return server.answer(ring.callId);
    const token = await accountToken();
    if (!token) throw new Error("nobody is signed in");
    return server.answerDirect(ring.callId, token);
  }

  function tell(event: CallEvent) {
    call = next(call, event);
    watchers.forEach((watcher) => watcher());
  }

  function letGo() {
    const left = line;
    line = null;
    id = null;
    stopAsking();
    void left?.leave().catch(() => null);
  }

  /** The call is over, and the phone's own screen doesn't know yet. */
  function finish(over: string, phase: Phase) {
    if (id !== over) return;
    letGo();
    tell({ type: "over", phase });
    void phone.over(over, phase === "ended" ? "remoteEnded" : "failed").catch(() => null);
  }

  async function connect(mine: string, ring: Ring, requestId: string | null) {
    id = mine;
    stopAsking();
    tell({ type: "answered" });
    try {
      const access = await answer(ring);
      if (id !== mine) return; // hung up meanwhile
      const mineOnly =
        <T extends unknown[]>(then: (...values: T) => void) =>
        (...values: T) => {
          if (id === mine) then(...values);
        };
      const joined = await join(access, {
        onAudio: mineOnly(() => tell({ type: "audio" })),
        onStatus: mineOnly((status) => tell({ type: "status", status })),
        onAi: mineOnly((here) => tell({ type: "ai", here })),
        onCaption: mineOnly((text) => tell({ type: "caption", text })),
        onEnd: () => finish(mine, "ended"),
      });
      if (id !== mine) return void joined.leave().catch(() => null);
      line = joined;
      if (call?.muted) await joined.setMuted(true);
      await phone.connected(mine, requestId);
    } catch (error) {
      finish(mine, whyNot(error, ring.kind));
    }
  }

  phone.listen({
    onRing: async (rang, details, rangAt) => {
      const ring = readRing(details);
      if (!ring || cameTooLate(ring, rangAt) || !(await mayRing(ring.kind))) {
        return void phone.over(rang, "failed").catch(() => null);
      }
      if (declined.has(rang)) return decline(ring);
      if (id && id !== rang) return; // the phone allows only one call at a time
      id = rang;
      tell({ type: "ring", ring });
      if (ring.kind !== "call" && call?.phase === "ringing") askWhileRinging(rang, ring);
    },
    onAnswered: (answered, details, requestId) => {
      // The app may have started just now, with no ring seen.
      const ring = readRing(details);
      if (!ring) return void phone.over(answered, "failed").catch(() => null);
      if (id === answered && inCall(call)) return;
      if (call?.ring.callId !== ring.callId) tell({ type: "ring", ring });
      void connect(answered, ring, requestId);
    },
    onCallingBack: (started) => {
      if (call) void connect(started, call.ring, null);
    },
    onOver: (over) => {
      declined.add(over);
      if (id !== over) return;
      if (call?.phase === "ringing") decline(call.ring);
      letGo();
      tell({ type: "over", phase: "ended" });
    },
    onMuted: (on) => {
      void line?.setMuted(on).catch(() => null);
      tell({ type: "muted", on });
    },
    onSpeaker: (on) => tell({ type: "speaker", on }),
  });

  return {
    now: () => call,
    watch: (watcher: () => void) => {
      watchers.add(watcher);
      return () => void watchers.delete(watcher);
    },
    answer: () => {
      if (id) void phone.answer(id).catch(() => null);
    },
    hangUp: () => {
      const over = id;
      if (over) void phone.hangUp(over).catch(() => finish(over, "ended"));
    },
    talkAgain: () => {
      if (call && !inCall(call)) {
        void phone.callBack(call.ring).catch(() => {
          tell({ type: "answered" });
          tell({ type: "over", phase: "failed" });
        });
      }
    },
    close: () => tell({ type: "closed" }),
    setMuted: (on: boolean) => {
      if (id) void phone.setMuted(id, on).catch(() => null);
    },
    setSpeaker: (on: boolean) => phone.setSpeaker(on),
    withoutAi: () => {
      if (call) void server.withoutAi(call.ring.callId).catch(() => null);
    },
  };
}

export type Calls = ReturnType<typeof makeCalls>;
