import { useEffect, useRef, useState } from "react";
import {
  ActivityIndicator,
  BackHandler,
  KeyboardAvoidingView,
  Linking,
  Share,
  StyleSheet,
  View,
} from "react-native";
import { useSafeAreaInsets } from "react-native-safe-area-context";
import { WebView } from "react-native-webview";
import { whereTo } from "../logic/bridge";
import { webApp } from "../logic/web-app";
import { Logo } from "../logo";
import { services } from "../services";
import { Button, color, Line, Screen, useWords } from "../ui";
import type { WebProps } from "./web-props";

const { site } = services;
const outside = (url: string) => void Linking.openURL(url).catch(() => null);

/** The website's own screens. Only our site is shown here; the rest opens in the phone's apps. */
export function WebScreen(props: WebProps) {
  // A new web view after "Try again", with a bridge of its own.
  const [tries, setTries] = useState(0);
  return <Page key={tries} {...props} onAgain={() => setTries(tries + 1)} />;
}

function Page({
  hidden,
  returned,
  onReturned,
  onAccount,
  onLeave,
  onAgain,
}: WebProps & { onAgain: () => void }) {
  const t = useWords();
  const { top, bottom } = useSafeAreaInsets();
  const view = useRef<WebView<object>>(null);
  const canGoBack = useRef(false);
  const [offline, setOffline] = useState(false);
  const [bridge] = useState(() =>
    webApp({
      site,
      platform: services.platform,
      account: {
        read: services.account.read,
        write: async (account) => {
          await services.account.write(account);
          onAccount(account);
        },
      },
      verifier: services.verifier,
      run: (script) => view.current?.injectJavaScript(script),
      open: outside,
      share: (text) => void Share.share({ message: text }).catch(() => null),
      pickContacts: services.pickContacts,
      pushToken: async () => {
        await services.askToRing();
        return services.pushToken();
      },
    }),
  );

  useEffect(() => services.onPushToken(bridge.newPushToken), [bridge]);

  useEffect(() => {
    if (!returned) return;
    void bridge.signedIn(returned);
    onReturned();
  }, [bridge, returned, onReturned]);

  useEffect(() => {
    if (hidden) return;
    const back = BackHandler.addEventListener("hardwareBackPress", () => {
      if (!offline && canGoBack.current) {
        view.current?.goBack();
        return true;
      }
      return onLeave();
    });
    return () => back.remove();
  }, [hidden, offline, onLeave]);

  /** False stops the web view, and the address is dealt with here. */
  function mayOpen(url: string) {
    const where = whereTo(url, site);
    if (where === "outside") outside(url);
    if (where === "sign-in") void bridge.signIn();
    return where === "inside";
  }

  if (offline) {
    return (
      <Screen foot={<Button onPress={onAgain}>{t.tryAgain}</Button>}>
        <Logo state="calm" />
        <Line>{t.failed}</Line>
      </Screen>
    );
  }

  return (
    <KeyboardAvoidingView behavior="padding" style={look.all}>
      <View style={[look.all, { paddingTop: top, paddingBottom: bottom }]}>
        <WebView<object>
          ref={view}
          source={{ uri: `${site}/` }}
          style={look.all}
          // Every address is asked about in `mayOpen`, so none is left to the library to open.
          originWhitelist={["*"]}
          onShouldStartLoadWithRequest={({ url }) => mayOpen(url)}
          onOpenWindow={({ nativeEvent: { targetUrl } }) => {
            if (mayOpen(targetUrl)) {
              view.current?.injectJavaScript(`location.assign(${JSON.stringify(targetUrl)}); true;`);
            }
          }}
          onNavigationStateChange={({ url, canGoBack: more }) => {
            canGoBack.current = more;
            // Android goes on by itself if we are slow to answer, so look again.
            if (whereTo(url, site) !== "inside") {
              view.current?.stopLoading();
              if (more) view.current?.goBack();
              else onAgain();
            }
          }}
          onMessage={({ nativeEvent: { data, url } }) => void bridge.message(data, url).catch(() => null)}
          onError={() => setOffline(true)}
          onRenderProcessGone={onAgain}
          onContentProcessDidTerminate={() => view.current?.reload()}
          startInLoadingState
          renderLoading={() => (
            <ActivityIndicator size="large" color={color.accent} style={look.loading} />
          )}
          // The page asks for the microphone only; Android then asks the person.
          mediaCapturePermissionGrantType="grantIfSameHostElsePrompt"
          mediaPlaybackRequiresUserAction={false}
          allowsInlineMediaPlayback
          allowFileAccess={false}
          allowFileAccessFromFileURLs={false}
          allowUniversalAccessFromFileURLs={false}
          mixedContentMode="never"
          thirdPartyCookiesEnabled={false}
          sharedCookiesEnabled
          domStorageEnabled
          allowsBackForwardNavigationGestures
        />
      </View>
    </KeyboardAvoidingView>
  );
}

const look = StyleSheet.create({
  all: { flex: 1, backgroundColor: color.background },
  loading: { position: "absolute", top: 0, right: 0, bottom: 0, left: 0 },
});
