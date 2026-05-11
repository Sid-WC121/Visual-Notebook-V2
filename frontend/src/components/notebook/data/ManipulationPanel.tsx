import { useState } from "react";
import { useOperations } from "@/hooks/useOperations";
import type { OperationDef } from "@/types/operations";
import type { TableCellData } from "@/types/notebook";
import { useNotebookStore } from "@/store/notebook";
import { OpForm } from "@/components/notebook/data/OpForm";

const DATA_OP_ICONS: Record<string, string> = {
  filter_range: "⊂",
  filter_equals: "=",
  filter_in_values: "∈",
  filter_text_contains: "∋",
  filter_not_null: "≠∅",
  filter_null: "=∅",
  drop_rows_any_null: "✂∅",
  keep_rows_any_null: "⊃∅",
  group_by: "⊞",
  sort_by: "↕",
  keep_top_n: "⊤",
  drop_column: "⌫",
  rename_column: "✏",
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
            <span className="text-[14px] text-accent font-mono w-6 flex-shrink-0 whitespace-nowrap">
              {DATA_OP_ICONS[op.id] ?? "◈"}
            </span>
            {op.label}
          </button>
        ))}
      </div>
    </div>
  );
}
