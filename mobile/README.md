# The phone app

It has two ways in, chosen on the first screen:

- **Use the app:** the website's own screens in a web view, for someone with an account. The app adds what a website can't do: ringing, picking a contact, sharing, and signing in with Google.
- **I have an invite code:** for a relative without an account, who is only rung. Their phone rings like for any other call, and they talk in the app.

Android and iPhone share this code (Expo and React Native). The name of the app comes from `../app.config.json`.

**On 26 December 2026 it rang a Pixel 9a, and both sides heard each other.** It has never run on an iPhone. See [What is not proven](#what-is-not-proven).

## Try it without a server

```sh
pnpm install
pnpm mock      # then w for a browser. Expo Go should work too, but is untried
```

Mock mode pretends everything: no server, no push, no sound, no microphone, and no website. Open `/app?code=ta` for Tamil, `ta-young` for someone under 18, `old` for a used link. After "I agree", the home screen has a button for each kind of call. "Use the app" shows a stand-in for the website, which can ring as another account or for help.

## The website inside the app

`src/logic/bridge.ts` holds what the app and the page may say to each other; the website's half is `web/lib/phone-app.ts`. `src/logic/web-app.ts` acts on it.

- Only the site in `extra.site` is shown. Other addresses open in the phone's browser, phone or messages. Messages from another origin, and unknown or malformed ones, are dropped.
- **Signing in:** Google refuses its page inside an app. The web view's WebCrypto makes a random `verifier`, the phone's browser opens `/api/sign-in?app=<SHA-256 of it>`, and comes back to `<scheme>://signed-in?code=`. The verifier is in the Keychain or Keystore, and is used once. The app has no hashing or random numbers of its own.
- Rings say who is calling: `kind` is `call` (the AI's, for a paired phone), `direct` or `help` (for a signed-in account, answered through `/api/direct`). While one of the last two rings, the app asks every 3 seconds whether it still does.
- **Contacts:** the phone's own picker, one person at a time. Android then needs `READ_CONTACTS` to read the number, so it asks when the button is first pressed. Only the picked name and one number leave the phone. Writing contacts is blocked.

## Checks

```sh
pnpm lint      # ESLint and types
pnpm test      # on a Mac also compiles and runs the iPhone's rule for pushes
pnpm run doctor
pnpm bundle    # JavaScript for both phones
```

## Build it for a phone

CallKit and Telecom are native code, so real calls need a build of our own, not Expo Go.

| Needed | iPhone | Android |
|---|---|---|
| Tools | A Mac with Xcode and CocoaPods | Android Studio with its SDK |
| Account | Apple Developer Program, paid: VoIP pushes need it | A Firebase project, free |
| For the app | An app ID with Push Notifications and Associated Domains | `google-services.json` in this folder (git ignores it) |
| For the server | An APNs key, its ID, the team ID and the app ID | A Firebase service account |
| For links to open the app | `/.well-known/apple-app-site-association` on the site, with the team ID | `/.well-known/assetlinks.json`, with the fingerprint of the signing key |
| Command | `npx expo run:ios --device` | `npx expo run:android --device` |

Or let Expo's servers build it for Android, with nothing to install here: `npx eas-cli build --platform android --profile phone`. It gives a link to open on the phone. Once per project, `google-services.json` goes there as a private file: `npx eas-cli env:set --environment preview --name GOOGLE_SERVICES_JSON --type file --visibility secret --value ./google-services.json`.

Both read these when the app is built:

- `APP_ID`: the app ID in both stores. It can't change after the first upload.
- `EXPO_PUBLIC_SITE`: the address of the site, if not the usual one.

VoIP pushes don't reach the iPhone simulator. Until the two site files exist, the link can be pasted into the app.

## How a call goes

1. The server pushes `type: "ring"`. Native code checks it (`RingPush`, in the patch) before anything rings: any other push, or one that has expired, is dropped.
2. The phone shows its own call screen. `src/logic/calls.ts` runs the call from there, and `src/logic/call.ts` decides what our screen says.
3. Only after "Answer" does the app ask the server for the room and open the microphone.

- An iPhone insists that every VoIP push shows a call. An expired one is reported and ended at once, so it may flash. The server should let pushes expire with the ring (`apns-expiration`, and `ttl` with high priority for Firebase).
- A phone whose clock is far ahead treats every ring as expired.
- The device token is in the Keychain or Keystore, on this phone only. Nothing is logged, recorded or measured.
- The words of the call screen are the website's (`web/lib/to-them.ts`). The rest are in `src/words.ts`.

## The patched call module

`patches/` changes `expo-callkit-telecom` 1.0.1 in two ways:

- **Answer on Android when the push started the app** ([issue 67](https://github.com/mfairley/expo-callkit-telecom/issues/67)): the code of the unmerged pull request 68. Drop it once a release has it.
- **Our push**: the module expects its own format. `RingPush.swift` and `RingPush.kt` read ours.

`@livekit/react-native` stays at exactly 3.1.1 and its WebRTC at 150.1.1. WebRTC 150.2.0 renamed a class that the call module uses, so an iPhone build would not link ([issue 72](https://github.com/mfairley/expo-callkit-telecom/issues/72)). Raise them together, once that is fixed.

If the module doesn't work out, `react-native-callkeep` with `react-native-voip-push-notification` can take its place in `src/services/system-phone.ts` and the push token part of `real.ts`.

## What is not proven

Checked without a phone: the logic by tests, both bundles, `expo prebuild` (permissions, background modes, texts), the mock screens in a browser, and both `RingPush` files compiled and run alone.

On Android it has been built, and one call worked. The rest of these are open:

- That the pinned versions link on an iPhone, and that the whole patch compiles on both.
- That a push rings a phone that has been asleep for long, or has the app closed. On Android it rang while locked.
- That Answer then connects. On a locked Android phone the app may start only after unlocking, so it has 60 seconds.
- Sound: CallKit and LiveKit share it (`real.ts` starts LiveKit's sound only when CallKit says so). Also speaker, Bluetooth, mute from the phone's own screen, and the quieter voice under a translation.
- "Talk again", which starts as an outgoing call, and calling 112 straight after hanging up.
- Links opening the app, TalkBack and VoiceOver, and very large system text.
- Anything against the real server.
- The texts in the ten Indian languages, by someone who speaks them.

### To try on a real phone, for "Use the app"

It needs version 0.2.0 or later: `react-native-webview`, `expo-contacts` and the ring's `kind` are native code. None of these has run on a phone.

1. The Android build compiles, with the changed `RingPush.kt`. (Done on 26 December.)
2. "Use the app" shows the site. Close and reopen: still the same space, still signed in.
3. Google sign-in opens the browser and comes back to the app, also after closing the app while the browser is open.
4. A call from `/ring` inside the app: the microphone is asked for, and both sides hear.
5. A ring from another account and a ring for help, with the app open, closed and locked. Decline from the notification with the app closed (the server is then not told, and gives up after 30 seconds).
6. Back button, the offline screen and "Try again", the keyboard over a field, the camera and photo library for a letter, "Share", the calendar file download, a WhatsApp link, `tel:112`.
7. Picking a contact: allowed, refused, several numbers.
8. A native ring while a call is going on inside the web view.
9. On an iPhone: all of it, and there is no way back from the website to the first screen.
