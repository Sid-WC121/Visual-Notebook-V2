import { useState } from "react";
import { useOperations } from "@/hooks/useOperations";
import type { OperationDef } from "@/types/operations.types";
import type { TableCellData } from "@/types/notebook.types";
import { useNotebookStore } from "@/store/notebook";
import { OpForm } from "@/components/notebook/data/OpForm";
import {
  ArrowUpDown,
  ChevronUp,
  Trash2,
  Type,
  Filter,
  ListFilter,
  BetweenHorizontalEnd,
  Search,
  Ban,
  CircleDot,
  Eraser,
  Package,
  Table,
} from "lucide-react";

const DATA_OP_ICONS: Record<string, React.ReactNode> = {
  sort_by: <ArrowUpDown size={14} />,
  keep_top_n: <ChevronUp size={14} />,
  drop_column: <Trash2 size={14} />,
  rename_column: <Type size={14} />,
  filter_range: <BetweenHorizontalEnd size={14} />,
  filter_equals: <Filter size={14} />,
  filter_in_values: <ListFilter size={14} />,
  filter_text_contains: <Search size={14} />,
  filter_not_null: <CircleDot size={14} />,
  filter_null: <Ban size={14} />,
  drop_rows_any_null: <Eraser size={14} />,
  keep_rows_any_null: <Table size={14} />,
  group_by: <Package size={14} />,
};

interface ManipulationPanelProps {
  cell: TableCellData;
  cellIndex: number;
  onClose: () => void;
}

export function ManipulationPanel({ cell, cellIndex, onClose }: ManipulationPanelProps) {
  const [selectedOp, setSelectedOp] = useState<OperationDef | null>(null);
  const { data: ops } = useOperations();
  const applyChainAndCascade = useNotebookStore((s) => s.applyChainAndCascade);
  const isCascading = useNotebookStore((s) => s.isCascading);
  const cascadeError = useNotebookStore((s) => s.cascadeError);

  const dataOps = (ops?.operations ?? []).filter((o) => o.kind === "data" && o.menu !== "View");

  if (selectedOp) {
    return (
      <OpForm
        op={selectedOp}
        stateId={cell.stateId}
        onBack={() => setSelectedOp(null)}
        onApply={async (values) => {
          await applyChainAndCascade(cellIndex, [{ op_id: selectedOp.id, params: values }]);
          if (!useNotebookStore.getState().cascadeError) onClose();
        }}
        isPending={isCascading}
        error={cascadeError}
      />
    );
  }

  return (
    <div className="flex flex-col gap-1.5">
      <p className="text-[11px] text-textmute mb-1">Choose an operation to apply:</p>
      <div className="grid grid-cols-2 gap-1.5">
        {dataOps.map((op) => (
          <button
            key={op.id}
            onClick={() => setSelectedOp(op)}
            className="flex items-center gap-2 px-3 py-2 rounded-lg border border-border bg-panel text-left text-[12px] text-text font-medium hover:bg-panel2 hover:border-border2 transition-colors"
          >
            <span className="text-accent w-6 shrink-0 flex justify-center">
              {DATA_OP_ICONS[op.id] ?? <Package size={14} />}
            </span>
            {op.label}
          </button>
        ))}
      </div>
    </div>
  );
}
