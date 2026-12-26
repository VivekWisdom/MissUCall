import { View } from "react-native";
import Svg, { Circle, Ellipse, G, Path, Rect } from "react-native-svg";
import { AMBER, CREAM, EAR, EAR_COLOUR, EAR_GAP, EYE, GREEN, HEAD, RECEIVER } from "../../web/components/logo/shapes";
import { type LogoState, still } from "../../web/lib/logo-motion";

function Receiver({ colour }: { colour: string }) {
  return (
    <>
      <Path d={RECEIVER.handle} fill="none" stroke={colour} strokeWidth={RECEIVER.width} strokeLinecap="round" />
      {RECEIVER.ends.map((end) => (
        <Rect key={end.x} {...end} fill={colour} />
      ))}
    </>
  );
}

/**
 * The website's logo (`elephant.tsx`), standing still. The elephant is the AI, so it is there only
 * while the AI is in the call. The words beside it say the same, so screen readers skip it.
 */
export function Logo({ state, size = 144 }: { state: LogoState; size?: number }) {
  const at = still(state);
  const here = Number(at.elephant.opacity) > 0;
  const move = (part: "all" | "ear" | "phone" | "phone2") => String(at[part].transform);
  return (
    <View
      accessible={false}
      accessibilityElementsHidden
      importantForAccessibility="no-hide-descendants"
      style={{ alignSelf: "center", borderRadius: size * 0.23, overflow: "hidden" }}
    >
      <Svg width={size} height={size} viewBox="0 0 100 100">
        <Rect width={100} height={100} fill={GREEN} />
        <G transform={move("all")}>
          {here && <Circle {...HEAD} fill={AMBER} />}
          <Path d={String(at.trunk.d)} fill={String(at.trunk.fill)} />
          {here && (
            <>
              <G transform={move("ear")}>
                <Path d={EAR} fill={EAR_COLOUR} stroke={GREEN} strokeWidth={EAR_GAP} />
              </G>
              <Ellipse cx={EYE.cx} cy={EYE.cy} rx={EYE.r} ry={EYE.r} fill={GREEN} />
            </>
          )}
          <G transform={move("phone")}>
            <Receiver colour={CREAM} />
          </G>
          {!here && (
            <G transform={move("phone2")}>
              <Receiver colour={AMBER} />
            </G>
          )}
        </G>
      </Svg>
    </View>
  );
}
