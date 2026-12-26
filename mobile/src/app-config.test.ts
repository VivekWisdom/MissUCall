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
  assert.equal(made.slug, "missucall");
  assert.equal(made.scheme, "missucall");
  assert.equal(made.extra.site, "https://missucall.vercel.app");
  assert.equal(made.ios.bundleIdentifier, "app.missucall");
  assert.equal(made.android.package, "app.missucall");
});

test("the website opens the app with the same scheme", () => {
  const screen = readFileSync("../web/app/app/app-screen.tsx", "utf8");
  assert.match(screen, /`\$\{app\.id\}:\/\/pair\?code=/);
});
