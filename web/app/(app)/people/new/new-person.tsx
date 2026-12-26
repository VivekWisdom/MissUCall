"use client";

import { useRouter } from "next/navigation";
import { useState } from "react";
import { FromContacts } from "@/components/from-contacts";
import { useWords } from "@/components/screens";
import { api, explain } from "@/lib/api";
import type { Person } from "@/lib/people";
import { title } from "@/lib/ui";
import { PersonForm } from "../person-form";

export function NewPerson() {
  const router = useRouter();
  const t = useWords();
  const [busy, setBusy] = useState(false);
  const [failed, setFailed] = useState<unknown>(null);

  async function add(values: Record<string, unknown>) {
    setBusy(true);
    setFailed(null);
    try {
      const made = await api<Person>("/api/people", { method: "POST", json: values });
      router.push(`/people/${made.id}`);
    } catch (error) {
      setFailed(error);
    } finally {
      setBusy(false);
    }
  }

  return (
    <>
      <h1 className={title}>{t.addSomeone}</h1>
      <FromContacts
        onAdded={(people) =>
          router.push(people.length === 1 ? `/people/${people[0].id}` : "/people")
        }
      />
      <PersonForm busy={busy} submit={t.addThem} onSubmit={add} />
      {failed !== null && (
        <p role="alert" className="text-xl text-danger">
          {explain(failed, t.nameDidntSave, t)}
        </p>
      )}
    </>
  );
}
