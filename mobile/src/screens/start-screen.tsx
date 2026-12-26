import Constants from "expo-constants";
import { useEffect, useState } from "react";
import { BackHandler, StyleSheet, TextInput } from "react-native";
import { codeIn } from "../logic/links";
import { Logo } from "../logo";
import { Button, color, Notice, Screen, Title, useWords } from "../ui";

/**
 * Before anyone is connected: an account with the website's screens, or a link from someone else.
 * Links open the app by themselves; pasting is for when they don't.
 */
export function StartScreen({
  onUseApp,
  onCode,
}: {
  onUseApp: () => void;
  onCode: (code: string) => void;
}) {
  const t = useWords();
  const [pasting, setPasting] = useState(false);
  const [text, setText] = useState("");
  const [wrong, setWrong] = useState(false);

  useEffect(() => {
    if (!pasting) return;
    const back = BackHandler.addEventListener("hardwareBackPress", () => {
      setPasting(false);
      return true;
    });
    return () => back.remove();
  }, [pasting]);

  function goOn() {
    const code = codeIn(text);
    if (code) onCode(code);
    else setWrong(true);
  }

  if (!pasting) {
    return (
      <Screen
        foot={
          <>
            <Button onPress={onUseApp}>{t.useApp}</Button>
            <Button kind="plain" onPress={() => setPasting(true)}>
              {t.haveCode}
            </Button>
          </>
        }
      >
        <Logo state="calm" />
        <Title>{Constants.expoConfig?.name ?? ""}</Title>
      </Screen>
    );
  }

  return (
    <Screen
      foot={
        <>
          {wrong && <Notice>{t.badLink}</Notice>}
          <TextInput
            value={text}
            onChangeText={(next) => {
              setText(next);
              setWrong(false);
            }}
            onSubmitEditing={goOn}
            accessibilityLabel={t.paste}
            placeholder={t.paste}
            placeholderTextColor={color.muted}
            autoCapitalize="none"
            autoCorrect={false}
            style={look.input}
          />
          <Button onPress={goOn} disabled={!text.trim()}>
            {t.goOn}
          </Button>
          <Button kind="plain" onPress={() => setPasting(false)}>
            {t.back}
          </Button>
        </>
      }
    >
      <Logo state="calm" />
      <Title>{t.openLink}</Title>
    </Screen>
  );
}

const look = StyleSheet.create({
  input: {
    minHeight: 64,
    borderWidth: 2,
    borderColor: color.muted,
    borderRadius: 16,
    paddingHorizontal: 20,
    fontSize: 20,
    color: color.foreground,
    backgroundColor: "#fff",
  },
});
