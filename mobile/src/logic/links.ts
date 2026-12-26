/** The code in a link we were opened with, or in a line someone pasted. Null if there is none. */
export function codeIn(text: string | null | undefined): string | null {
  const found = text?.match(/[?&]code=([^&#\s]+)/)?.[1];
  if (!found) return null;
  try {
    return decodeURIComponent(found);
  } catch {
    return null;
  }
}
