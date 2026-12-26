import { createContext, type ReactNode, use, useEffect } from "react";
import {
  AccessibilityInfo,
  Pressable,
  ScrollView,
  StyleSheet,
  Text,
  type TextProps,
  View,
} from "react-native";
import { useSafeAreaInsets } from "react-native-safe-area-context";
import { htmlLang, type Language } from "../../web/lib/languages";
import { type Words, wordsFor } from "./words";

/** The website's colours (globals.css). Nothing in the app moves, so there is no motion to reduce. */
export const color = {
  background: "#fdf8f1",
  foreground: "#2b211b",
  muted: "#6b5c51",
  accent: "#1f6b4f",
  danger: "#b3372b",
  line: "#d9cdbf",
};

const Speaking = createContext<Language>("en");
export const InLanguage = Speaking.Provider;
export const useWords = (): Words => wordsFor(use(Speaking));

/** Screen readers pick their voice by this. */
function Said({ style, ...props }: TextProps) {
  return <Text accessibilityLanguage={htmlLang(use(Speaking))} style={[look.text, style]} {...props} />;
}

export function Screen({ children, foot }: { children: ReactNode; foot?: ReactNode }) {
  const { top, bottom } = useSafeAreaInsets();
  return (
    <ScrollView
      style={look.screen}
      contentContainerStyle={[look.inside, { paddingTop: top + 32, paddingBottom: bottom + 24 }]}
      keyboardShouldPersistTaps="handled"
    >
      <View style={look.main}>{children}</View>
      {foot && <View style={look.foot}>{foot}</View>}
    </ScrollView>
  );
}

/** Read aloud again whenever it changes, as it says how the call is going. */
export function Title({ children }: { children: string }) {
  useEffect(() => AccessibilityInfo.announceForAccessibility(children), [children]);
  return (
    <Said accessibilityRole="header" style={look.title}>
      {children}
    </Said>
  );
}

export function Line({ children, quiet = false }: { children: ReactNode; quiet?: boolean }) {
  return <Said style={[look.line, quiet && look.quiet]}>{children}</Said>;
}

/** Something that went wrong or needs doing. */
export function Notice({ children }: { children: string }) {
  return (
    <Said accessibilityRole="alert" style={[look.line, look.notice]}>
      {children}
    </Said>
  );
}

type ButtonProps = {
  children: string;
  onPress: () => void;
  kind?: "main" | "danger" | "plain";
  disabled?: boolean;
  /** For a switch, such as mute. */
  on?: boolean;
  wide?: boolean;
};

export function Button({
  children,
  onPress,
  kind = "main",
  disabled = false,
  on,
  wide = true,
}: ButtonProps) {
  const filled = kind !== "plain" || on;
  return (
    <Pressable
      accessibilityRole={on === undefined ? "button" : "switch"}
      accessibilityState={{ disabled, checked: on }}
      accessibilityLabel={children}
      accessibilityLanguage={htmlLang(use(Speaking))}
      disabled={disabled}
      onPress={onPress}
      style={({ pressed }) => [
        look.button,
        wide ? look.wide : look.half,
        kind === "main" && { backgroundColor: color.accent, borderColor: color.accent },
        kind === "danger" && { backgroundColor: color.danger, borderColor: color.danger },
        on && { backgroundColor: color.foreground, borderColor: color.foreground },
        (pressed || disabled) && { opacity: 0.6 },
      ]}
    >
      <Text style={[look.buttonText, kind === "plain" && look.small, filled && { color: "#fff" }]}>
        {children}
      </Text>
    </Pressable>
  );
}

const look = StyleSheet.create({
  screen: { flex: 1, backgroundColor: color.background },
  inside: {
    flexGrow: 1,
    justifyContent: "space-between",
    gap: 32,
    paddingHorizontal: 24,
    width: "100%",
    maxWidth: 520,
    alignSelf: "center",
  },
  main: { flexGrow: 1, justifyContent: "center", gap: 20 },
  foot: { gap: 16 },
  text: { color: color.foreground },
  title: { fontSize: 32, lineHeight: 46, fontWeight: "600", textAlign: "center" },
  line: { fontSize: 21, lineHeight: 32 },
  quiet: { color: color.muted, textAlign: "center" },
  notice: {
    color: color.danger,
    borderLeftWidth: 4,
    borderLeftColor: color.danger,
    paddingLeft: 16,
  },
  button: {
    minHeight: 64,
    borderRadius: 999,
    borderWidth: 2,
    borderColor: color.line,
    paddingHorizontal: 24,
    paddingVertical: 14,
    alignItems: "center",
    justifyContent: "center",
  },
  wide: { alignSelf: "stretch" },
  half: { flexGrow: 1, flexBasis: 0 },
  buttonText: {
    fontSize: 25,
    lineHeight: 36,
    fontWeight: "600",
    textAlign: "center",
    color: color.foreground,
  },
  small: { fontSize: 21, lineHeight: 32 },
});
