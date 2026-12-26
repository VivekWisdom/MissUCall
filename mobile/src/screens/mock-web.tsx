import { useEffect } from "react";
import { BackHandler } from "react-native";
import { Logo } from "../logo";
import { services } from "../services";
import { Button, Line, Screen } from "../ui";
import type { WebProps } from "./web-props";

/** Mock mode only: no server and no web view, just what can ring someone with an account. */
export function MockWeb({ onLeave }: WebProps) {
  useEffect(() => {
    const back = BackHandler.addEventListener("hardwareBackPress", onLeave);
    return () => back.remove();
  }, [onLeave]);

  return (
    <Screen
      foot={
        <>
          {services.accountTries?.map(({ name, run }) => (
            <Button key={name} kind="plain" onPress={run}>
              {`Mock: ${name}`}
            </Button>
          ))}
          <Button kind="plain" onPress={onLeave}>
            Mock: back
          </Button>
        </>
      }
    >
      <Logo state="calm" />
      <Line quiet>Mock: the website’s screens are shown here.</Line>
    </Screen>
  );
}
