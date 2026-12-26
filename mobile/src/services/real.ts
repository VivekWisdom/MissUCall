import { AudioDeviceModule, AudioEngineAvailability, registerGlobals } from "@livekit/react-native";
import { permissions } from "@livekit/react-native-webrtc";
import Constants from "expo-constants";
import * as system from "expo-callkit-telecom";
import * as SecureStore from "expo-secure-store";
import { LogLevel, setLogLevel } from "livekit-client";
import { PermissionsAndroid, Platform } from "react-native";
import { serverAt } from "../logic/api";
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

export const real: Services = {
  platform: Platform.OS === "ios" ? "ios" : "android",
  server: serverAt(Constants.expoConfig?.extra?.site),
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
  saved: {
    read: async () => JSON.parse((await SecureStore.getItemAsync(KEY, LOCKED_TOO)) ?? "null"),
    write: (paired) =>
      paired
        ? SecureStore.setItemAsync(KEY, JSON.stringify(paired), LOCKED_TOO)
        : SecureStore.deleteItemAsync(KEY, LOCKED_TOO),
  },
};
