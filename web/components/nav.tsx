"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { Small } from "./screens";

const TABS = [
  { href: "/", name: "today" },
  { href: "/calendar", name: "calendar" },
  { href: "/people", name: "people" },
  { href: "/settings", name: "settings" }, // My voice opens from here
] as const;

export function Nav() {
  const path = usePathname();
  return (
    <nav className="sticky bottom-0 border-t border-foreground/10 bg-background">
      <ul className="mx-auto flex max-w-md">
        {TABS.map(({ href, name }) => {
          const here =
            href === "/"
              ? path === "/"
              : path.startsWith(href) ||
                (href === "/settings" && (path === "/voice" || path === "/numbers"));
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
