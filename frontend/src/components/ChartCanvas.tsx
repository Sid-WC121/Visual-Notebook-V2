import ReactECharts from "echarts-for-react";

import { MapCanvas } from "./MapCanvas";
import { SchemaView } from "./SchemaView";
import { useUIStore } from "@/store/ui";

/**
 * Polymorphic viz output:
 *   `kind: 'map'`        → Leaflet
 *   `kind: 'schema'`     → schema card grid
 *   `kind: 'row_count'`  → big number
 *   default              → ECharts (regular chart spec)
 *
 * Hidden until a chart/view has been produced.
 */
export function ChartCanvas() {
  const chart = useUIStore((s) => s.currentChart);
  if (!chart) return null;

  const kind = (chart as { kind?: string }).kind;

  if (kind === "map") return <MapCanvas payload={chart as never} />;
  if (kind === "schema") return <SchemaView payload={chart as never} />;
  if (kind === "row_count")
    return <RowCountView count={(chart as { count: number }).count} />;

  return (
    <section className="bg-panel border border-border rounded-lg m-2 p-2 shadow-card">
      <ReactECharts
        option={chart}
        // `notMerge` replaces the option entirely on each render. Default
        // is *merge*, which leaks axis/series config across chart-type
        // switches (e.g. histogram's category xAxis bleeding into scatter's
        // value xAxis). Always replace.
        notMerge
        lazyUpdate={false}
        style={{ height: 420, width: "100%" }}
        opts={{ renderer: "canvas" }}
      />
    </section>
  );
}

function RowCountView({ count }: { count: number }) {
  return (
    <section className="bg-panel border border-border rounded-lg m-2 p-12 shadow-card
                        flex flex-col items-center justify-center">
      <div className="text-[11px] uppercase tracking-[1.4px] text-textmute font-semibold mb-3">
        Current state
      </div>
      <div className="text-6xl font-bold leading-none font-mono mb-3 text-accent">
        {count.toLocaleString()}
      </div>
      <div className="text-[13px] text-textdim">
        {count === 1 ? "row" : "rows"} after current operation chain
      </div>
    </section>
  );
}
