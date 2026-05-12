import { useCallback, useEffect, useRef, useState } from "react";
import { useNotebookStore } from "@/store/notebook";
import type { FilterOp } from "@/types/charts";

export function useChartFiltering(cellId: string, cellIndex: number, opId: string) {
  const applyChainAfterChart = useNotebookStore((s) => s.applyChainAfterChart);
  const isCascading = useNotebookStore((s) => s.isCascading);
  const [filterHint, setFilterHint] = useState<string | null>(null);
  const [timelineRange, setTimelineRange] = useState<{
    min: string;
    max: string;
    xCol: string;
  } | null>(null);
  const [isApplying, setIsApplying] = useState(false);
  const lastAppliedRange = useRef<string>("");

  const applyFilter = useCallback(
    async (ops: FilterOp[]) => {
      setFilterHint(null);
      setIsApplying(true);
      try {
        await applyChainAfterChart(cellIndex, cellId, ops);
      } finally {
        setIsApplying(false);
      }
    },
    [applyChainAfterChart, cellIndex, cellId],
  );

  const debounceRef = useRef<ReturnType<typeof setTimeout> | null>(null);
  useEffect(() => {
    if (opId !== "viz_timeline" || !timelineRange || isCascading || isApplying) return;

    const rangeKey = `${timelineRange.xCol}:${timelineRange.min}:${timelineRange.max}`;
    if (rangeKey === lastAppliedRange.current) return;

    if (debounceRef.current) clearTimeout(debounceRef.current);
    debounceRef.current = setTimeout(() => {
      lastAppliedRange.current = rangeKey;
      applyFilter([
        {
          op_id: "filter_range",
          params: { column: timelineRange.xCol, min: timelineRange.min, max: timelineRange.max },
        },
      ]);
    }, 700);
    return () => {
      if (debounceRef.current) clearTimeout(debounceRef.current);
    };
  }, [timelineRange, applyFilter, opId, isCascading, isApplying]);

  return {
    filterHint,
    setFilterHint,
    timelineRange,
    setTimelineRange,
    applyFilter,
    filtering: isCascading || isApplying,
  };
}
