import { useEffect, useState } from "react";
import { AppState, Linking } from "react-native";
import { stop, unpair } from "../logic/pairing";
import { Logo } from "../logo";
import { services } from "../services";
import type { Paired } from "../services/types";
import { Button, Line, Notice, Screen, Title, useWords } from "../ui";

type Asking = "stop" | "remove" | null;

export function HomeScreen({
  paired,
  onChange,
  onUseApp,
}: {
  paired: Paired;
  onChange: (paired: Paired | null) => void;
  onUseApp: () => void;
}) {
  const t = useWords();
  const user = paired.user_name;
  const [asking, setAsking] = useState<Asking>(null);
  const [busy, setBusy] = useState(false);
  const [failed, setFailed] = useState(false);
  const [canRing, setCanRing] = useState(true);

  // Settings can change while the app is in the background.
  useEffect(() => {
    const look = () => void services.canRing().then(setCanRing, () => null);
    look();
    const watching = AppState.addEventListener("change", (state) => state === "active" && look());
    return () => watching.remove();
  }, []);

  function ask(what: Asking) {
    setFailed(false);
    setAsking(what);
  }

  async function sure() {
    setBusy(true);
    setFailed(false);
    try {
      if (asking === "stop") {
        onChange(await stop(paired, services));
        setAsking(null);
      } else {
        await unpair(paired, services);
        onChange(null);
      }
    } catch {
      setFailed(true);
    } finally {
      setBusy(false);
    }
  }

  if (asking) {
    const stopping = asking === "stop";
    return (
      <Screen
        foot={
          <>
            {failed && <Notice>{t.failed}</Notice>}
            <Button kind="danger" onPress={sure} disabled={busy}>
              {stopping ? t.stopYes : t.removeYes}
            </Button>
            <Button kind="plain" onPress={() => ask(null)} disabled={busy}>
              {t.goBack}
            </Button>
          </>
        }
      >
        <Title>{stopping ? t.stopSure : t.remove}</Title>
        <Line>{stopping ? t.stopMeans(user) : t.removeMeans(user)}</Line>
      </Screen>
    );
  }

  return (
    <Screen
      foot={
        <>
          {!paired.stopped && (
            <Button kind="danger" onPress={() => ask("stop")}>
              {t.stop}
            </Button>
          )}
          <Button kind="plain" onPress={() => ask("remove")}>
            {t.remove}
          </Button>
          <Button kind="plain" onPress={onUseApp}>
            {t.useApp}
          </Button>
          {!paired.stopped &&
            services.tries?.map(({ name, run }) => (
              <Button key={name} kind="plain" onPress={run}>
                {`Mock: ${name}`}
              </Button>
            ))}
        </>
      }
    >
      <Logo state="calm" />
      <Title>{t.hello(paired.person_name)}</Title>
      {paired.stopped ? (
        <Line>{t.stopped}</Line>
      ) : (
        <>
          {!canRing && (
            <>
              <Notice>{t.cantRing}</Notice>
              <Button onPress={() => void Linking.openSettings()}>{t.openSettings}</Button>
            </>
          )}
          <Line>{t.whoRings(user)}</Line>
          <Line>{t.aiFirst(user)}</Line>
          <Line>{t.hours}</Line>
        </>
      )}
    </Screen>
  );
}
