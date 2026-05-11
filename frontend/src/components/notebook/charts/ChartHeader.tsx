import { SimpleTooltip } from "@/components/ui/Tooltip";

interface ChartHeaderProps {
  chartTitle: string;
  lineage: string[];
  filtering: boolean;
  filterHint: string | null;
  onExportPng: () => void;
  onTruncate: () => void;
}

export function ChartHeader({
  chartTitle,
  lineage,
  filtering,
  filterHint,
  onExportPng,
  onTruncate,
}: ChartHeaderProps) {
  return (
    <header className="flex items-start justify-between gap-3 px-3.5 py-2.5 bg-panel2 border-b border-border">
      <div className="flex flex-col gap-1 min-w-0">
        <div className="flex items-center gap-2">
          <span className="text-[10px] uppercase tracking-[1.4px] text-accent font-semibold flex-shrink-0">
            ▦ Chart
          </span>
          <span className="text-[12px] text-textdim">{chartTitle}</span>
        </div>
        {lineage.length > 0 && (
          <div className="flex flex-wrap gap-1">
            {lineage.map((step, i) => (
              <span
                key={i}
                className="inline-flex items-center px-1.5 py-0.5 rounded text-[10px]
                             bg-indigo-50 text-indigo-700 font-mono border border-indigo-100"
              >
                {step}
              </span>
            ))}
          </div>
        )}
      </div>
      <div className="flex items-center gap-3 ml-auto">
        {filtering && <span className="text-[11px] text-textmute animate-pulse">Filtering…</span>}
        {filterHint && !filtering && <span className="text-[11px] text-textdim">{filterHint}</span>}
        <SimpleTooltip content="Export as PNG">
          <button
            onClick={onExportPng}
            className="text-[11px] text-textmute hover:text-text transition-colors px-1"
          >
            ↓ PNG
          </button>
        </SimpleTooltip>
        <SimpleTooltip content="Delete this cell and all cells below">
          <button
            onClick={onTruncate}
            className="text-[11px] text-textmute hover:text-red-600 transition-colors px-1"
          >
            ✕
          </button>
        </SimpleTooltip>
      </div>
    </header>
  );
}
