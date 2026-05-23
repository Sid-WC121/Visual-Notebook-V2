import { useState } from "react";
import {
  Settings2,
  Filter as FilterIcon,
  Sparkles,
  Layers,
  Combine,
  Package,
  ChevronLeft,
  ChevronRight,
  CalendarDays,
  Calculator,
  Type as TextIcon,
  Table2,
  BarChart2,
  Activity,
} from "lucide-react";
import { useOperations } from "@/hooks/api/useOperations";
import type { OperationDef } from "@/types/operations";
import { useNotebookStore } from "@/store/notebook";
import { OpForm } from "@/components/notebook/data/OpForm";
import { JoinPanel } from "@/components/notebook/join/JoinPanel";
import { DATA_OP_ICONS } from "@/constants/operations";
import { Button } from "@/components/ui/Button";
import type { JoinKind } from "@/types/joins";

export interface ManipulationPanelProps {
  stateId: string;
  cellId: string;
  onClose: () => void;
}

type Menu = OperationDef["menu"];

// Display order + icons + 1-liner description for each macro-category.
const MENU_META: Array<{ id: Menu; icon: React.ReactNode; subtitle: string }> = [
  { id: "Data", icon: <Settings2 size={16} />, subtitle: "Sort, cast, fill nulls, sample" },
  { id: "Filter", icon: <FilterIcon size={16} />, subtitle: "Keep or drop rows" },
  { id: "Arithmetic", icon: <Calculator size={16} />, subtitle: "Math between numeric columns" },
  { id: "Text", icon: <TextIcon size={16} />, subtitle: "Uppercase, trim, replace, split" },
  { id: "DateTime", icon: <CalendarDays size={16} />, subtitle: "Extract parts, diff, offset" },
  { id: "Derive", icon: <Sparkles size={16} />, subtitle: "Conditional & labelled columns" },
  { id: "Group", icon: <Layers size={16} />, subtitle: "Aggregate by key" },
  { id: "Reshape", icon: <Table2 size={16} />, subtitle: "Pivot & unpivot tables" },
  { id: "Stats", icon: <BarChart2 size={16} />, subtitle: "Value counts, describe()" },
  { id: "Window", icon: <Activity size={16} />, subtitle: "Rolling, rank, % of total" },
  { id: "Join", icon: <Combine size={16} />, subtitle: "Combine with another dataset" },
];

export function ManipulationPanel({ stateId, cellId, onClose }: ManipulationPanelProps) {
  // 3-level navigation:
  //   1. selectedMenu === null               → macro-category grid
  //   2. selectedMenu !== null, selectedOp == null → ops of that menu
  //   3. selectedOp !== null                  → form / JoinPanel
  const [selectedMenu, setSelectedMenu] = useState<Menu | null>(null);
  const [selectedOp, setSelectedOp] = useState<OperationDef | null>(null);

  const { data: ops } = useOperations();
  const applyChainAndCascade = useNotebookStore((s) => s.applyChainAndCascade);
  const isCascading = useNotebookStore((s) => s.isCascading);
  const cascadeError = useNotebookStore((s) => s.cascadeError);

  const dataOps = (ops?.operations ?? []).filter((o) => o.kind === "data" && o.menu !== "View");

  // Level 2 shortcut: the Join macro skips the operation list and goes
  // straight to the JoinPanel, which already has its own Inner/Left/Outer/
  // Anti/Union selector inside. Showing the 5 ops as a flat list before
  // the panel was redundant.
  if (selectedMenu === "Join") {
    return (
      <JoinPanel
        stateId={stateId}
        cellId={cellId}
        initialKind={(selectedOp?.id as JoinKind | undefined) ?? "join_inner"}
        onBack={() => {
          setSelectedOp(null);
          setSelectedMenu(null);
        }}
        onClose={onClose}
      />
    );
  }

  // Level 3: selected operation is a Join from somewhere else (legacy path).
  if (selectedOp && selectedOp.menu === "Join") {
    return (
      <JoinPanel
        stateId={stateId}
        cellId={cellId}
        initialKind={selectedOp.id as JoinKind}
        onBack={() => setSelectedOp(null)}
        onClose={onClose}
      />
    );
  }

  // Level 3: selected operation has a generic form.
  if (selectedOp) {
    return (
      <OpForm
        op={selectedOp}
        stateId={stateId}
        onBack={() => setSelectedOp(null)}
        onApply={async (values) => {
          await applyChainAndCascade(cellId, [{ op_id: selectedOp.id, params: values }]);
          if (!useNotebookStore.getState().cascadeError) onClose();
        }}
        isPending={isCascading}
        error={cascadeError}
      />
    );
  }

  // Build map of ops grouped by menu (used for both counts on the macro tiles
  // AND the list shown after the user picks a macro).
  const opsByMenu = new Map<Menu, OperationDef[]>();
  for (const op of dataOps) {
    if (!opsByMenu.has(op.menu)) opsByMenu.set(op.menu, []);
    opsByMenu.get(op.menu)!.push(op);
  }

  // Level 2: a macro was picked → show its ops with a Back button.
  if (selectedMenu) {
    const opsInMenu = opsByMenu.get(selectedMenu) ?? [];
    const meta = MENU_META.find((m) => m.id === selectedMenu);
    return (
      <div className="flex flex-col gap-3">
        <Button
          variant="ghost"
          size="sm"
          onClick={() => setSelectedMenu(null)}
          className="px-1 -ml-1 text-textdim hover:text-text self-start"
        >
          <ChevronLeft size={14} /> Back
        </Button>
        <div className="flex items-center gap-2">
          <span className="text-accent">{meta?.icon}</span>
          <h3 className="text-[14px] font-bold text-text">{selectedMenu}</h3>
          <span className="text-[10px] text-textmute font-mono">
            {opsInMenu.length} ops
          </span>
        </div>
        <div className="grid grid-cols-2 gap-1.5">
          {opsInMenu.map((op) => (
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

  // Level 1: macro-category grid.
  return (
    <div className="flex flex-col gap-3">
      <p className="text-[11px] text-textmute">Choose a category:</p>
      <div className="grid grid-cols-1 gap-1.5">
        {MENU_META.map((m) => {
          const count = opsByMenu.get(m.id)?.length ?? 0;
          // Hide categories that don't have any ops on this dataset/branch.
          if (count === 0) return null;
          return (
            <button
              key={m.id}
              onClick={() => setSelectedMenu(m.id)}
              className="group flex items-center gap-3 px-3.5 py-3 rounded-lg border border-border bg-panel text-left hover:bg-panel2 hover:border-accent/50 transition-colors"
            >
              <span className="flex items-center justify-center w-9 h-9 rounded-lg bg-accent50 text-accent shrink-0">
                {m.icon}
              </span>
              <div className="min-w-0 flex-1">
                <div className="flex items-center gap-2">
                  <span className="text-[13px] font-semibold text-text">{m.id}</span>
                  <span className="text-[10px] font-mono text-textmute">
                    {count} {count === 1 ? "op" : "ops"}
                  </span>
                </div>
                <p className="text-[11px] text-textdim mt-0.5 leading-snug">{m.subtitle}</p>
              </div>
              <ChevronRight
                size={14}
                className="text-textmute group-hover:text-accent shrink-0 transition-colors"
              />
            </button>
          );
        })}
      </div>
    </div>
  );
}
