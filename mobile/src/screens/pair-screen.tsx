import Constants from "expo-constants";
import { useEffect, useState } from "react";
import { ActivityIndicator } from "react-native";
import type { Invite } from "../logic/api";
import { pair, type Problem, problemWith } from "../logic/pairing";
import { Logo } from "../logo";
import { services } from "../services";
import type { Paired } from "../services/types";
import { Button, color, InLanguage, Line, Notice, Screen, Title, useWords } from "../ui";

/** From a link: what they agree to, in the language of their calls, and then their own "I agree". */
export function PairScreen({
  code,
  onDone,
  onClose,
}: {
  code: string;
  onDone: (paired: Paired) => void;
  onClose: () => void;
}) {
  const [invite, setInvite] = useState<Invite | null>(null);
  const [problem, setProblem] = useState<Problem | null>(null);
  const [tries, setTries] = useState(0);

  useEffect(() => {
    let here = true;
    services.server
      .invite(code)
      .then((found) => here && setInvite(found))
      .catch((error) => here && setProblem(problemWith(error)));
    return () => void (here = false);
  }, [code, tries]);

  if (invite) {
    return (
      <InLanguage value={invite.language}>
        <Agree invite={invite} code={code} onDone={onDone} onClose={onClose} />
      </InLanguage>
    );
  }
  if (!problem) {
    return (
      <Screen>
        <Logo state="calm" />
        <ActivityIndicator size="large" color={color.accent} />
      </Screen>
    );
  }
  function again() {
    setProblem(null);
    setTries(tries + 1);
  }
  return <NoUse problem={problem} onAgain={again} onClose={onClose} />;
}

function NoUse({
  problem,
  onAgain,
  onClose,
}: {
  problem: Problem;
  onAgain: () => void;
  onClose: () => void;
}) {
  const t = useWords();
  return (
    <Screen
      foot={
        <>
          {problem === "failed" && <Button onPress={onAgain}>{t.tryAgain}</Button>}
          <Button kind="plain" onPress={onClose}>
            {t.close}
          </Button>
        </>
      }
    >
      <Logo state="calm" />
      <Line>{t[problem]}</Line>
    </Screen>
  );
}

function Agree({
  invite: { user_name: user, person_name: person, is_adult: adult },
  code,
  onDone,
  onClose,
}: {
  invite: Invite;
  code: string;
  onDone: (paired: Paired) => void;
  onClose: () => void;
}) {
  const t = useWords();
  const [busy, setBusy] = useState(false);
  const [problem, setProblem] = useState<Problem | null>(null);

  async function agree() {
    setBusy(true);
    setProblem(null);
    try {
      onDone(await pair(code, services));
    } catch (error) {
      setProblem(problemWith(error));
      setBusy(false);
    }
  }

  if (problem === "badLink" || problem === "stopped") {
    return <NoUse problem={problem} onAgain={agree} onClose={onClose} />;
  }
  return (
    <Screen
      foot={
        <>
          {problem && <Notice>{t.failed}</Notice>}
          <Button onPress={agree} disabled={busy}>
            {t.agree}
          </Button>
          <Button kind="plain" onPress={onClose} disabled={busy}>
            {t.notNow}
          </Button>
        </>
      }
    >
      <Logo state="calm" size={96} />
      <Title>{t.hello(person)}</Title>
      <Line>{t.whoRings(user)}</Line>
      <Line>{t.aiFirst(user)}</Line>
      <Line>{adult ? t.aiChats(user, Constants.expoConfig?.name ?? "") : t.aiConnects}</Line>
      <Line>{t.hours}</Line>
      <Line>{t.canStop}</Line>
      {!adult && <Line>{t.parentToo}</Line>}
      <Line quiet>{t.phoneAsks}</Line>
    </Screen>
  );
}
