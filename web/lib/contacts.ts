import { hearApp, inPhoneApp, type Picked, tellApp } from "./phone-app.ts";

/** Chrome's own picker on Android. Like the app's, it hands over only the people who were chosen. */
type Contacts = {
  select: (
    properties: string[],
    options: { multiple: boolean },
  ) => Promise<{ name?: string[]; tel?: string[] }[]>;
};

function picker(): Contacts | undefined {
  return (globalThis.navigator as { contacts?: Contacts } | undefined)?.contacts;
}

export function canPickContacts() {
  return inPhoneApp() || picker() !== undefined;
}

/** Nameless ones are left out, and someone who was picked twice is there once. */
export function tidy(people: Picked[]) {
  const seen = new Set<string>();
  return people
    .map(({ name, phone }) => ({ name: name.trim().slice(0, 40), phone: phone.trim() }))
    .filter(({ name, phone }) => {
      const key = `${name}\n${phone}`;
      return name !== "" && !seen.has(key) && seen.add(key);
    });
}

/** Opens the phone's picker. Returns what stops waiting for the answer. */
export function pickContacts(found: (people: Picked[]) => void) {
  if (inPhoneApp()) {
    const stop = hearApp((message) => {
      if (message.type !== "contacts") return;
      stop();
      found(tidy(message.people));
    });
    tellApp({ type: "pick-contacts" });
    return stop;
  }
  picker()
    ?.select(["name", "tel"], { multiple: true })
    .then(
      (people) =>
        found(tidy(people.map(({ name, tel }) => ({ name: name?.[0] ?? "", phone: tel?.[0] ?? "" })))),
      () => {}, // closed without choosing anyone
    );
  return () => {};
}
