import type { Services } from "./types";

/* eslint-disable @typescript-eslint/no-require-imports */
// The real ones need code that Expo Go doesn't have, so mock mode must never even load them.
export const services: Services =
  process.env.EXPO_PUBLIC_MOCK === "1"
    ? (require("./mock") as typeof import("./mock")).mock
    : (require("./real") as typeof import("./real")).real;
