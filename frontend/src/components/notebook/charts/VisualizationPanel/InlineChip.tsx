import clsx from "clsx";
import { useDraggable } from "@dnd-kit/core";
import { typeBadge } from "@/lib/format";
import type { SchemaColumn } from "@/types/schema.types";
import { TYPE_BADGE_BG } from "@/constants/ui.constants";

interface InlineChipProps {
  column: SchemaColumn;
  cellId: string;
  onAssign?: () => void;
}

export function InlineChip({ column, cellId, onAssign }: InlineChipProps) {
  const { attributes, listeners, setNodeRef, isDragging } = useDraggable({
    id: `vp-chip:${cellId}:${column.name}`,
    data: { kind: "column", column: column.name, type: column.type },
  });

  return (
    <div
      ref={setNodeRef}
      {...listeners}
      {...attributes}
      onClick={onAssign}
      className={clsx(
        "inline-flex items-center gap-1.5 px-2 py-1",
        "bg-panel border border-border rounded-sm text-[11px] text-text font-mono",
        "cursor-grab active:cursor-grabbing select-none",
        "hover:bg-panel2 hover:border-border2 transition-colors",
        isDragging && "opacity-40",
      )}
    >
      <span
        className={clsx(
          "inline-flex items-center justify-center w-[16px] h-[16px]",
          "rounded-sm text-[9px] font-bold shrink-0",
          TYPE_BADGE_BG[column.type],
        )}
      >
        {typeBadge(column.type)}
      </span>
      {column.name}
    </div>
  );
}
