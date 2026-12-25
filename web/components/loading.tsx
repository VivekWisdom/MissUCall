"use client";

import { hint } from "@/lib/ui";
import { Both } from "./screens";

export function Loading() {
  return (
    <p className={hint}>
      <Both text={(t) => t.loading} />
    </p>
  );
}
