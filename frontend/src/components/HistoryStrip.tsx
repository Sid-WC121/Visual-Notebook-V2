import clsx from "clsx";

import { useGoto, useHistory } from "@/api/hooks";
import { formatNumber } from "@/lib/format";

/**
 * Lineage breadcrumb — root-to-current chips. Clicking a chip moves the
 * cursor (no branching here; that happens implicitly when the user
 * applies a new op while on a non-leaf state, server-side).
 */
export function HistoryStrip() {
  const { data } = useHistory(true);
  const goto = useGoto();

  if (!data) return null;

  const byId = new Map(data.states.map((s) => [s.id, s]));
  const lineage = data.lineage_ids
    .map((id) => byId.get(id))
    .filter(Boolean) as NonNullable<ReturnType<typeof byId.get>>[];

  return (
    <div className="flex items-center gap-1 px-5 py-3 overflow-x-auto
                    bg-[#14141a] border-b border-border">
      {lineage.map((s, i) => (
        <div key={s.id} className="flex items-center">
          {i > 0 && <span className="px-1.5 text-textmute text-[12px]">→</span>}
          <button
            onClick={() => !s.is_current && goto.mutate(s.id)}
            disabled={s.is_current}
            className={clsx(
              "px-3 py-1.5 rounded-full text-[12px] font-medium whitespace-nowrap",
              "border transition-colors",
              s.is_current
                ? "bg-gradient-to-b from-accent to-[#4f46e5] border-[#4f46e5] text-white shadow-glow cursor-default"
                : "bg-panel2 border-border text-textd hover:bg-panel3 hover:border-border2 cursor-pointer"
            )}
          >
            {s.description}
            <span className="ml-2 opacity-70 font-mono">{formatNumber(s.count)}</span>
          </button>
        </div>
      ))}
    </div>
  );
}
