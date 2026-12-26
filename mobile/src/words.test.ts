import assert from "node:assert/strict";
import { readdirSync, readFileSync } from "node:fs";
import { test } from "node:test";
import app from "../../app.config.json" with { type: "json" };
import { ALL_LANGUAGES, type Language } from "../../web/lib/languages.ts";
import { CALL_PAGE } from "../../web/lib/to-them.ts";
import { type Words, wordsFor } from "./words.ts";

const KEYS = Object.keys(wordsFor("en")) as (keyof Words)[];
const NAME = "Rohan";
const say = (language: Language, key: keyof Words) => {
  const words = wordsFor(language)[key];
  return typeof words === "function" ? words(NAME, app.name) : words;
};

const SCRIPT: Partial<Record<Language, RegExp>> = {
  hi: /\p{Script=Devanagari}/u,
  mr: /\p{Script=Devanagari}/u,
  bn: /\p{Script=Bengali}/u,
  ta: /\p{Script=Tamil}/u,
  te: /\p{Script=Telugu}/u,
  kn: /\p{Script=Kannada}/u,
  ml: /\p{Script=Malayalam}/u,
  gu: /\p{Script=Gujarati}/u,
  pa: /\p{Script=Gurmukhi}/u,
  od: /\p{Script=Oriya}/u,
};

test("every language has every text", () => {
  assert.equal(ALL_LANGUAGES.length, 11);
  for (const language of ALL_LANGUAGES) {
    assert.deepEqual(Object.keys(wordsFor(language)).sort(), [...KEYS].sort(), language);
    for (const key of KEYS) assert.ok(say(language, key)?.trim(), `${language}.${key}`);
  }
});

test("each is in its own script, with no other one mixed in", () => {
  for (const [language, own] of Object.entries(SCRIPT) as [Language, RegExp][]) {
    for (const key of KEYS) {
      const text = say(language, key).replaceAll(NAME, "");
      assert.match(text, own, `${language}.${key}`);
      for (const letter of text) {
        if (!/\p{L}/u.test(letter) || own.test(letter)) continue;
        assert.match(letter, /[AI]/, `${language}.${key} has ${letter}`);
      }
    }
  }
});

test("a name appears in the texts that take one, in every language", () => {
  for (const key of KEYS) {
    if (typeof wordsFor("en")[key] !== "function") continue;
    for (const language of ALL_LANGUAGES) assert.ok(say(language, key).includes(NAME), `${language}.${key}`);
  }
});

test("the texts on both screens are the website's own", () => {
  for (const language of ALL_LANGUAGES) {
    const [app, web] = [wordsFor(language), CALL_PAGE[language]];
    assert.equal(app.aiWillTalk, web.aiWillTalk);
    assert.equal(app.callNow112, web.callNow112);
    assert.equal(app.callFailed, web.failed);
    // The app is not a link, so it must not speak of one after a call.
    assert.notEqual(app.stopped, web.stopped);
    assert.notEqual(app.usedUp, web.usedUp);
  }
});

test("the first voice is always said to be an AI", () => {
  for (const language of ALL_LANGUAGES) assert.match(say(language, "aiFirst"), /AI/, language);
});

test("the page before their yes says that an AI may chat with them, and its name", () => {
  for (const language of ALL_LANGUAGES) assert.match(say(language, "aiChats"), /AI/, language);
  assert.ok(say("en", "aiChats").includes(`an AI called ${app.name}`));
});

test("the product name is typed nowhere in the app", () => {
  const files = readdirSync("src", { recursive: true, encoding: "utf8" })
    .filter((file) => /\.tsx?$/.test(file) && !file.endsWith(".test.ts"))
    .map((file) => `src/${file}`);
  for (const file of [...files, "app.config.ts", "package.json"]) {
    const text = readFileSync(file, "utf8").toLowerCase();
    for (const name of [app.name, app.id, app.phoneId]) assert.ok(!text.includes(name.toLowerCase()), `${name} in ${file}`);
  }
});
