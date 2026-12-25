/** The languages a call can be in today. The landing page reads its wording from here. */
const CALL_LANGUAGES = ["Hindi"];

export const callLanguages = new Intl.ListFormat("en-GB").format(CALL_LANGUAGES);
