/** When the elephant waves on Today: once each time the app is opened, and with petals after a sign-in. */

const KEY = "greeted";

/** `still`: they were already greeted since they opened the app. */
export type Greeting = "signed-in" | "opened" | "still";

/** On the way to Google, so that whoever comes back is welcomed. */
export function signingIn() {
  put("signing-in");
}

/** How to greet them now. */
export function greeting(signedIn: boolean): Greeting {
  const kept = get();
  if (kept === "yes") return "still";
  return kept && signedIn ? "signed-in" : "opened";
}

export function greeted() {
  put("yes");
}

/** After signing out, so that whoever comes next is greeted too. */
export function forgetGreeting() {
  put(null);
}

// A browser may keep nothing for this site. Then it waves each time, which does no harm.
function get() {
  try {
    return sessionStorage.getItem(KEY);
  } catch {
    return null;
  }
}

function put(value: string | null) {
  try {
    if (value === null) sessionStorage.removeItem(KEY);
    else sessionStorage.setItem(KEY, value);
  } catch {}
}
