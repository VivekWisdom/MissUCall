import { CALL_LANGUAGE } from "../../../web/lib/call-languages";
import { isLanguage, type Language } from "../../../web/lib/languages";
import { type Invite, Refused } from "../logic/api";
import type { LineEvents, PhoneEvents } from "../logic/calls";
import type { Kind } from "../logic/ring";
import type { Account } from "../logic/web-app";
import type { Paired, Services } from "./types";

/**
 * Everything pretended, so that the screens can be tried without the server, a push or a build.
 * No sound, no microphone, and nothing is kept. Any link with a code works: `?code=ta` is in
 * Tamil, `?code=ta-young` for someone under 18, `?code=old` has been used.
 */

const later = (ms: number, run: () => void) => setTimeout(run, ms);
const soon = <T>(value: T) => new Promise<T>((resolve) => later(400, () => resolve(value)));

function inviteFor(code: string): Invite {
  if (code === "old") throw new Refused(404, "This link has expired");
  if (code === "stopped") throw new Refused(409, "stopped");
  const [first, young] = code.split("-");
  const language: Language = isLanguage(first) ? first : "hi";
  const { you, them } = CALL_LANGUAGE[language];
  return { user_name: you, person_name: them, language, is_adult: !young };
}

type Step = [ms: number, state: string, outcome?: string];
type Try = {
  steps: Step[];
  aiLeaves?: number;
  caption?: string;
  refused?: Refused;
  late?: boolean;
  kind?: Kind;
};

const TRIES: Record<string, Try> = {
  "You two talk": {
    steps: [[0, "opening"], [4000, "checking_them"], [7000, "connected", "connected"]],
    aiLeaves: 9000,
  },
  "The AI chats": { steps: [[0, "opening"], [4000, "companion", "companion"]] },
  Translating: {
    steps: [[0, "opening"], [3000, "translating", "connected"]],
    caption: "…",
  },
  Emergency: { steps: [[0, "opening"], [3000, "companion"], [5000, "ended", "emergency"]] },
  "They say stop": { steps: [[0, "opening"], [4000, "ended", "stopped"]] },
  Busy: { steps: [], refused: new Refused(429, "busy") },
  "Used up": { steps: [], refused: new Refused(429, "visitor_limit") },
  "Doesn’t connect": { steps: [], refused: new Refused(502, null) },
  "Ring that came too late": { steps: [], late: true },
};

/** For someone using the app with an account: tried from the pretend website. */
export const ACCOUNT_TRIES: Record<string, Try> = {
  "Someone rings you": { steps: [[0, "direct"]], kind: "direct" },
  "Someone may need help": { steps: [[0, "direct"]], kind: "help" },
};

let paired: Paired | null = null;
let account: Account | null = null;
let verifier: string | null = null;
let events: PhoneEvents;
let line: LineEvents | null = null;
let trying: Try = TRIES["You two talk"];
let timers: ReturnType<typeof setTimeout>[] = [];
let calls = 0;

function hangUpLine() {
  timers.forEach(clearTimeout);
  timers = [];
  line = null;
}

function ring(what: Try) {
  trying = what;
  const language = paired?.language ?? "hi";
  const now = Date.now();
  const expiresAt = new Date(now + (what.late ? -1000 : 45_000)).toISOString();
  events.onRing(
    `mock-${++calls}`,
    {
      serverCallId: "mock",
      caller: { displayName: paired?.user_name ?? CALL_LANGUAGE[language].you },
      metadata: { language, expiresAt, kind: what.kind },
    },
    now,
  );
}

async function answered() {
  await soon(null);
  if (trying.refused) throw trying.refused;
  return { url: "", token: "" };
}

const accountTries = Object.entries(ACCOUNT_TRIES).map(([name, what]) => ({
  name,
  run: () => {
    account = { language: account?.language ?? null, deviceToken: "mock" };
    ring(what);
  },
}));

export const mock: Services = {
  platform: "android",
  site: "https://example.com",
  scheme: "app",
  pickContacts: () => soon([]),
  account: { read: async () => account, write: async (next) => void (account = next) },
  verifier: { read: async () => verifier, write: async (next) => void (verifier = next) },
  server: {
    answerDirect: answered,
    declineDirect: async () => null,
    directState: async () => ({ state: "ringing" }),
    invite: async (code) => soon(inviteFor(code)),
    pair: async (code) => {
      const { user_name, person_name, language } = inviteFor(code);
      return soon({ device_token: "mock", user_name, person_name, language });
    },
    device: async () => {
      if (!paired) throw new Refused(401, null);
      const { token: _, ...device } = paired;
      return device;
    },
    newPushToken: async () => null,
    unpair: async () => soon(null),
    stop: async () => soon(null),
    answer: answered,
    withoutAi: async () => {
      line?.onStatus({ state: "connected", outcome: "connected" });
      later(1500, () => line?.onAi(false));
      return null;
    },
  },
  phone: {
    listen: (listener) => void (events = listener),
    answer: async (id) => {
      const details = {
        serverCallId: "mock",
        caller: { displayName: paired?.user_name ?? CALL_LANGUAGE.hi.you },
        metadata: {
          language: paired?.language ?? "hi",
          expiresAt: new Date(Date.now() + 45_000).toISOString(),
          kind: trying.kind,
        },
      };
      events.onAnswered(id, details, "mock");
    },
    callBack: async () => {
      const id = `mock-${++calls}`;
      later(0, () => events.onCallingBack(id));
      return id;
    },
    connected: async () => undefined,
    hangUp: async (id) => events.onOver(id),
    over: async () => undefined,
    setMuted: async (_, on) => events.onMuted(on),
    setSpeaker: (on) => events.onSpeaker(on),
  },
  join: async (_, listener) => {
    line = listener;
    const { steps, aiLeaves, caption } = trying;
    timers = steps.map(([ms, state, outcome]) =>
      later(ms + 800, () => {
        line?.onAudio();
        line?.onStatus({ state, outcome });
        if (state === "translating" && caption) line?.onCaption(caption);
        if (state === "ended") later(1000, () => line?.onEnd());
      }),
    );
    if (aiLeaves) timers.push(later(aiLeaves, () => line?.onAi(false)));
    return { leave: async () => hangUpLine(), setMuted: async () => undefined };
  },
  askToRing: async () => undefined,
  canRing: async () => true,
  pushToken: async () => "mock",
  onPushToken: () => () => undefined,
  saved: { read: async () => paired, write: async (next) => void (paired = next) },
  tries: Object.entries(TRIES).map(([name, what]) => ({ name, run: () => ring(what) })),
  accountTries,
};
