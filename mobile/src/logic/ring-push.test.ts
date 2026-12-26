import assert from "node:assert/strict";
import { execFileSync, spawnSync } from "node:child_process";
import { mkdtempSync, rmSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { test } from "node:test";

// The rule that only a fresh "ring" may ring the phone is native code, in our patch. The iPhone's
// half can be compiled and run on any Mac. Android's says the same, but needs a Kotlin compiler.
const swift = spawnSync("swiftc", ["--version"]).status === 0;
const RULE = "node_modules/expo-callkit-telecom/ios/Models/RingPush.swift";

const ring = {
  type: "ring",
  call_id: "550e8400-e29b-41d4-a716-446655440000",
  user_name: "Rohan",
  language: "hi",
  expires_at: "2026-12-26T10:00:45.123456+00:00",
};
const CASES: [boolean, object][] = [
  [true, ring],
  [true, { ...ring, aps: {}, expires_at: "2026-12-26T15:30:45+05:30" }],
  [true, { ...ring, kind: "call" }],
  [true, { ...ring, kind: "direct" }],
  [true, { ...ring, kind: "help" }],
  [false, { ...ring, kind: "sales" }],
  [false, { ...ring, expires_at: "2026-12-26T09:59:59.900000+00:00" }],
  [false, { ...ring, expires_at: "soon" }],
  [false, { ...ring, expires_at: undefined }],
  [false, { ...ring, type: "note" }],
  [false, { ...ring, type: undefined }],
  [false, { ...ring, call_id: "1" }],
  [false, { ...ring, user_name: "" }],
  [false, { incomingCall: { eventId: ring.call_id, serverCallId: ring.call_id, caller: { id: "x" } } }],
];

test("the iPhone rings only for a ring that hasn't expired", { skip: !swift && "needs swiftc" }, () => {
  const folder = mkdtempSync(join(tmpdir(), "ring-"));
  try {
    writeFileSync(
      join(folder, "main.swift"),
      `import Foundation
let now = ISO8601DateFormatter().date(from: "2026-12-26T10:00:00Z")!
let pushes = try! JSONSerialization.jsonObject(with: FileHandle.standardInput.readDataToEndOfFile()) as! [[String: Any]]
print(pushes.map { RingPush.toIncomingCall(from: $0, now: now) == nil ? "0" : "1" }.joined())`,
    );
    execFileSync("swiftc", ["-o", join(folder, "check"), join(folder, "main.swift"), RULE]);
    const answers = execFileSync(join(folder, "check"), {
      input: JSON.stringify(CASES.map(([, push]) => push)),
    });
    assert.equal(String(answers).trim(), CASES.map(([rings]) => Number(rings)).join(""));
  } finally {
    rmSync(folder, { recursive: true });
  }
});
