import ReactECharts from "echarts-for-react";
import type { EChartsWrapperProps } from "@/types/props";

export function EChartsWrapper({ spec, onEvents, echartsRef }: EChartsWrapperProps) {
  return (
    <ReactECharts
      ref={echartsRef}
      option={spec}
      notMerge
      style={{ height: 380, width: "100%" }}
      onEvents={onEvents}
    />
  );
}
