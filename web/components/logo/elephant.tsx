import type { Pose } from "@/lib/logo-motion";
import { AMBER, EAR, HEAD } from "./shapes";

/** One end of the phone line, around the point where the trunk meets it. */
function Handset({ fill, holes }: { fill: string; holes: string }) {
  return (
    <>
      <rect x="-11" y="-12" width="22" height="16" rx="5.5" fill={fill} />
      <circle cx="-5.4" cy="-4" r="1.9" fill={holes} />
      <circle cy="-4" r="1.9" fill={holes} />
      <circle cx="5.4" cy="-4" r="1.9" fill={holes} />
    </>
  );
}

/**
 * The elephant in the icon, whose trunk is also a phone. `line` colours the trunk and `ground` is what is behind it,
 * which also shows as the thin gaps. Give `id` only when it moves: the parts are then marked for
 * useLogoMotion, and the ones that only show while moving are drawn too.
 */
export function Elephant({
  at,
  line,
  ground,
  ear,
  id,
}: {
  at: Pose;
  line: string;
  ground: string;
  ear: string;
  id?: string;
}) {
  const part = (name: keyof Pose) => {
    const { "stroke-dashoffset": strokeDashoffset, ...rest } = at[name];
    return { ...rest, ...(strokeDashoffset !== undefined && { strokeDashoffset }), ...(id && { "data-part": name }) };
  };
  const level = `${id}-ear`;
  return (
    <g {...part("all")}>
      {id && (
        <>
          <clipPath id={level}>
            <rect x="-10" width="40" height="50" {...part("earLevel")} />
          </clipPath>
          <circle fill="none" stroke={AMBER} strokeWidth="2" {...part("ring1")} />
          <circle fill="none" stroke={AMBER} strokeWidth="2" {...part("ring2")} />
        </>
      )}
      <g {...part("elephant")}>
        <path d={HEAD} fill={AMBER} />
        <g {...part("ear")}>
          <path d={EAR} fill={id ? "#b98228" : ear} stroke={ground} strokeWidth="4.2" />
          {id && (
            <path d={EAR} fill={ear} stroke={ground} strokeWidth="4.2" clipPath={`url(#${level})`} />
          )}
        </g>
        <ellipse cx="56" cy="38" rx="3" fill={ground} {...part("eye")} />
      </g>
      <path fill="none" stroke={ground} strokeWidth="19" strokeLinecap="round" {...part("gap")} />
      <path fill="none" stroke={line} strokeWidth="12.5" strokeLinecap="round" {...part("trunk")} />
      {id && (
        <path fill="none" strokeWidth="5" strokeLinecap="round" strokeDasharray="9 220" {...part("voice")} />
      )}
      <g {...part("phone")}>
        <Handset fill={line} holes={ground} />
      </g>
      {id && (
        <g {...part("phone2")}>
          <Handset fill={AMBER} holes={ground} />
        </g>
      )}
    </g>
  );
}
