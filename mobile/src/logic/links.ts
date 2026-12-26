/** The code in a link we were opened with, or in a line someone pasted. Null if there is none. */
export function codeIn(text: string | null | undefined): string | null {
  const found = text?.match(/[?&]code=([^&#\s]+)/)?.[1];
  // A code from signing in is not an invite code.
  if (!found || text?.includes("://signed-in")) return null;
  try {
    return decodeURIComponent(found);
  } catch {
    return null;
  }
}

/** The one-time code in the link that signing in comes back with: `<scheme>://signed-in?code=`. */
export function signInCode(url: string | null | undefined, scheme: string): string | null {
  return url?.match(new RegExp(`^${scheme}://signed-in/?\\?code=([A-Za-z0-9_-]{1,200})$`))?.[1] ?? null;
}
