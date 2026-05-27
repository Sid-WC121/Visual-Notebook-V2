/**
 * BranchLab brand mark — a tiny lineage tree (root + two children) in a
 * fuchsia square. The shape mirrors the whiteboard the app builds, so the
 * logo doubles as a visual hint of what the product does.
 *
 * Single fucsia background (`#d946ef`, Tailwind's `fuchsia-500`) keeps it
 * legible at favicon size; the white tree on top provides high contrast.
 */
export interface BranchLabLogoProps {
  className?: string;
}

export function BranchLabLogo({ className }: BranchLabLogoProps) {
  return (
    <svg
      viewBox="0 0 32 32"
      xmlns="http://www.w3.org/2000/svg"
      className={className}
      aria-label="BranchLab"
      role="img"
    >
      <rect width="32" height="32" rx="6" fill="#d946ef" />
      <g stroke="white" strokeWidth="2" strokeLinecap="round">
        <path d="M16 11 L10 22" />
        <path d="M16 11 L22 22" />
      </g>
      <circle cx="16" cy="11" r="3" fill="white" />
      <circle cx="10" cy="22" r="2.5" fill="white" />
      <circle cx="22" cy="22" r="2.5" fill="white" />
    </svg>
  );
}
