/** How the logo moves. Plain numbers in and SVG attributes out, so it needs no animation library. */

import { EAR_AT } from "../components/logo/shapes.ts";

/**
 * What the logo shows. The elephant is the AI, so it is there only while the AI is.
 * - `calm`: nothing is happening
 * - `ringing`: waiting for them to answer
 * - `hello`: the AI is speaking first
 * - `join`: they are free, and your 25 seconds are running
 * - `company`: the AI and the person are talking
 * - `together`: the AI has left, and the U is the line between two phones
 * - `goodbye`: a good call has ended
 * - `welcome`: on Today, the elephant comes up and waves
 */
export type LogoState =
  | "calm"
  | "ringing"
  | "hello"
  | "join"
  | "company"
  | "together"
  | "goodbye"
  | "welcome";

const { PI, abs, exp, floor, max, min, sin } = Math;
const TURN = 2 * PI;

const clamp = (x: number, low: number, high: number) => min(high, max(low, x));
const mix = (a: number, b: number, p: number) => a + (b - a) * p;
const round = (x: number) => Math.round(x * 100) / 100;
export const smooth = (x: number) => {
  const c = clamp(x, 0, 1);
  return c * c * (3 - 2 * c);
};
/** From 0 to 1 with a small bounce. */
export const spring = (t: number) => (t <= 0 ? 0 : 1 - exp(-7 * t) * Math.cos(12 * t));

/** The U: the right arm (`top` is how high it reaches), the bend, then up to the handset. */
function trunk(top: number, dx: number, dy: number) {
  const x = round(18.5 + dx * 0.35);
  return `M51.5 ${round(top)}V59C51.5 68.11 44.11 75.5 35 75.5C25.89 75.5 ${x} 68.11 ${x} 59Q${x} 46 ${round(18.5 + dx)} ${round(34 + dy)}`;
}

/** 1 is open and 0 is shut. */
function blink(t: number) {
  const p = t % 2.7;
  return p > 2.5 ? 1 - sin((PI * (p - 2.5)) / 0.2) : 1;
}

/** A fast shake that starts and ends still. */
function shake(p: number, length: number) {
  return p > 0 && p < length ? sin(p * TURN * 9) * sin((PI * p) / length) : 0;
}

type Loose = {
  /** 1 when the elephant is up, 0 when it has ducked out. */
  up?: number;
  /** 1 when there is a phone on each end of the U. */
  line?: number;
  dx?: number;
  dy?: number;
  /** How far the second phone has hopped. */
  hop?: number;
  tilt?: number;
  ear?: number;
  flap?: number;
  eye?: number;
  nod?: number;
  /** How much of your time to join is left. */
  left?: number;
  rings?: [size: number, strength: number][];
  /** A voice on its way through the U: where it is, how strong, and whose. */
  voice?: { at: number; strength: number; mine?: boolean };
  top?: number;
};

export type Attributes = Record<string, string | number>;
/** The parts of the drawing, each with what to set on it. */
export type Pose = Record<
  | "all"
  | "ring1"
  | "ring2"
  | "elephant"
  | "ear"
  | "earLevel"
  | "eye"
  | "gap"
  | "trunk"
  | "voice"
  | "phone"
  | "phone2",
  Attributes
>;

export function draw({
  up = 1,
  line = 0,
  dx = 0,
  dy = 0,
  hop = 0,
  tilt = 0,
  ear = 0,
  flap = 1,
  eye = 1,
  nod = 0,
  left = 1,
  rings = [],
  voice,
  top,
}: Loose): Pose {
  const d = trunk(top ?? mix(54, 34 + hop, clamp(line, 0, 1)), dx, dy);
  const ring = (at: number): Attributes => ({
    cx: round(18.5 + dx),
    cy: round(29 + dy),
    r: round(rings[at]?.[0] ?? 0),
    opacity: round(rings[at]?.[1] ?? 0),
  });
  return {
    all: { transform: `translate(${round(15 * clamp(line, 0, 1))} 0)` },
    ring1: ring(0),
    ring2: ring(1),
    elephant: { transform: `translate(0 ${round(90 * (1 - up) + nod)})` },
    ear: {
      transform: `translate(${EAR_AT.x} ${EAR_AT.y}) rotate(${round(ear)}) scale(${round(flap * EAR_AT.scale)})`,
    },
    earLevel: { y: round(-11 + 34 * (1 - clamp(left, 0, 1))) },
    eye: { ry: round(max(0.35, 3 * eye)) },
    gap: { d },
    trunk: { d },
    voice: {
      d,
      stroke: voice?.mine ? "#7fb79c" : "#f4b23c",
      "stroke-dashoffset": round(4.5 - (voice?.at ?? 0)),
      opacity: round(voice?.strength ?? 0),
    },
    phone: { transform: `translate(${round(18.5 + dx)} ${round(33 + dy)}) rotate(${round(tilt)})` },
    phone2: { transform: `translate(51.5 ${round(33 + hop)}) scale(${round(max(0, line))})` },
  };
}

/** The logo at rest, for the first paint and for people who asked for less motion. */
export function still(state: LogoState, left = 1): Pose {
  const away = state === "together";
  return draw({ up: away ? 0 : 1, line: away ? 1 : 0, left: state === "join" ? left : 1 });
}

/** The elephant with its trunk up, holding the thread on the landing page. The grip is at y = 17. */
export const HOLDING = draw({ dy: -14 });

/** Two rings spreading from the handset, one every half `period`. */
function spreading(t: number, period: number, strength = 1): [number, number][] {
  const a = (t % period) / period;
  const b = ((t + period / 2) % period) / period;
  return [
    [9 + 16 * a, 0.8 * (1 - a) * strength],
    t > period / 2 ? [9 + 16 * b, 0.8 * (1 - b) * strength] : [0, 0],
  ];
}

/** The logo `t` seconds after it went from `before` to `state`. */
export function pose(state: LogoState, before: LogoState, t: number, left = 1): Pose {
  const [away, wasAway] = [state === "together", before === "together"];
  const look: Loose = {
    up: away === wasAway ? (away ? 0 : 1) : away ? 1 - smooth(t / 0.4) : spring(t - 0.1),
    line: away === wasAway ? (away ? 1 : 0) : away ? max(0, spring(t - 0.3)) : 1 - smooth(t / 0.25),
    eye: blink(t),
  };
  if (state === "welcome") look.up = spring(t - 0.15);

  if (state === "ringing") {
    const jolt = shake(t % 1.5, 0.65);
    return draw({ ...look, tilt: 15 * jolt, dx: 2.6 * jolt, ear: 3.5 * jolt, rings: spreading(t, 1.5) });
  }
  if (state === "join") {
    return draw({
      ...look,
      left,
      flap: 1 + 0.12 * spring(t),
      ear: -3 * sin(t * 5) * exp(-1.2 * t),
      eye: t < 0.6 ? 1.25 : look.eye,
    });
  }
  if ((state === "company" || state === "hello") && t > 0.4) {
    const s = t - 0.4;
    const part = (s % 1.7) / 1.7;
    if (state === "hello" || floor(s / 1.7) % 2) {
      const strength = state === "hello" ? smooth(s * 3) : sin(PI * part);
      const beat = sin(s * TURN * 1.6) * strength;
      return draw({ ...look, nod: -1.6 * abs(beat), tilt: 4 * beat, rings: spreading(s, 0.85, strength) });
    }
    const at = (s % 0.7) / 0.7;
    return draw({
      ...look,
      flap: 1 + 0.13 * abs(sin(s * TURN * 0.72)) * sin(PI * part),
      ear: -5 * sin(s * TURN * 1.44) * sin(PI * part),
      voice: { at: mix(88, -8, at), strength: sin(PI * at) },
    });
  }
  if (away && t > 0.8) {
    const s = t - 0.8;
    const mine = floor(s / 1.25) % 2 === 0;
    const hop = -3 * abs(sin(s * TURN * 1.7)) * sin(PI * ((s % 1.25) / 1.25));
    const at = (s % 0.6) / 0.6;
    return draw({
      ...look,
      dy: mine ? hop : 0,
      hop: mine ? 0 : hop,
      voice: { at: mine ? mix(106, -8, at) : mix(-8, 106, at), strength: sin(PI * at), mine },
    });
  }
  const waves = state === "goodbye" ? 0.35 : state === "welcome" ? 0.75 : Infinity;
  if (t > waves) {
    const s = t - waves;
    const w = exp(-1.1 * s) * min(1, s * 5);
    return draw({
      ...look,
      dx: 7 * sin(s * 9) * w,
      dy: -3 * w,
      tilt: 18 * sin(s * 9) * w,
      ear: 6 * sin(s * 11) * w,
      flap: 1 + 0.08 * w,
    });
  }
  return draw(look);
}

/** How long the wave on Today takes, with a blink or two after it. */
export const WELCOME_SECONDS = 8.2;

/** How long the wordmark takes to play. */
export const INTRO_SECONDS = 5.6;

/** The wordmark opening: a U rings, the elephant pops up behind it, and the letters come out. */
export function intro(t: number) {
  const pop = t < 2.1 ? 0 : spring(t - 2.1);
  const jolt = shake(t - 0.75, 0.55) + shake(t - 1.4, 0.55);
  const rings = [0.75, 1.4].map((start): [number, number] => {
    const p = clamp((t - start) / 0.8, 0, 1);
    return [9 + 14 * p, p > 0 && p < 1 ? 0.85 * (1 - p) : 0];
  });
  const waving = clamp((t - 4.4) / 0.8, 0, 1);
  const wave = sin(waving * TURN * 2) * sin(PI * waving);
  const flapping = clamp((t - 2.7) / 0.8, 0, 1);
  const eye = [2.6, 4.2, 5.3].reduce((open, start) => {
    const p = (t - start) / 0.2;
    return p > 0 && p < 1 ? 1 - sin(PI * p) : open;
  }, 1);
  return {
    pose: draw({
      up: pop > 1 ? 1 + (pop - 1) * 0.35 : pop,
      top: mix(28, 54, clamp(pop, 0, 1)),
      dx: 3 * jolt + 7 * wave,
      tilt: 15 * jolt + 18 * wave,
      flap: 1 + 0.15 * abs(sin(flapping * TURN * 1.5)) * sin(PI * flapping),
      ear: 4 * wave,
      eye,
      rings,
    }),
    /** How far the U has risen, and how far it has moved to its place in the name. */
    rise: spring(t),
    settle: smooth((t - 3.3) / 0.55),
    /** For a letter that is the `nth` from the elephant. */
    letter: (nth: number) => {
      const p = t - 3.5 - nth * 0.07;
      return { out: spring(p), opacity: round(smooth(p / 0.18)) };
    },
  };
}
