import assert from "node:assert/strict";
import { test } from "node:test";
import app from "../../app.config.json" with { type: "json" };
import { ALL_LANGUAGES } from "./languages.ts";
import { APP_PAGE, MESSAGE_PAGE, messageAsking, messageToConnect, messageWithApp } from "./to-them.ts";

test("every invitation to the app names the right people, and is worded in every language", () => {
  const seen = new Set<string>();
  for (const language of ALL_LANGUAGES) {
    assert.match(APP_PAGE[language].ready("Rohan"), /Rohan/, language);
    const message = messageWithApp(language, "Mammi", true);
    assert.match(message, /Mammi/, language);
    seen.add(message);
  }
  assert.equal(seen.size, ALL_LANGUAGES.length);
});

test("someone under 18 is asked to look at it with their parents", () => {
  for (const language of ALL_LANGUAGES) {
    const [adult, minor] = [true, false].map((is) => messageWithApp(language, "Mammi", is));
    assert.ok(minor.startsWith(adult) && minor.length > adult.length, language);
  }
});

test("the invitation to connect names them and says how long it works, in every language", () => {
  const seen = ALL_LANGUAGES.map((language) => messageToConnect(language, "Mammi"));
  for (const message of seen) {
    assert.match(message, /Mammi/);
    assert.match(message, /7|৭/);
  }
  assert.equal(new Set(seen).size, ALL_LANGUAGES.length);
});

test("a message in the user's voice says before and after the press that an AI speaks", () => {
  for (const language of ALL_LANGUAGES) {
    const page = MESSAGE_PAGE[language];
    assert.match(page.ready("Rohan"), /Rohan/, language);
    assert.match(page.about("Rohan"), /AI.*AI/, language);
    assert.match(page.about("Rohan"), /Rohan/, language);
    assert.match(page.answerAbout("Rohan"), /AI.*Rohan/, language);
    assert.match(page.sent("Rohan"), /Rohan/, language);
    assert.match(page.invite("Mammi"), /Mammi.*AI.*AI.*7/, language);
  }
});

test("asking for their yes names the AI and calls it one, and only an adult may chat with it", () => {
  for (const language of ALL_LANGUAGES) {
    const [adult, minor] = [true, false].map((is) => messageAsking(language, "Mammi", is, app.name));
    for (const message of [adult, minor]) {
      assert.match(message, /Mammi.*AI/, language);
      assert.doesNotMatch(message, /undefined|\$\{/, language);
    }
    // In English its name is the app's. In the others the name is in their own letters.
    assert.equal(adult.includes(`an AI called ${app.name}`), language === "en", language);
    assert.ok(!minor.includes(app.name), language);
  }
});
