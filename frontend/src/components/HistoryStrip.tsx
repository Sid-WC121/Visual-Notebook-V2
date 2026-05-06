import clsx from "clsx";

import { useGoto, useHistory } from "@/api/hooks";
import { formatNumber } from "@/lib/format";

/**
 * Lineage breadcrumb — root-to-current chips. Active chip is solid
 * indigo with white text; inactive ones are flat panel cards.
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
    <div className="flex items-center gap-1 px-5 py-2.5 overflow-x-auto
                    bg-panel2 border-b border-border">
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
                ? "bg-accent border-accent text-white cursor-default"
                : "bg-panel border-border text-textd hover:bg-panel3 hover:border-border2 cursor-pointer"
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
