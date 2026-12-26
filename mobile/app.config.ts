import { existsSync } from "node:fs";
import type { ExpoConfig } from "expo/config";
import { withGradleProperties } from "expo/config-plugins";
import app from "../app.config.json";
import { ALL_LANGUAGES, htmlLang } from "../web/lib/languages.ts";
import { wordsFor } from "./src/words.ts";

// The project, the stores and the links `<phoneId>://pair?code=` know the app by it, so it
// stays when the name changes. `id` is for our own servers.
const slug = app.phoneId;
const site = process.env.EXPO_PUBLIC_SITE ?? app.site;
/** Chosen once: neither store lets it change after the first upload. */
const id = process.env.APP_ID ?? `app.${slug}`;
// Expo's build servers get it as a private file, because git ignores it.
const firebase = process.env.GOOGLE_SERVICES_JSON ?? "./google-services.json";

/** What Android itself shows around a call, in the language of the phone. */
const onAndroid = (language: (typeof ALL_LANGUAGES)[number]) => {
  const t = wordsFor(language);
  return {
    channelIncomingName: t.calls,
    channelIncomingDescription: t.calls,
    channelOngoingName: t.onCall,
    channelOngoingDescription: t.onCall,
    incomingCall: t.ready,
    ongoingCall: t.onCall,
    callEnded: t.ended,
    answer: t.talk,
    decline: t.notNow,
  };
};

const config: ExpoConfig = {
  name: app.name,
  slug,
  scheme: slug,
  version: "0.3.0",
  orientation: "portrait",
  icon: "../brand/icon-1024.png",
  userInterfaceStyle: "light",
  // Which project on expo.dev builds it. Not a secret.
  extra: { site, eas: { projectId: "46ae5ecc-b072-479a-a558-1f9c37a928e2" } },
  ios: {
    bundleIdentifier: id,
    associatedDomains: [`applinks:${new URL(site).host}`],
    infoPlist: { CFBundleAllowMixedLocalizations: true },
    config: { usesNonExemptEncryption: false },
  },
  locales: Object.fromEntries(
    ALL_LANGUAGES.map((language) => [
      htmlLang(language),
      {
        ios: {
          NSMicrophoneUsageDescription: wordsFor(language).whyMicrophone,
          NSContactsUsageDescription: wordsFor(language).whyContacts,
        },
      },
    ]),
  ),
  android: {
    package: id,
    versionCode: 3, // raise it with every build, or a phone may refuse the update
    adaptiveIcon: { foregroundImage: "./assets/android-icon.png", backgroundColor: "#1f6b4f" },
    googleServicesFile: existsSync(firebase) ? firebase : undefined,
    allowBackup: false, // it would copy the token
    permissions: [
      "ACCESS_NETWORK_STATE",
      "MODIFY_AUDIO_SETTINGS",
      "POST_NOTIFICATIONS",
      // Asked for only when they press to pick someone: the picker hands over no number without it.
      "READ_CONTACTS",
      "RECORD_AUDIO",
      "WAKE_LOCK",
    ],
    blockedPermissions: [
      "android.permission.CAMERA",
      "android.permission.READ_EXTERNAL_STORAGE",
      "android.permission.SYSTEM_ALERT_WINDOW",
      // The app never changes a contact.
      "android.permission.WRITE_CONTACTS",
      "android.permission.WRITE_EXTERNAL_STORAGE",
    ],
    intentFilters: [
      {
        action: "VIEW",
        autoVerify: true,
        // Only the main address. Before Android 12 one unproven address spoils the rest, and a link
        // with an older one opens a page whose button opens the app anyway.
        data: [{ scheme: "https", host: new URL(site).host, path: "/app" }],
        category: ["BROWSABLE", "DEFAULT"],
      },
    ],
  },
  web: { bundler: "metro" },
  plugins: [
    ["expo-secure-store", { faceIDPermission: false }],
    ["expo-contacts", { contactsPermission: wordsFor("en").whyContacts }],
    "@livekit/react-native-expo-plugin",
    [
      "expo-callkit-telecom",
      {
        microphonePermission: wordsFor("en").whyMicrophone,
        // Apple wants a reason because LiveKit's code could use one. Nothing ever asks for it.
        cameraPermission: "The camera is never used.",
        supportsVideo: false,
        includesCallsInRecents: false,
        // On Android a locked phone starts the app only once it is unlocked.
        fulfillAnswerCallTimeout: 60,
        iconTemplateIos: "./assets/callkit-icon.png",
        notificationIconAndroid: "./assets/notification-icon.xml",
        notificationStringsAndroid: {
          default: onAndroid("en"),
          ...Object.fromEntries(
            ALL_LANGUAGES.map((language) => [htmlLang(language), onAndroid(language)]),
          ),
        },
      },
    ],
  ],
};

const GRADLE = {
  // Shrinking stops at a class that LiveKit's WebRTC names but doesn't contain, and it could also
  // remove code that is only called from native code. So it stays off.
  "android.enableMinifyInReleaseBuilds": "false",
  // Real phones only. The other two are for emulators on a PC.
  reactNativeArchitectures: "armeabi-v7a,arm64-v8a",
};

export default withGradleProperties(config, (made) => {
  made.modResults = [
    ...made.modResults.filter((line) => line.type !== "property" || !(line.key in GRADLE)),
    ...Object.entries(GRADLE).map(([key, value]) => ({ type: "property" as const, key, value })),
  ];
  return made;
});
