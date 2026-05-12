import { SimpleTooltip } from "@/components/ui/Tooltip";
import { Label } from "@/components/ui/Label";
import { Badge } from "@/components/ui/Badge";
import { BarChart3, Download, X, ChevronRight } from "lucide-react";
import React from "react";
import { cn } from "@/utils/cn";

export interface ChartHeaderProps {
  chartTitle: string;
  lineage: string[];
  filtering: boolean;
  filterHint: string | null;
  onExportPng: () => void;
  onTruncate: () => void;
}

export function ChartHeader({
  lineage,
  filtering,
  filterHint,
  onExportPng,
  onTruncate,
}: ChartHeaderProps) {
  const scrollRef = React.useRef<HTMLDivElement>(null);
  const [overflow, setOverflow] = React.useState({ left: false, right: false });

  const checkScroll = () => {
    const el = scrollRef.current;
    if (el) {
      setOverflow({
        left: el.scrollLeft > 4,
        right: el.scrollLeft + el.clientWidth < el.scrollWidth - 4,
      });
    }
  };

  React.useEffect(() => {
    const el = scrollRef.current;
    if (el) {
      el.scrollLeft = el.scrollWidth;
      const timer = setTimeout(checkScroll, 0);
      el.addEventListener("scroll", checkScroll);
      window.addEventListener("resize", checkScroll);
      return () => {
        clearTimeout(timer);
        el.removeEventListener("scroll", checkScroll);
        window.removeEventListener("resize", checkScroll);
      };
    }
  }, [lineage]);

  const maskClass = React.useMemo(() => {
    if (overflow.left && overflow.right) return "mask-fade-both";
    if (overflow.left) return "mask-fade-left";
    if (overflow.right) return "mask-fade-right";
    return "";
  }, [overflow]);

  return (
    <header className="flex items-center justify-between gap-3 px-3.5 py-2.5 bg-panel2 border-b border-border h-[52px]">
      <div className="flex items-center gap-2 min-w-0 flex-1">
        <Label
          variant="accent"
          size="sm"
          tracking="wider"
          className="shrink-0 flex items-center gap-1.5"
        >
          <BarChart3 size={14} /> Chart
        </Label>
        <div className="w-px h-3 bg-border shrink-0" />
        <div className="relative flex-1 min-w-0 h-full flex items-center">
          <div
            ref={scrollRef}
            className={cn(
              "flex items-center gap-1 overflow-x-auto no-scrollbar transition-[mask-image]",
              maskClass,
            )}
          >
            <div className="flex items-center gap-1 shrink-0 pl-1">
              {lineage.map((step, i) => (
                <React.Fragment key={i}>
                  {i > 0 && <ChevronRight size={10} className="text-textmute shrink-0" />}
                  <SimpleTooltip content={step}>
                    <Badge variant="indigo" className="cursor-default whitespace-nowrap">
                      {step}
                    </Badge>
                  </SimpleTooltip>
                </React.Fragment>
              ))}
            </div>
          </div>
        </div>
      </div>
      <div className="flex items-center gap-3 ml-auto shrink-0">
        {filtering && (
          <span className="text-[11px] text-textmute animate-pulse whitespace-nowrap">
            Filtering…
          </span>
        )}
        {filterHint && !filtering && (
          <span className="text-[11px] text-textdim whitespace-nowrap">{filterHint}</span>
        )}
        <SimpleTooltip content="Export as PNG">
          <button
            onClick={onExportPng}
            className="text-[11px] text-textmute hover:text-text transition-colors flex items-center gap-1 h-6 px-1.5 whitespace-nowrap"
          >
            <Download size={12} /> PNG
          </button>
        </SimpleTooltip>
        <SimpleTooltip content="Delete this cell and all cells below">
          <button
            onClick={onTruncate}
            className="text-[11px] text-textmute hover:text-danger transition-colors flex items-center justify-center h-6 w-6 rounded-md hover:bg-danger/5 shrink-0"
          >
            <X size={15} />
          </button>
        </SimpleTooltip>
      </div>
    </header>
  );
}
