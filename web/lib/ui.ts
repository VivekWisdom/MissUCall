const focus =
  "focus-visible:outline-4 focus-visible:outline-offset-4 focus-visible:outline-foreground";
const pill = `flex w-full items-center justify-center rounded-full px-8 py-2 text-center font-semibold disabled:opacity-60 ${focus}`;

export const primary = `${pill} min-h-16 bg-accent text-2xl text-white`;
export const danger = `${pill} min-h-16 bg-danger text-2xl text-white`;
export const secondary = `${pill} min-h-14 border-2 border-foreground/20 text-xl`;
export const quiet = `min-h-12 rounded-lg text-lg text-muted underline underline-offset-4 disabled:opacity-60 ${focus}`;
/** One of a few choices, around a hidden radio button. */
export const chip =
  "relative cursor-pointer rounded-full border-2 border-foreground/20 px-5 py-2 text-xl font-semibold has-checked:border-accent has-checked:bg-accent has-checked:text-white has-focus-visible:outline-4 has-focus-visible:outline-offset-2 has-focus-visible:outline-foreground";
export const field = `min-h-14 w-full rounded-2xl border-2 border-foreground/20 bg-white/70 px-4 text-xl ${focus}`;
/** A white box around things that belong together. */
export const card = "rounded-3xl bg-white p-5 shadow-sm shadow-foreground/10";
export const label = "text-lg font-semibold";
export const hint = "text-lg text-muted";
export const heading = "text-2xl font-semibold";
export const title = "text-4xl leading-tight font-semibold text-balance";
