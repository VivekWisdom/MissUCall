import { View } from "react-native";
import Svg, { Circle, Ellipse, G, Path, Rect } from "react-native-svg";
import { AMBER, CREAM, EAR, GREEN, HEAD } from "../../web/components/logo/shapes";
import { type LogoState, still } from "../../web/lib/logo-motion";

function Handset({ fill }: { fill: string }) {
  return (
    <>
      <Rect x={-11} y={-12} width={22} height={16} rx={5.5} fill={fill} />
      {[-5.4, 0, 5.4].map((x) => (
        <Circle key={x} cx={x} cy={-4} r={1.9} fill={GREEN} />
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
  const arm = { d: String(at.trunk.d), fill: "none", strokeLinecap: "round" } as const;
  const move = (part: "all" | "elephant" | "ear" | "phone" | "phone2") => String(at[part].transform);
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
          <G transform={move("elephant")}>
            <Path d={HEAD} fill={AMBER} />
            <G transform={move("ear")}>
              <Path d={EAR} fill={CREAM} stroke={GREEN} strokeWidth={4.2} />
            </G>
            <Ellipse cx={56} cy={38} rx={3} ry={3} fill={GREEN} />
          </G>
          <Path {...arm} stroke={GREEN} strokeWidth={19} />
          <Path {...arm} stroke={CREAM} strokeWidth={12.5} />
          <G transform={move("phone")}>
            <Handset fill={CREAM} />
          </G>
          {state === "together" && (
            <G transform={move("phone2")}>
              <Handset fill={AMBER} />
            </G>
          )}
        </G>
      </Svg>
    </View>
  );
}
