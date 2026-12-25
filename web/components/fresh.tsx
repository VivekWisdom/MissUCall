"use client";

import { useRouter } from "next/navigation";
import { Fragment } from "react";

/**
 * Next keeps visited pages alive but hidden, with everything typed and opened in them.
 * This starts a page afresh on each visit. Back and forward still find it as it was.
 */
export function Fresh({ children }: { children: React.ReactNode }) {
  return <Fragment key={useRouter().bfcacheId}>{children}</Fragment>;
}
