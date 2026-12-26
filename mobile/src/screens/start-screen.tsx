import { useState } from "react";
import { StyleSheet, TextInput } from "react-native";
import { codeIn } from "../logic/links";
import { Logo } from "../logo";
import { Button, color, Notice, Screen, Title, useWords } from "../ui";

/** Before anyone is connected. Links open the app by themselves; pasting is for when they don't. */
export function StartScreen({ onCode }: { onCode: (code: string) => void }) {
  const t = useWords();
  const [text, setText] = useState("");
  const [wrong, setWrong] = useState(false);

  function goOn() {
    const code = codeIn(text);
    if (code) onCode(code);
    else setWrong(true);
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
