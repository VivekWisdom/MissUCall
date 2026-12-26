import type { Pose } from "@/lib/logo-motion";
import { AMBER, CREAM, EAR, EAR_COLOUR, EAR_GAP, EYE, HEAD, RECEIVER } from "./shapes";

/** A phone receiver, around the point where the trunk holds it. */
function Receiver({ colour }: { colour: string }) {
  return (
    <>
      <path d={RECEIVER.handle} fill="none" stroke={colour} strokeWidth={RECEIVER.width} strokeLinecap="round" />
      {RECEIVER.ends.map((end) => (
        <rect key={end.x} {...end} fill={colour} />
      ))}
    </>
  );
}

/**
 * The elephant, who holds up a phone receiver with his trunk. `ground` is what is behind him: it
 * also shows as his eye and as the gap around his ear. Give `id` only when he moves: the parts are
 * then marked for useLogoMotion, and the ones that only show while moving are drawn too.
 */
export function Elephant({
  at,
  receiver,
  ground,
  id,
}: {
  at: Pose;
  receiver: string;
  ground: string;
  id?: string;
}) {
  const part = (name: keyof Pose) => {
    const { "stroke-dashoffset": strokeDashoffset, ...rest } = at[name];
    return { ...rest, ...(strokeDashoffset !== undefined && { strokeDashoffset }), ...(id && { "data-part": name }) };
  };
  const level = `${id}-ear`;
  const ear = { d: EAR, stroke: ground, strokeWidth: EAR_GAP };
  return (
    <g {...part("all")}>
      {id && (
        <>
          <clipPath id={level}>
            <rect x="-10" width="45" height="50" {...part("earLevel")} />
          </clipPath>
          <circle fill="none" stroke={AMBER} strokeWidth="2" {...part("ring1")} />
          <circle fill="none" stroke={AMBER} strokeWidth="2" {...part("ring2")} />
        </>
      )}
      <g {...part("elephant")}>
        <circle {...HEAD} fill={AMBER} />
      </g>
      <path {...part("trunk")} />
      <g {...part("elephant")}>
        <g {...part("ear")}>
          <path {...ear} fill={EAR_COLOUR} />
          {id && <path {...ear} fill={CREAM} clipPath={`url(#${level})`} />}
        </g>
        <ellipse cx={EYE.cx} cy={EYE.cy} rx={EYE.r} fill={ground} {...part("eye")} />
      </g>
      {id && (
        <path
          fill="none"
          pathLength="100"
          strokeWidth="5"
          strokeLinecap="round"
          strokeDasharray="9 220"
          {...part("voice")}
        />
      )}
      <g {...part("phone")}>
        <Receiver colour={receiver} />
      </g>
      {id && (
        <g {...part("phone2")}>
          <Receiver colour={AMBER} />
        </g>
      )}
    </g>
  );
}
