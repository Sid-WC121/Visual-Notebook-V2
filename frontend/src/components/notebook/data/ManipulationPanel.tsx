import { useState } from "react";
import { useOperations } from "@/hooks/api/useOperations";
import type { OperationDef } from "@/types/operations";
import { useNotebookStore } from "@/store/notebook";
import { OpForm } from "@/components/notebook/data/OpForm";
import { JoinPanel } from "@/components/notebook/join/JoinPanel";
import { DATA_OP_ICONS } from "@/constants/operations";
import { Package } from "lucide-react";
import type { JoinKind } from "@/types/joins";

export interface ManipulationPanelProps {
  stateId: string;
  cellIndex: number;
  onClose: () => void;
}

const MENU_ORDER: OperationDef["menu"][] = ["Data", "Filter", "Derive", "Group", "Join"];

export function ManipulationPanel({ stateId, cellIndex, onClose }: ManipulationPanelProps) {
  const [selectedOp, setSelectedOp] = useState<OperationDef | null>(null);
  const { data: ops } = useOperations();
  const applyChainAndCascade = useNotebookStore((s) => s.applyChainAndCascade);
  const isCascading = useNotebookStore((s) => s.isCascading);
  const cascadeError = useNotebookStore((s) => s.cascadeError);

  const dataOps = (ops?.operations ?? []).filter((o) => o.kind === "data" && o.menu !== "View");

  // Selected op is a join → open the rich JoinPanel instead of the generic form.
  if (selectedOp && selectedOp.menu === "Join") {
    return (
      <JoinPanel
        stateId={stateId}
        cellIndex={cellIndex}
        initialKind={selectedOp.id as JoinKind}
        onBack={() => setSelectedOp(null)}
        onClose={onClose}
      />
    );
  }

  if (selectedOp) {
    return (
      <OpForm
        op={selectedOp}
        stateId={stateId}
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

  // Group by menu section so the user can scan related ops quickly.
  const byMenu = new Map<string, OperationDef[]>();
  for (const op of dataOps) {
    if (!byMenu.has(op.menu)) byMenu.set(op.menu, []);
    byMenu.get(op.menu)!.push(op);
  }
  const orderedMenus = [
    ...MENU_ORDER.filter((m) => byMenu.has(m)),
    ...Array.from(byMenu.keys()).filter((m) => !MENU_ORDER.includes(m as OperationDef["menu"])),
  ];

  return (
    <div className="flex flex-col gap-3">
      <p className="text-[11px] text-textmute">Choose an operation to apply:</p>
      {orderedMenus.map((menu) => (
        <div key={menu} className="flex flex-col gap-1.5">
          <div className="flex items-center gap-2">
            <span className="text-[10px] uppercase tracking-wider font-semibold text-textmute">
              {menu}
            </span>
            <div className="flex-1 h-px bg-border" />
          </div>
          <div className="grid grid-cols-2 gap-1.5">
            {byMenu.get(menu)!.map((op) => (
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
      ))}
    </div>
  );
}
