import assert from "node:assert/strict";
import { test } from "node:test";
import { codeIn } from "./links.ts";

test("the code is found in both kinds of link, and in a pasted message", () => {
  assert.equal(codeIn("https://example.com/app?code=abc-123"), "abc-123");
  assert.equal(codeIn("anyscheme://pair?code=abc-123"), "abc-123");
  assert.equal(codeIn("Here it is: https://example.com/app?x=1&code=a%2Fb#top Bye"), "a/b");
});

test("anything else has no code", () => {
  for (const text of [null, undefined, "", "abc-123", "https://example.com/app", "?code=", "?code=%E0"]) {
    assert.equal(codeIn(text), null, String(text));
  }
});
