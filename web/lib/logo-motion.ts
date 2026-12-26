/** How the logo moves. Plain numbers in and SVG attributes out, so it needs no animation library. */

import { BEADS, EAR_AT, ICON, LETTERS, THREAD } from "../components/logo/shapes.ts";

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

const { PI, abs, exp, floor, hypot, max, min, sin } = Math;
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
}: Loose): Pose {
  const d = trunk(mix(54, 34 + hop, clamp(line, 0, 1)), dx, dy);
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

type Point = [x: number, y: number];
/** A string as a curve: where it is tied, two points that pull it, and where it ends. */
type Curve = [Point, Point, Point, Point];
const between = (a: Point, b: Point, p: number): Point => [mix(a[0], b[0], p), mix(a[1], b[1], p)];
const path = (string: Curve) => {
  const [from, one, two, to] = string.map((point) => point.map(round).join(" "));
  return `M${from}C${one} ${two} ${to}`;
};
const point = ([a, b, c, d]: Curve, p: number) => {
  const [ab, bc, cd] = [between(a, b, p), between(b, c, p), between(c, d, p)];
  return between(between(ab, bc, p), between(bc, cd, p), p);
};
/** The point `part` of the way along the string, measured on the string itself. */
export function along(string: Curve, part: number): Point {
  const points = Array.from({ length: 49 }, (_, i) => point(string, i / 48));
  const steps = points.slice(1).map((to, i) => hypot(to[0] - points[i][0], to[1] - points[i][1]));
  let left = part * steps.reduce((sum, step) => sum + step, 0);
  const at = steps.findIndex((step) => (left -= step) <= 0);
  // The string has no length before it drops.
  return at < 0 || !steps[at] ? points[48] : between(points[at], points[at + 1], 1 + left / steps[at]);
}

const TIED: Point = [THREAD.from, THREAD.y];
/** The thread between the two o's. `extra` lets it hang deeper, and `dip` lowers its right end. */
const hanging = (extra = 0, dip = 0): Curve => [
  TIED,
  [THREAD.from + THREAD.lean, THREAD.y + THREAD.sag + extra],
  [THREAD.to - THREAD.lean, THREAD.y + THREAD.sag + extra + dip],
  [THREAD.to, THREAD.y + dip],
];

/** How long the wordmark takes to play, and when the thread drops, swings, is caught and has beads. */
export const INTRO_SECONDS = 2.9;
const [DROPS, SWINGS] = [0.85, 1.15];
export const CAUGHT = 1.6;
const RUN = 1.65;
const LENGTH = 42;

/** The thread `t` seconds into the opening. `dip` is how far the last o has been pulled down. */
function falling(t: number, dip: number): Curve {
  if (t >= CAUGHT) {
    const s = t - CAUGHT;
    return hanging(11 * exp(-5 * s) * sin(15 * s), dip);
  }
  const down = LENGTH * clamp((t - DROPS) / (SWINGS - DROPS), 0, 1) ** 2;
  const p = smooth((t - SWINGS) / (CAUGHT - SWINGS));
  const loose = (part: number): Point => [THREAD.from, THREAD.y + down * part];
  const [, one, two, to] = hanging();
  // The free end swings through a low arc, and the rest of the thread follows it.
  const low: Point = [THREAD.to - 25, THREAD.y + LENGTH + 24];
  return [
    TIED,
    between(loose(1 / 3), one, p),
    between(loose(2 / 3), two, p),
    between(between(loose(1), low, p), between(low, to, p), p),
  ];
}

/**
 * The wordmark opening: the letters appear, a thread drops from the first o and the last catches it.
 * Then the beads run along it in one line, like news from one person to the other.
 */
export function intro(t: number) {
  const since = max(0, t - CAUGHT);
  const dip = 5 * exp(-6 * since) * sin(13 * since);
  const grown = spring(t);
  const middle = 50 * ICON.scale * (1 - grown);
  const string = falling(t, dip);
  // How far the line of beads still has to go. At 1 all of them are behind the first o.
  const behind = (1 - clamp((t - RUN) / (INTRO_SECONDS - RUN), 0, 1)) ** 2.5;
  return {
    icon: {
      transform: `translate(${round(ICON.x + middle)} ${round(ICON.y + middle)}) scale(${ICON.scale * grown})`,
    } as Attributes,
    letters: LETTERS.map((_, nth): Attributes => {
      const p = t - 0.1 - nth * 0.06;
      const pulled = nth === LETTERS.length - 1 ? dip : 0;
      return {
        transform: `translate(0 ${round(14 * (1 - spring(p)) + pulled)})`,
        opacity: round(smooth(p / 0.18)),
      };
    }),
    thread: { d: path(string), opacity: round(smooth((t - DROPS) / 0.1)) } as Attributes,
    beads: Array.from({ length: BEADS.count }, (_, nth): Attributes => {
      const first = 0.5 / BEADS.count;
      const place = (nth + 0.5) / BEADS.count - behind;
      const [x, y] = along(string, max(first / 2, place)).map(round);
      // Each grows as it comes out from under the o, so that none touches a letter.
      const size = BEADS.scale * smooth((place - first / 2) / (first / 2));
      return { transform: `translate(${x} ${y}) scale(${round(size)})` };
    }),
  };
}

/** The finished wordmark, long after everything is still. */
export const FINISHED = intro(60);
