import type { Person } from "./bridge.ts";

/** A contact as the phone's picker hands it over. */
export type Picked = {
  name?: string;
  phoneNumbers?: { number?: string; label?: string; isPrimary?: boolean }[];
};

/** One person and one number: their main one, else a mobile, else the first. */
export function chosen(contact: Picked | null | undefined): Person[] {
  const numbers = (contact?.phoneNumbers ?? []).filter((each) => each.number?.trim());
  const number = (
    numbers.find((each) => each.isPrimary) ??
    numbers.find((each) => /mobile|cell/i.test(each.label ?? "")) ??
    numbers[0]
  )?.number?.trim();
  const name = contact?.name?.trim();
  return name && number ? [{ name, phone: number }] : [];
}
