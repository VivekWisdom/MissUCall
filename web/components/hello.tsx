"use client";

import { useEffect, useState } from "react";
import { greeted, greeting } from "@/lib/greeting";
import type { Me } from "@/lib/people";
import { heading } from "@/lib/ui";
import { LogoMark } from "./logo/logo-mark";
import { Petals } from "./petals";
import { useMe, useWords } from "./screens";

/**
 * Whose space this is, at the top of Today. The elephant waves when the app is opened, and petals fall
 * after a sign-in. A page that says someone may need help hides it (`data-urgent`).
 */
export function Hello() {
  const me = useMe();
  // It keeps its place, so nothing jumps under a finger when the name is known.
  return <div className="hello min-h-16">{me && <Greet me={me} />}</div>;
}

function Greet({ me }: { me: Me }) {
  const t = useWords().today;
  const [now] = useState(() => greeting(me.signed_in));
  useEffect(greeted, []);
  const waves = now !== "still";

  return (
    <div className="flex items-center gap-4">
      {now === "signed-in" && <Petals className="fixed inset-0 z-10" third="#e0ab74" />}
      <LogoMark state="welcome" moves={waves} className={`size-16 ${waves ? "pop" : ""}`} />
      <p className={`${heading} min-w-0 origin-left break-words ${waves ? "hello-words" : ""}`}>
        {me.name_is_made_up ? t.helloThere : t.hello(me.name)}
      </p>
    </div>
  );
}
