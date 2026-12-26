"use client";

import type { Room } from "livekit-client";
import { useCallback, useEffect, useRef, useState } from "react";
import { LogoMark } from "@/components/logo/logo-mark";
import { type Access, type CallStatus, joinCall } from "@/lib/call";
import type { LogoState } from "@/lib/logo-motion";
import { title } from "@/lib/ui";

/** The room this page is in, if any. Leaving the page hangs up. */
export function useLine(onEnd: () => void) {
  const room = useRef<Room | null>(null);
  const ended = useRef(onEnd);
  const [status, setStatus] = useState<CallStatus | null>(null);
  useEffect(() => {
    ended.current = onEnd;
  });
  useEffect(() => () => void room.current?.disconnect(), []);

  const enter = useCallback(async (access: Access) => {
    setStatus(null);
    room.current = await joinCall(access, {
      onStatus: setStatus,
      onEnd: () => {
        room.current = null;
        ended.current();
      },
    });
  }, []);
  const hangUp = useCallback(() => void room.current?.disconnect(), []);
  return { enter, hangUp, status };
}

/** What is going on, in large letters. The elephant is the AI, so between two people it is `together`. */
export function Now({
  logo,
  what,
  more,
  children,
}: {
  logo?: LogoState;
  what: string;
  more?: string;
  children?: React.ReactNode;
}) {
  return (
    <div className="flex flex-1 flex-col justify-center gap-4">
      {logo && <LogoMark state={logo} className="mb-4 size-32 self-center" />}
      <h1 aria-live="polite" className={title}>
        {what}
      </h1>
      {more && <p className="text-xl text-muted">{more}</p>}
      {children}
    </div>
  );
}
