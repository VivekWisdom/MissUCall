import { useEffect, useState, useSyncExternalStore } from "react";
import { Keyboard, Linking, StatusBar, StyleSheet, View } from "react-native";
import { SafeAreaProvider } from "react-native-safe-area-context";
import { isLanguage, type Language } from "../../web/lib/languages";
import { makeCalls } from "./logic/calls";
import { codeIn, signInCode } from "./logic/links";
import { mayRing, refresh } from "./logic/pairing";
import type { Account } from "./logic/web-app";
import { CallScreen } from "./screens/call-screen";
import { HomeScreen } from "./screens/home-screen";
import { PairScreen } from "./screens/pair-screen";
import { MockWeb } from "./screens/mock-web";
import { StartScreen } from "./screens/start-screen";
import { WebScreen } from "./screens/web-screen";
import { services } from "./services";
import type { Paired } from "./services/types";
import { InLanguage } from "./ui";

// Made here and not in a component: a call can start the app before anything is on the screen.
const calls = makeCalls({
  ...services,
  mayRing: (kind) => mayRing(kind, services),
  accountToken: async () => (await services.account.read())?.deviceToken ?? null,
});

/** The phone's language, until a link or a call says which one is theirs. */
function phoneLanguage(): Language {
  const code = Intl.DateTimeFormat().resolvedOptions().locale.split("-")[0];
  if (code === "or") return "od";
  return isLanguage(code) ? code : "en";
}

export function App() {
  const call = useSyncExternalStore(calls.watch, calls.now, calls.now);
  const [paired, setPaired] = useState<Paired | null | undefined>(undefined);
  const [code, setCode] = useState<string | null>(null);
  const [account, setAccount] = useState<Account | null | undefined>(undefined);
  /** A paired phone starts at its own home, and goes to the website's screens when asked. */
  const [inApp, setInApp] = useState(false);
  /** The one-time code that signing in came back with. */
  const [returned, setReturned] = useState<string | null>(null);
  const [phoneSpeaks] = useState(phoneLanguage);

  useEffect(() => {
    void services.saved.read().then(setPaired, () => setPaired(null));
    void services.account.read().then(setAccount, () => setAccount(null));
    const open = (url: string | null | undefined) => {
      const signedIn = signInCode(url, services.scheme);
      if (signedIn) {
        setReturned(signedIn);
        setInApp(true);
      }
      const found = codeIn(url);
      if (found) setCode(found);
    };
    void Linking.getInitialURL().then(open);
    const opened = Linking.addEventListener("url", ({ url }) => open(url));
    return () => opened.remove();
  }, []);

  // A keyboard left open would cover the call screen's buttons.
  const ringing = call !== null;
  useEffect(() => {
    if (ringing) Keyboard.dismiss();
  }, [ringing]);

  // Once for each start, or after pairing: what the server says now, and where pushes go.
  const token = paired?.token;
  useEffect(() => {
    if (!token) return;
    let here = true;
    const send = (address: string) =>
      void services.server.newPushToken(token, address).catch(() => null);
    void services.saved.read().then(async (known) => {
      if (known?.token !== token) return;
      const now = await refresh(known, services);
      if (here) setPaired(now);
      if (!here || !now) return;
      const address = await services.pushToken();
      if (here && address) send(address);
    });
    const stopWatching = services.onPushToken(send);
    return () => {
      here = false;
      stopWatching();
    };
  }, [token]);

  if ((paired === undefined || account === undefined) && !call) return null; // while storage is read

  // The website's screens, for an account. A paired phone keeps its own home too.
  const web = account && !code && (!paired || inApp) ? account : null;
  const language = web?.language ?? paired?.language ?? phoneSpeaks;

  function openApp() {
    const next = account ?? { language: null, deviceToken: null };
    void services.account.write(next).catch(() => null);
    setAccount(next);
    setInApp(true);
  }

  /** Back, with no page left to go back to. False lets the phone close the app. */
  function leaveWeb() {
    if (paired) {
      setInApp(false);
      return true;
    }
    if (account?.deviceToken) return false;
    void services.account.write(null).catch(() => null);
    setAccount(null); // nobody signed in, so the first screen is the way to an invite code
    return true;
  }

  const Web = services.tries ? MockWeb : WebScreen;
  return (
    <SafeAreaProvider>
      <StatusBar barStyle="dark-content" />
      {/* The page stays where it was while a call is on top of it. */}
      <View
        style={look.all}
        accessibilityElementsHidden={ringing}
        importantForAccessibility={ringing ? "no-hide-descendants" : "auto"}
      >
        <InLanguage value={language}>
          {code ? (
            <PairScreen
              key={code}
              code={code}
              onDone={(done) => {
                setPaired(done);
                setInApp(false);
                setCode(null);
              }}
              onClose={() => setCode(null)}
            />
          ) : web ? (
            <Web
              account={web}
              hidden={ringing}
              returned={returned}
              onReturned={() => setReturned(null)}
              onAccount={setAccount}
              onLeave={leaveWeb}
            />
          ) : paired ? (
            <HomeScreen key={paired.token} paired={paired} onChange={setPaired} onUseApp={openApp} />
          ) : (
            <StartScreen onUseApp={openApp} onCode={setCode} />
          )}
        </InLanguage>
      </View>
      {call && (
        <View style={StyleSheet.absoluteFill}>
          <InLanguage value={call.ring.language}>
            <CallScreen call={call} calls={calls} />
          </InLanguage>
        </View>
      )}
    </SafeAreaProvider>
  );
}

const look = StyleSheet.create({ all: { flex: 1 } });
