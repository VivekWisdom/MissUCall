"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { Small } from "./screens";

const TABS = [
  { href: "/", name: "today" }, // the calendar opens from here
  { href: "/people", name: "people" },
  { href: "/voice", name: "voice" },
  { href: "/settings", name: "settings" },
] as const;

export function Nav() {
  const path = usePathname();
  return (
    <nav className="sticky bottom-0 border-t border-foreground/10 bg-background">
      <ul className="mx-auto flex max-w-md">
        {TABS.map(({ href, name }) => {
          const here = href === "/" ? ["/", "/calendar"].includes(path) : path.startsWith(href);
          return (
            <li key={href} className="flex-1">
              <Link
                href={href}
                aria-current={here ? "page" : undefined}
                className={`flex min-h-16 items-center justify-center border-t-4 px-1 text-center text-lg leading-tight font-semibold focus-visible:outline-4 focus-visible:-outline-offset-4 focus-visible:outline-foreground ${
                  here ? "border-accent text-accent" : "border-transparent text-muted"
                }`}
              >
                <Small word={name} />
              </Link>
            </li>
          );
        })}
      </ul>
    </nav>
  );
}
