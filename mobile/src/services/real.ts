import { AudioDeviceModule, AudioEngineAvailability, registerGlobals } from "@livekit/react-native";
import { permissions } from "@livekit/react-native-webrtc";
import Constants from "expo-constants";
import * as Contacts from "expo-contacts/legacy";
import * as system from "expo-callkit-telecom";
import * as SecureStore from "expo-secure-store";
import { LogLevel, setLogLevel } from "livekit-client";
import { PermissionsAndroid, Platform } from "react-native";
import { serverAt } from "../logic/api";
import { chosen } from "../logic/contacts";
import { joinRoom } from "./room";
import type { Services } from "./types";
import { systemPhone } from "./system-phone";

// CallKit decides when there is sound. LiveKit must neither set up the sound itself nor start it
// before that: github.com/livekit/client-sdk-swift#integration-with-callkit
registerGlobals({ autoConfigureAudioSession: false });
setLogLevel(LogLevel.silent);
if (Platform.OS === "ios") {
  const sound = (on: boolean) =>
    void AudioDeviceModule.setEngineAvailability(
      on ? AudioEngineAvailability.default : AudioEngineAvailability.none,
    ).catch(() => null);
  sound(false);
  system.addAudioSessionActivatedListener(() => sound(true));
  system.addAudioSessionDeactivatedListener(() => sound(false));
}

const NOTIFY = PermissionsAndroid.PERMISSIONS.POST_NOTIFICATIONS;
const mustAskToNotify = Platform.OS === "android" && Platform.Version >= 33;

const PUSH_TOKEN_MS = 10_000;

function onPushToken(watcher: (token: string) => void) {
  const listening = system.addVoIPPushTokenUpdatedListener(({ token }) => {
    if (token) watcher(token);
  });
  return () => listening.remove();
}

function pushToken() {
  return new Promise<string | null>((resolve) => {
    const stop = onPushToken((token) => done(token));
    const timer = setTimeout(() => done(null), PUSH_TOKEN_MS);
    function done(token: string | null) {
      clearTimeout(timer);
      stop();
      resolve(token);
    }
    system.registerVoIPPush();
    const known = system.getVoIPPushToken();
    if (known) done(known.token);
  });
}

const KEY = "paired";
const LOCKED_TOO: SecureStore.SecureStoreOptions = {
  // A call can be answered on a locked phone. Never copied to another one.
  keychainAccessible: SecureStore.AFTER_FIRST_UNLOCK_THIS_DEVICE_ONLY,
};

/** One value in the Keychain or Keystore. Null takes it away. */
function kept<T>(key: string) {
  return {
    read: async (): Promise<T | null> =>
      JSON.parse((await SecureStore.getItemAsync(key, LOCKED_TOO)) ?? "null"),
    write: (value: T | null) =>
      value === null
        ? SecureStore.deleteItemAsync(key, LOCKED_TOO)
        : SecureStore.setItemAsync(key, JSON.stringify(value), LOCKED_TOO),
  };
}

/** Android needs a yes before it hands over even the picked person's number. An iPhone doesn't. */
async function pickContacts() {
  if (Platform.OS === "android") {
    const { granted } = await Contacts.requestPermissionsAsync();
    if (!granted) return [];
  }
  return chosen(await Contacts.presentContactPickerAsync());
}

const site: string = Constants.expoConfig?.extra?.site;

export const real: Services = {
  platform: Platform.OS === "ios" ? "ios" : "android",
  site,
  scheme: [Constants.expoConfig?.scheme ?? ""].flat()[0],
  server: serverAt(site),
  pickContacts,
  account: kept("account"),
  verifier: kept("verifier"),
  phone: systemPhone,
  join: joinRoom,
  askToRing: async () => {
    await permissions.request({ name: "microphone" }).catch(() => null);
    if (mustAskToNotify) await PermissionsAndroid.request(NOTIFY).catch(() => null);
  },
  canRing: async () => {
    const microphone = await permissions.query({ name: "microphone" });
    if (microphone !== "granted") return false;
    return !mustAskToNotify || PermissionsAndroid.check(NOTIFY);
  },
  pushToken,
  onPushToken,
  saved: kept(KEY),
};
