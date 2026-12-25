import assert from "node:assert/strict";
import { test } from "node:test";
import { ALL_LANGUAGES } from "./languages.ts";
import { dateText, dayAndMonth, dayNames } from "./times.ts";
import { localeOf, type Words } from "./words/index.ts";

const words = (language: Words["language"]) => ({ language, locale: localeOf(language) }) as Words;

test("dates are in the language of the screens, even where Chrome has none for it", () => {
  assert.equal(dateText("2026-12-27", words("en")), "Sunday, 27 December");
  assert.equal(dateText("2026-12-27", words("od")), "ରବିବାର, 27 ଡିସେମ୍ବର");
  assert.equal(dayNames(words("od"))[0], "ସୋମ"); // Monday first
  const lateEvening = new Date("2026-12-31T20:00:00Z"); // already January in India
  assert.equal(dayAndMonth(lateEvening, words("od"), "Asia/Kolkata"), "1 ଜାନୁଆରୀ");
  for (const language of ALL_LANGUAGES) {
    assert.equal(new Set(dayNames(words(language))).size, 7, language);
  }
});
