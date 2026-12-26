"use client";

import Link from "next/link";
import { Chevron } from "@/components/chevron";
import { Envelope } from "@/components/envelope";
import { LoadFailed } from "@/components/load-failed";
import { Loading } from "@/components/loading";
import { useWords } from "@/components/screens";
import { useLoad } from "@/lib/api";
import { langOf } from "@/lib/languages";
import { dayAndMonth } from "@/lib/times";
import { heading, hint, title } from "@/lib/ui";

type Page = {
  person_id: number;
  name: string;
  /** Written by the open model and checked, or null for a plain one. */
  title: string | null;
  by_model: boolean;
  lines: { text: string; when: string; yours: boolean; is_sample: boolean; is_letter: boolean }[];
  talked: string[];
};

/** What was worth remembering. It loads by itself, so the days ahead never wait for a model. */
export function ThisMonth() {
  const words = useWords();
  const t = words.month;
  const { data: pages, failed, reload } = useLoad<Page[]>("/api/month");
  const day = (iso: string) => dayAndMonth(new Date(iso), words);
  return (
    <section className="flex flex-col gap-6 border-t border-foreground/10 pt-8">
      <h2 className={title}>{t.title}</h2>
      {!pages && (failed ? <LoadFailed error={failed} onRetry={reload} /> : <Loading />)}
      {pages?.length === 0 && <p className="text-xl">{t.empty}</p>}
      {pages?.map((page) => (
        <article key={page.person_id} className="flex flex-col gap-4">
          <header className="flex flex-col gap-1">
            <h3 lang={page.title ? langOf(page.title) : undefined} className={heading}>
              {page.title ?? t.with(page.name)}
            </h3>
            <p className={hint}>
              <Link href={`/people/${page.person_id}`} className="underline underline-offset-4">
                {page.name}
              </Link>
            </p>
          </header>
          <ul className="flex flex-col gap-4">
            {page.lines.map((line) => (
              <li key={line.text} className="border-l-4 border-accent pl-4">
                {line.is_letter ? (
                  <details className="group" lang={langOf(line.text)}>
                    <summary className="flex min-h-12 cursor-pointer list-none items-center gap-3 text-2xl focus-visible:outline-4 focus-visible:outline-foreground [&::-webkit-details-marker]:hidden">
                      <Envelope small />
                      <span className="min-w-0 flex-1 truncate">{line.text}</span>
                      <span className="text-muted group-open:rotate-90">
                        <Chevron />
                      </span>
                    </summary>
                    <p className="py-2 text-xl whitespace-pre-line">{line.text}</p>
                  </details>
                ) : (
                  <p lang={langOf(line.text)} className="text-2xl">
                    {line.text}
                  </p>
                )}
                <p className={hint}>
                  {[
                    day(line.when),
                    line.yours ? t.yours : words.person.chats,
                    line.is_letter && words.letter.from,
                    line.is_sample && words.person.sample,
                  ]
                    .filter(Boolean)
                    .join(" · ")}
                </p>
              </li>
            ))}
          </ul>
          {page.talked.length > 0 && (
            <p className="text-xl">{t.talked([...new Set(page.talked.map(day))].join(", "))}</p>
          )}
        </article>
      ))}
      {pages?.some((page) => page.by_model) && <p className={hint}>{t.chosen}</p>}
      {words.translated && pages?.some((page) => page.lines.some((line) => !line.yours)) && (
        <p className={hint}>{words.translated}</p>
      )}
    </section>
  );
}
