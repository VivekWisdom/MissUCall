/** How the logo moves. Plain numbers in and SVG attributes out, so it needs no animation library. */

import {
  AMBER,
  CREAM,
  EAR_AT,
  EYE,
  ICON,
  LETTERS,
  RECEIVER,
  RECEIVER_AT,
  THREAD,
} from "../components/logo/shapes.ts";

/**
 * What the logo shows. The elephant is the AI, so it is there only while the AI is.
 * - `calm`: nothing is happening
 * - `ringing`: waiting for them to answer
 * - `hello`: the AI is speaking first
 * - `join`: they are free, and your 25 seconds are running
 * - `company`: the AI and the person are talking
 * - `together`: the AI has left, and what stays is a U, the line between two phones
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

type Point = [x: number, y: number];

/** The middle of the trunk as two curves: from the head, round the bend, up to the tip. */
const HIS: Point[] = [[54, 46], [54, 66], [50, 83], [35, 83], [20, 83], [17, 69], [18.5, 52]];
/** The same when he has left: a plain U, the line between two phones. */
const LINE: Point[] = [[51.5, 46], [51.5, 60], [48, 78], [35, 78], [22, 78], [18.5, 60], [18.5, 46]];
const STEPS = 48;

/**
 * `line` is 0 while the elephant is there and 1 when only the line between two phones is left.
 * `dx` and `dy` move the tip, and `hop` the other end of the line.
 * `body` is a closed shape to fill. `middle` is a line to stroke, for a voice on its way.
 */
export function trunk({ line = 0, dx = 0, dy = 0, hop = 0 } = {}) {
  const p = HIS.map(([x, y], i): Point => [mix(x, LINE[i][0], line), mix(y, LINE[i][1], line)]);
  p[5] = [p[5][0] + dx * 0.35, p[5][1] + dy * 0.35];
  p[6] = [p[6][0] + dx, p[6][1] + dy];
  p[0] = [p[0][0], p[0][1] + hop * line];
  const at = (s: number): Point => {
    const [a, b, c, d] = s < 1 ? p.slice(0, 4) : p.slice(3, 7);
    const t = s < 1 ? s : s - 1;
    const u = 1 - t;
    const w = [u ** 3, 3 * u * u * t, 3 * u * t * t, t ** 3];
    return [0, 1].map((k) => a[k] * w[0] + b[k] * w[1] + c[k] * w[2] + d[k] * w[3]) as Point;
  };
  const points = Array.from({ length: STEPS + 1 }, (_, i) => at((2 * i) / STEPS));
  const thin = 11;
  const thick = mix(23, thin, line);
  const sides: [string[], string[]] = [[], []];
  points.forEach(([x, y], i) => {
    const [a, b] = [points[max(0, i - 1)], points[min(STEPS, i + 1)]];
    const [ux, uy] = [b[0] - a[0], b[1] - a[1]];
    const half = mix(thick, thin, i / STEPS) / 2 / hypot(ux, uy);
    sides[0].push(`${round(x - uy * half)} ${round(y + ux * half)}`);
    sides[1].push(`${round(x + uy * half)} ${round(y - ux * half)}`);
  });
  const [end, start] = [thin / 2, round(thick / 2)];
  const body = `M${sides[0].join("L")}A${end} ${end} 0 0 0 ${sides[1][STEPS]}L${sides[1].reverse().slice(1).join("L")}A${start} ${start} 0 0 0 ${sides[0][0]}Z`;
  const n = p.map((q) => q.map(round).join(" "));
  return { body, middle: `M${n[0]}C${n[1]} ${n[2]} ${n[3]}C${n[4]} ${n[5]} ${n[6]}` };
}

/** From his amber to the cream of the line. */
function trunkColour(cream: number) {
  const part = (hex: string, at: number) => parseInt(hex.slice(at, at + 2), 16);
  const now = [1, 3, 5].map((at) => Math.round(mix(part(AMBER, at), part(CREAM, at), cream)));
  return `#${now.map((x) => x.toString(16).padStart(2, "0")).join("")}`;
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
  /** 1 when only the line between two phones is left. */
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
  /** How full the ear is: how much of your time to join is left. 0 when nobody waits for you. */
  left?: number;
  /** 0 while the trunk is his, in amber, and 1 when it is the line, in cream. */
  cream?: number;
  rings?: [size: number, strength: number][];
  /** A voice on its way: where it is, from 0 at the head to 100 at the tip, how strong, and whose. */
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
  left = 0,
  cream = 0,
  rings = [],
  voice,
}: Loose): Pose {
  const p = clamp(line, 0, 1);
  const { body, middle } = trunk({ line: p, dx, dy, hop });
  const [x, y] = [RECEIVER_AT.x + dx, mix(RECEIVER_AT.y, 34, p) + dy];
  const ring = (at: number): Attributes => ({
    cx: round(x),
    cy: round(y + 1),
    r: round(rings[at]?.[0] ?? 0),
    opacity: round(rings[at]?.[1] ?? 0),
  });
  return {
    all: { transform: `translate(${round(15 * p)} 0)` },
    ring1: ring(0),
    ring2: ring(1),
    // Once he has ducked out he isn't drawn at all, so nothing of him can show.
    elephant: { transform: `translate(0 ${round(90 * (1 - up) + nod)})`, opacity: up > 0 ? 1 : 0 },
    ear: { transform: `translate(${EAR_AT.x} ${EAR_AT.y}) rotate(${round(ear)}) scale(${round(flap)})` },
    earLevel: { y: round(-16 + 46 * (1 - clamp(left, 0, 1))) },
    eye: { ry: round(max(0.35, EYE.r * eye)) },
    trunk: { d: body, fill: trunkColour(clamp(cream, 0, 1)) },
    voice: {
      d: middle,
      // Cream on his trunk, where amber wouldn't show. On the cream line, green or amber.
      stroke: cream < 0.5 ? CREAM : voice?.mine ? "#7fb79c" : AMBER,
      "stroke-dashoffset": round(4.5 - (voice?.at ?? 0)),
      opacity: round(voice?.strength ?? 0),
    },
    phone: {
      transform: `translate(${round(x)} ${round(y)}) rotate(${round(RECEIVER.tilt * (1 - p) + tilt)}) scale(${RECEIVER.scale})`,
    },
    phone2: { transform: `translate(51.5 ${round(34 + hop)}) scale(${round(max(0, line) * RECEIVER.scale)})` },
  };
}

/** The logo at rest, for the first paint and for people who asked for less motion. */
export function still(state: LogoState, left = 1): Pose {
  const away = state === "together";
  const gone = away ? 1 : 0;
  return draw({ up: 1 - gone, line: gone, cream: gone, left: state === "join" ? left : 0 });
}

/** The elephant with its trunk up, holding the thread on the landing page. The grip, the middle
 * of the receiver's handle, is at y = 17. */
export const HOLDING = draw({ dy: -19.6 });

/** Two rings spreading from the receiver, one every half `period`. */
function spreading(t: number, period: number, strength = 1): [number, number][] {
  const a = (t % period) / period;
  const b = ((t + period / 2) % period) / period;
  return [
    [11 + 16 * a, 0.8 * (1 - a) * strength],
    t > period / 2 ? [11 + 16 * b, 0.8 * (1 - b) * strength] : [0, 0],
  ];
}

/** The logo `t` seconds after it went from `before` to `state`. */
export function pose(state: LogoState, before: LogoState, t: number, left = 1): Pose {
  const [away, wasAway] = [state === "together", before === "together"];
  const look: Loose = {
    up: away === wasAway ? (away ? 0 : 1) : away ? 1 - smooth(t / 0.4) : spring(t - 0.1),
    line: away === wasAway ? (away ? 1 : 0) : away ? max(0, spring(t - 0.3)) : 1 - smooth(t / 0.25),
    // The trunk is his until he has ducked out, and again before he comes back up.
    cream: away === wasAway ? (away ? 1 : 0) : away ? smooth((t - 0.4) / 0.25) : 1 - smooth(t / 0.1),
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
      left: left * smooth(t / 0.35),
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
      voice: { at: mix(98, 12, at), strength: sin(PI * at) },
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
      // No further, or the receiver hits his face.
      dx: 3 * sin(s * 9) * w,
      dy: -4 * w,
      tilt: 14 * sin(s * 9) * w,
      ear: 6 * sin(s * 11) * w,
      flap: 1 + 0.08 * w,
    });
  }
  return draw(look);
}

/** How long the wave on Today takes, with a blink or two after it. */
export const WELCOME_SECONDS = 8.2;

/** A string as a curve: where it is tied, two points that pull it, and where it ends. */
type Curve = [Point, Point, Point, Point];
const between = (a: Point, b: Point, p: number): Point => [mix(a[0], b[0], p), mix(a[1], b[1], p)];
const path = (string: Curve) => {
  const [from, one, two, to] = string.map((point) => point.map(round).join(" "));
  return `M${from}C${one} ${two} ${to}`;
};
const TIED: Point = [THREAD.from, THREAD.y];
/** The thread between the two o's. `extra` lets it hang deeper, and `dip` lowers its right end. */
const hanging = (extra = 0, dip = 0): Curve => [
  TIED,
  [THREAD.from + THREAD.lean, THREAD.y + THREAD.sag + extra],
  [THREAD.to - THREAD.lean, THREAD.y + THREAD.sag + extra + dip],
  [THREAD.to, THREAD.y + dip],
];

/** How long the wordmark takes to play, and when the thread drops, swings and is caught. */
export const INTRO_SECONDS = 2.4;
const [DROPS, SWINGS] = [0.85, 1.15];
export const CAUGHT = 1.6;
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

/** The wordmark opening: the letters appear, a thread drops from the first o and the last catches it. */
export function intro(t: number) {
  const since = max(0, t - CAUGHT);
  const dip = 5 * exp(-6 * since) * sin(13 * since);
  const grown = spring(t);
  const middle = 50 * ICON.scale * (1 - grown);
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
    thread: { d: path(falling(t, dip)), opacity: round(smooth((t - DROPS) / 0.1)) } as Attributes,
  };
}

/** The finished wordmark, long after everything is still. */
export const FINISHED = intro(60);
