import { Linking, StyleSheet, Text, View } from "react-native";
import { type Call, view } from "../logic/call";
import type { Calls } from "../logic/calls";
import { Logo } from "../logo";
import { Button, color, Line, Notice, Screen, Title, useWords } from "../ui";

export function CallScreen({ call, calls }: { call: Call; calls: Calls }) {
  const t = useWords();
  const { title, note, caption, logo, emergency, translating, controls, canTalkAgain } = view(call, t);

  function call112() {
    calls.hangUp(); // the phone can't make one call from inside another
    void Linking.openURL("tel:112").catch(() => null);
  }

  return (
    <Screen
      foot={
        emergency ? (
          <>
            <Button kind="danger" onPress={call112}>
              {t.call112}
            </Button>
            {controls === "over" && (
              <Button kind="plain" onPress={calls.close}>
                {t.close}
              </Button>
            )}
          </>
        ) : controls === "answer" ? (
          <>
            <Button onPress={calls.answer}>{t.talk}</Button>
            <Button kind="plain" onPress={calls.hangUp}>
              {t.notNow}
            </Button>
          </>
        ) : controls === "inCall" ? (
          <>
            {translating && (
              <Button kind="plain" onPress={calls.withoutAi}>
                {t.withoutAi}
              </Button>
            )}
            <View style={look.row}>
              <Button wide={false} kind="plain" on={call.muted} onPress={() => calls.setMuted(!call.muted)}>
                {t.mute}
              </Button>
              <Button
                wide={false}
                kind="plain"
                on={call.speaker}
                onPress={() => calls.setSpeaker(!call.speaker)}
              >
                {t.speaker}
              </Button>
            </View>
            <Button kind="danger" onPress={calls.hangUp}>
              {t.hangUp}
            </Button>
          </>
        ) : (
          <>
            {call.phase === "blocked" && (
              <Button kind="plain" onPress={() => void Linking.openSettings()}>
                {t.openSettings}
              </Button>
            )}
            {canTalkAgain && <Button onPress={calls.talkAgain}>{t.talkAgain}</Button>}
            <Button kind="plain" onPress={calls.close}>
              {t.close}
            </Button>
          </>
        )
      }
    >
      {logo && <Logo state={logo} />}
      {!emergency && controls !== "over" && <Text style={look.who}>{call.ring.userName}</Text>}
      <Title>{title}</Title>
      {note && <Line quiet>{note}</Line>}
      {call.muted && controls === "inCall" && <Notice>{t.muted}</Notice>}
      {caption && <Line>{caption}</Line>}
    </Screen>
  );
}

const look = StyleSheet.create({
  row: { flexDirection: "row", gap: 16 },
  who: {
    fontSize: 25,
    lineHeight: 36,
    fontWeight: "600",
    color: color.accent,
    textAlign: "center",
  },
});
