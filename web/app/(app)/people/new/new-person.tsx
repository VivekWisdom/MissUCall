"use client";

import { useRouter } from "next/navigation";
import { useState } from "react";
import { useWords } from "@/components/screens";
import { api, explain } from "@/lib/api";
import type { Person } from "@/lib/people";
import { title } from "@/lib/ui";
import { PersonForm } from "../person-form";

export function NewPerson() {
  const router = useRouter();
  const t = useWords();
  const [busy, setBusy] = useState(false);
  const [failed, setFailed] = useState<string | null>(null);

  async function add(values: Record<string, unknown>) {
    setBusy(true);
    setFailed(null);
    try {
      const made = await api<Person>("/api/people", { method: "POST", json: values });
      router.push(`/people/${made.id}`);
    } catch (error) {
      setFailed(explain(error, t.nameDidntSave, t));
    } finally {
      setBusy(false);
    }
  }

  return (
    <>
      <h1 className={title}>{t.addSomeone}</h1>
      <PersonForm busy={busy} submit={t.addThem} onSubmit={add} />
      {failed && (
        <p role="alert" className="text-xl text-danger">
          {failed}
        </p>
      )}
    </>
  );
}
