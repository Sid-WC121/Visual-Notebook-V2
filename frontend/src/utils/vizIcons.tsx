import {
  BarChart3,
  BarChartHorizontal,
  ScatterChart,
  LineChart,
  Grid3X3,
  Map,
  PieChart,
  Box,
  AreaChart,
  Filter,
  Layout,
  BarChart4,
  Radar,
  GitBranch,
  Sun,
  Gauge,
  CandlestickChart,
  Network,
  Activity,
  type LucideIcon,
} from "lucide-react";

const ICON_MAP: Record<string, LucideIcon> = {
  "bar-chart-3": BarChart3,
  "bar-chart-horizontal": BarChartHorizontal,
  "scatter-chart": ScatterChart,
  "line-chart": LineChart,
  "grid-3x3": Grid3X3,
  map: Map,
  "pie-chart": PieChart,
  box: Box,
  "area-chart": AreaChart,
  filter: Filter,
  layout: Layout,
  "bar-chart-4": BarChart4,
  radar: Radar,
  "git-branch": GitBranch,
  sun: Sun,
  gauge: Gauge,
  "candlestick-chart": CandlestickChart,
  network: Network,
};

export function getVizIcon(name: string): LucideIcon {
  return ICON_MAP[name] ?? Activity;
}
