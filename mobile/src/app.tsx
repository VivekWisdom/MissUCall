import { useEffect, useState, useSyncExternalStore } from "react";
import { Linking, StatusBar } from "react-native";
import { SafeAreaProvider } from "react-native-safe-area-context";
import { isLanguage, type Language } from "../../web/lib/languages";
import { makeCalls } from "./logic/calls";
import { codeIn } from "./logic/links";
import { refresh } from "./logic/pairing";
import { CallScreen } from "./screens/call-screen";
import { HomeScreen } from "./screens/home-screen";
import { PairScreen } from "./screens/pair-screen";
import { StartScreen } from "./screens/start-screen";
import { services } from "./services";
import type { Paired } from "./services/types";
import { InLanguage } from "./ui";

// Made here and not in a component: a call can start the app before anything is on the screen.
const calls = makeCalls({
  ...services,
  isPaired: async () => {
    const paired = await services.saved.read().catch(() => null);
    return paired !== null && !paired.stopped;
  },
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
  const [phoneSpeaks] = useState(phoneLanguage);

  useEffect(() => {
    void services.saved.read().then(setPaired, () => setPaired(null));
    void Linking.getInitialURL().then((url) => setCode((known) => known ?? codeIn(url)));
    const opened = Linking.addEventListener("url", ({ url }) => {
      const found = codeIn(url);
      if (found) setCode(found);
    });
    return () => opened.remove();
  }, []);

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

  if (paired === undefined && !call) return null; // for a moment, while storage is read
  const language = call?.ring.language ?? paired?.language ?? phoneSpeaks;
  return (
    <SafeAreaProvider>
      <StatusBar barStyle="dark-content" />
      <InLanguage value={language}>
        {call ? (
          <CallScreen call={call} calls={calls} />
        ) : code ? (
          <PairScreen
            key={code}
            code={code}
            onDone={(done) => {
              setPaired(done);
              setCode(null);
            }}
            onClose={() => setCode(null)}
          />
        ) : paired ? (
          <HomeScreen key={paired.token} paired={paired} onChange={setPaired} />
        ) : (
          <StartScreen onCode={setCode} />
        )}
      </InLanguage>
    </SafeAreaProvider>
  );
}
