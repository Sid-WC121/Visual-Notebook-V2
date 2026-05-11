import ReactECharts from "echarts-for-react";
import { RefObject } from "react";

interface EChartsWrapperProps {
  spec: Record<string, unknown>;
  onEvents: Record<string, (params: unknown) => void>;
  echartsRef: RefObject<ReactECharts>;
}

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
