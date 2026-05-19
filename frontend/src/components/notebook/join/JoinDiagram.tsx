import clsx from "clsx";
import type { JoinKind } from "@/types/joins";

/**
 * Tiny SVG Venn diagram that previews which rows the chosen join keeps.
 * Used as both an icon next to the join-type buttons and as a hero
 * illustration at the top of the JoinPanel.
 */
export interface JoinDiagramProps {
  kind: JoinKind;
  size?: number;
  active?: boolean;
}

const FILL_ON = "var(--color-accent)";
const FILL_OFF = "transparent";
const STROKE = "var(--color-accent)";

interface VennMask {
  leftOnly: boolean;
  intersection: boolean;
  rightOnly: boolean;
}

const MASKS: Record<JoinKind, VennMask> = {
  join_inner: { leftOnly: false, intersection: true, rightOnly: false },
  join_left: { leftOnly: true, intersection: true, rightOnly: false },
  join_outer: { leftOnly: true, intersection: true, rightOnly: true },
  join_anti: { leftOnly: true, intersection: false, rightOnly: false },
  union_rows: { leftOnly: true, intersection: true, rightOnly: true },
};

export function JoinDiagram({ kind, size = 36, active = false }: JoinDiagramProps) {
  const m = MASKS[kind];
  const opacity = active ? 1 : 0.85;
  const stroke = active ? STROKE : "var(--color-textmute)";

  // Union has a special "stacked rows" visual; the others use a Venn diagram.
  if (kind === "union_rows") {
    return (
      <svg
        width={size}
        height={size}
        viewBox="0 0 48 32"
        fill="none"
        xmlns="http://www.w3.org/2000/svg"
        className={clsx(active && "drop-shadow-sm")}
      >
        <rect
          x="6"
          y="4"
          width="36"
          height="9"
          rx="2"
          fill={active ? FILL_ON : "var(--color-accent50)"}
          stroke={stroke}
          strokeWidth="1.4"
          opacity={opacity}
        />
        <rect
          x="6"
          y="19"
          width="36"
          height="9"
          rx="2"
          fill={active ? FILL_ON : "var(--color-accent50)"}
          stroke={stroke}
          strokeWidth="1.4"
          opacity={opacity}
        />
      </svg>
    );
  }

  return (
    <svg
      width={size}
      height={size}
      viewBox="0 0 48 32"
      xmlns="http://www.w3.org/2000/svg"
      className={clsx(active && "drop-shadow-sm")}
    >
      <defs>
        <clipPath id={`clip-l-${kind}`}>
          <circle cx="20" cy="16" r="11" />
        </clipPath>
        <clipPath id={`clip-r-${kind}`}>
          <circle cx="28" cy="16" r="11" />
        </clipPath>
      </defs>

      {/* Left only */}
      <circle
        cx="20"
        cy="16"
        r="11"
        fill={m.leftOnly ? FILL_ON : FILL_OFF}
        opacity={m.leftOnly ? opacity : 0}
      />
      {/* Right only */}
      <circle
        cx="28"
        cy="16"
        r="11"
        fill={m.rightOnly ? FILL_ON : FILL_OFF}
        opacity={m.rightOnly ? opacity : 0}
      />
      {/* Intersection (clip-on-clip pattern via second circle clipped by first) */}
      <g clipPath={`url(#clip-l-${kind})`}>
        <circle
          cx="28"
          cy="16"
          r="11"
          fill={m.intersection ? FILL_ON : FILL_OFF}
          opacity={m.intersection ? opacity : 0}
        />
      </g>
      {/* Outlines */}
      <circle cx="20" cy="16" r="11" fill="none" stroke={stroke} strokeWidth="1.4" />
      <circle cx="28" cy="16" r="11" fill="none" stroke={stroke} strokeWidth="1.4" />
    </svg>
  );
}
