import assert from "node:assert/strict";
import { test } from "node:test";
import { codeIn, signInCode } from "./links.ts";

test("the code is found in both kinds of link, and in a pasted message", () => {
  assert.equal(codeIn("https://example.com/app?code=abc-123"), "abc-123");
  assert.equal(codeIn("https://older.example.com/app?code=abc-123"), "abc-123"); // sent before a move
  assert.equal(codeIn("anyscheme://pair?code=abc-123"), "abc-123");
  assert.equal(codeIn("Here it is: https://example.com/app?x=1&code=a%2Fb#top Bye"), "a/b");
});

test("anything else has no code", () => {
  for (const text of [null, undefined, "", "abc-123", "https://example.com/app", "?code=", "?code=%E0"]) {
    assert.equal(codeIn(text), null, String(text));
  }
});

test("signing in comes back by its own link, which is no invite", () => {
  const url = "anyscheme://signed-in?code=Ab_1-x";
  assert.equal(signInCode(url, "anyscheme"), "Ab_1-x");
  assert.equal(codeIn(url), null);
  for (const other of [
    null,
    "anyscheme://pair?code=abc",
    "otherscheme://signed-in?code=abc",
    "https://example.com/signed-in?code=abc",
    "anyscheme://signed-in?code=abc&more=1",
    "anyscheme://signed-in?code=",
  ]) {
    assert.equal(signInCode(other, "anyscheme"), null, String(other));
  }
});
