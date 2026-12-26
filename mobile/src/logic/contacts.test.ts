import assert from "node:assert/strict";
import { test } from "node:test";
import { chosen } from "./contacts.ts";

test("one person and one number: the main one, else a mobile, else the first", () => {
  const home = { number: "080 0000 0000", label: "home" };
  const mobile = { number: "+91 90000 00000", label: "mobile" };
  const of = (...phoneNumbers: object[]) => chosen({ name: "Asha", phoneNumbers })[0]?.phone;
  assert.equal(of(home), home.number);
  assert.equal(of(home, mobile), mobile.number);
  assert.equal(of(mobile, { ...home, isPrimary: true }), home.number);
});

test("nobody without a name and a number, and nothing else is taken", () => {
  assert.deepEqual(chosen(null), []);
  assert.deepEqual(chosen({ name: "Asha" }), []);
  assert.deepEqual(chosen({ name: " ", phoneNumbers: [{ number: "1" }] }), []);
  const contact = { name: "Asha", phoneNumbers: [{ number: "1" }], emails: ["a@example.com"] };
  assert.deepEqual(chosen(contact), [{ name: "Asha", phone: "1" }]);
});
