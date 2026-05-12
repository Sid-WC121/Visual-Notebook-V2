import { ChartCellView } from "@/components/notebook/cells/ChartCellView";
import { TableCellView } from "@/components/notebook/cells/TableCellView";
import type { CellWrapperProps } from "@/types/props";

export function CellWrapper({ cell, index }: CellWrapperProps) {
  if (cell.type === "table") {
    return <TableCellView cell={cell} cellIndex={index} isRoot={index === 0} />;
  }
  if (cell.type === "chart") {
    return <ChartCellView cell={cell} cellIndex={index} />;
  }
  return null;
}
