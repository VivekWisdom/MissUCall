"use client";

import { hint } from "@/lib/ui";
import { Small } from "./screens";

export function Loading() {
  return (
    <p className={hint}>
      <Small word="loading" />
    </p>
  );
}
