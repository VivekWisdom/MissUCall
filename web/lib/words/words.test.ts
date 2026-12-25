import assert from "node:assert/strict";
import { test } from "node:test";
import { bn } from "./bn.ts";
import { en } from "./en.ts";

/** Every text by its path, so that "today.call" can be compared across languages. */
function texts(words: object, path = ""): [string, unknown][] {
  return Object.entries(words).flatMap(([key, value]) =>
    value !== null && typeof value === "object"
      ? texts(value, `${path}${key}.`)
      : [[path + key, value] as [string, unknown]],
  );
}

/** Which of the given values a sentence mentions, whichever digits it writes them in. */
function mentioned(sentence: (...values: number[]) => unknown, values: number[]) {
  const plain = String(sentence(...values)).replace(/[০-৯]/g, (digit) =>
    String("০১২৩৪৫৬৭৮৯".indexOf(digit)),
  );
  return values.filter((value) => plain.includes(String(value)));
}

const bengali = new Map(texts(bn));
const NOT_WORDS = ["language", "locale"];
// Said only where it is needed: Bengali is new, and notes are written in English.
const ONLY_BENGALI = ["choice.isNew", "writtenInEnglish"];

test("both languages have the same texts, and none is empty", () => {
  assert.deepEqual([...bengali.keys()].sort(), texts(en).map(([key]) => key).sort());
  for (const [key, value] of texts(en)) {
    if (!ONLY_BENGALI.includes(key)) assert.ok(value, `en ${key}`);
    assert.ok(bengali.get(key), `bn ${key}`);
  }
});

test("Bengali texts are in Bengali", () => {
  for (const [key, value] of bengali) {
    // A few only arrange what they are given, such as "Monday, 6 PM to 7 PM".
    if (typeof value === "string" && !NOT_WORDS.includes(key)) assert.match(value, /[ঀ-৿]/, key);
  }
});

test("both languages mark the same number of parts, for links and names", () => {
  const marks = (text: unknown) => String(text).match(/\[[^\]]+\]/g)?.length ?? 0;
  const said = (text: unknown) => (typeof text === "function" ? text("a", "b", "c") : text);
  for (const [key, english] of texts(en)) {
    assert.equal(marks(said(bengali.get(key))), marks(said(english)), key);
  }
});

test("both languages mention the same names, numbers and dates", () => {
  for (const [key, english] of texts(en)) {
    if (typeof english !== "function") continue;
    const other = bengali.get(key);
    assert.ok(typeof other === "function", key);
    const values = [41, 52, 63].slice(0, english.length);
    const found = mentioned(english as () => string, values);
    assert.deepEqual(mentioned(other as () => string, values), found, key);
    if (key !== "times.forYou") assert.deepEqual(found, values, `${key} leaves something out`);
  }
});
