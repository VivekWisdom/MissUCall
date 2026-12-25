import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { test } from "node:test";
import { ALL_LANGUAGES, type Language } from "../languages.ts";
import { bn } from "./bn.ts";
import { en } from "./en.ts";
import { type Flat, flatKeys, fromFlat } from "./flat.ts";
import { localeOf, type Words } from "./index.ts";
import { SMALL } from "./small.ts";

const SCRIPT: Partial<Record<Language, RegExp>> = {
  hi: /[ऀ-ॿ]/, mr: /[ऀ-ॿ]/, bn: /[ঀ-৿]/, pa: /[਀-੿]/, gu: /[઀-૿]/,
  od: /[଀-୿]/, ta: /[஀-௿]/, te: /[ఀ-౿]/, kn: /[ಀ-೿]/, ml: /[ഀ-ൿ]/,
};
const INDIC = /[ऀ-ॣ०-ൿ]/g; // without the full stop that several scripts share
const OTHERS = ALL_LANGUAGES.filter((language) => language !== "en");
const FLAT = OTHERS.filter((language) => language !== "bn");

const flat = (language: Language) =>
  JSON.parse(readFileSync(new URL(`./more/${language}.json`, import.meta.url), "utf8")) as Flat;

const inEach = new Map<Language, Words>([
  ["bn", bn],
  ...FLAT.map((each) => [each, fromFlat(flat(each), each, localeOf(each))] as [Language, Words]),
]);

/** Every text by its path, so that "today.call" can be compared across languages. */
function texts(words: object, path = ""): [string, unknown][] {
  return Object.entries(words).flatMap(([key, value]) =>
    value !== null && typeof value === "object"
      ? texts(value, `${path}${key}.`)
      : [[path + key, value] as [string, unknown]],
  );
}

/** Which of the given values a sentence mentions, whichever digits it writes them in. */
function mentioned(sentence: (...values: string[]) => unknown, values: string[]) {
  const plain = String(sentence(...values)).replace(/[০-৯]/g, (digit) =>
    String("০১২৩৪৫৬৭৮৯".indexOf(digit)),
  );
  return values.filter((value) => plain.includes(value));
}

const NOT_WORDS = ["language", "locale"];
// Said only where it is needed: the language is new, and notes are written in English.
const NOT_IN_ENGLISH = ["choice.isNew", "writtenInEnglish"];

test("a language file has every text and no other", () => {
  for (const language of FLAT) {
    assert.deepEqual(Object.keys(flat(language)).sort(), flatKeys().sort(), language);
  }
});

test("the tabs are called what the sentences call them", () => {
  for (const language of ALL_LANGUAGES) {
    const { nav, loading } = inEach.get(language) ?? en;
    assert.deepEqual({ ...SMALL[language] }, { loading, ...nav }, language);
  }
});

for (const language of OTHERS) {
  const words = new Map(texts(inEach.get(language)!));
  const said = (text: unknown) => (typeof text === "function" ? text("a", "b", "c") : text);

  test(`${language} has the same texts as English, and none is empty`, () => {
    assert.deepEqual([...words.keys()].sort(), texts(en).map(([key]) => key).sort());
    for (const [key, value] of texts(en)) {
      if (!NOT_IN_ENGLISH.includes(key)) assert.ok(value, `en ${key}`);
      assert.ok(words.get(key), key);
      assert.doesNotMatch(String(said(words.get(key))), /undefined|\{\d\}/, key);
    }
  });

  test(`${language} texts are in their own letters`, () => {
    for (const [key, value] of words) {
      // A few only arrange what they are given, such as "Monday, 6 PM to 7 PM".
      if (typeof value === "string" && !NOT_WORDS.includes(key)) {
        assert.match(value, SCRIPT[language]!, key);
      }
      for (const letter of String(said(value)).match(INDIC) ?? []) {
        assert.match(letter, SCRIPT[language]!, key);
      }
    }
  });

  test(`${language} marks the same number of parts, for links and names`, () => {
    const marks = (text: unknown) => String(text).match(/\[[^\]]+\]/g)?.length ?? 0;
    for (const [key, english] of texts(en)) {
      assert.equal(marks(said(words.get(key))), marks(said(english)), key);
    }
  });

  test(`${language} mentions the same names, numbers and dates`, () => {
    const digits = (text: unknown) =>
      String(text).replace(/[০-৯]/g, (digit) => String("০১২৩৪৫৬৭৮৯".indexOf(digit))).match(/\d+/g) ?? [];
    for (const [key, english] of texts(en)) {
      const other = words.get(key);
      if (typeof english !== "function") {
        if (!NOT_WORDS.includes(key)) {
          assert.deepEqual([...digits(other)].sort(), [...digits(english)].sort(), key);
        }
        continue;
      }
      assert.ok(typeof other === "function", key);
      const values = ["41", "52", "63"].slice(0, english.length);
      const found = mentioned(english as () => string, values);
      assert.deepEqual(mentioned(other as () => string, values), found, key);
      if (key !== "times.forYou" && key !== "clock") {
        assert.deepEqual(found, values, `${key} leaves something out`);
      }
    }
  });
}

test("a sentence follows the number it is given", () => {
  const hi = inEach.get("hi")!;
  assert.notEqual(hi.today.since(1), hi.today.since(2).replace("2", "1"));
  assert.equal(new Set([-1, 0, 1].map((shift) => hi.times.forYou("9", "10", shift))).size, 3);
  assert.equal(new Set([9, 13, 18, 22].map((hour) => hi.clock(hour, "9"))).size, 4);
});

test("a Malayalam ending follows how the name ends", () => {
  const { call } = inEach.get("ml")!.today;
  assert.match(call("മമ്മി"), /^മമ്മി-യെ /);
  assert.match(call("രോഹൻ"), /^രോഹൻ-നെ /);
  assert.match(call("Geeta"), /^Geeta-യെ /);
  assert.match(call("Rohan"), /^Rohan-നെ /);
});
