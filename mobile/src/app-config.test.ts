import assert from "node:assert/strict";
import { execFileSync } from "node:child_process";
import { readFileSync } from "node:fs";
import { test } from "node:test";
import app from "../../app.config.json" with { type: "json" };

/** What Expo itself makes of app.config.ts, without anything set on this computer. */
function config() {
  const env = { ...process.env, EXPO_NO_DOTENV: "1", EXPO_NO_TELEMETRY: "1", EXPO_OFFLINE: "1" };
  for (const name of ["APP_ID", "EXPO_PUBLIC_SITE"]) delete env[name as keyof typeof env];
  const expo = ["node_modules/expo/bin/cli", "config", "--json"];
  return JSON.parse(execFileSync(process.execPath, expo, { encoding: "utf8", env }));
}

test("only the shown name follows the product name", () => {
  const made = config();
  assert.equal(made.name, app.name);
  // Phones, both stores and expo.dev know the app by these. A change would make it another app.
  const known = "missucall";
  assert.equal(made.slug, known);
  assert.equal(made.scheme, known);
  assert.equal(made.ios.bundleIdentifier, `app.${known}`);
  assert.equal(made.android.package, `app.${known}`);
});

test("the app shows the main address, and opens links from no other", () => {
  const made = config();
  assert.equal(made.extra.site, app.site);
  const { host } = new URL(app.site);
  assert.deepEqual(made.ios.associatedDomains, [`applinks:${host}`]);
  const data = made.android.intentFilters.flatMap((one: { data: object[] }) => one.data);
  assert.deepEqual(data, [{ scheme: "https", host, path: "/app" }]);
});

test("the website opens the app with the same scheme", () => {
  const screen = readFileSync("../web/app/app/app-screen.tsx", "utf8");
  assert.match(screen, /`\$\{app\.phoneId\}:\/\/pair\?code=/);
});
