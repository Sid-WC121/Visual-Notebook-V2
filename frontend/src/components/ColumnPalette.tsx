import { useDraggable } from "@dnd-kit/core";
import clsx from "clsx";

import { useSchema } from "@/api/hooks";
import type { ColumnType, SchemaColumn } from "@/api/types";
import { typeBadge } from "@/lib/format";

const TYPE_GROUPS: { type: ColumnType; label: string }[] = [
  { type: "numeric", label: "Numeric" },
  { type: "temporal", label: "Temporal" },
  { type: "categorical", label: "Categorical" },
  { type: "boolean", label: "Boolean" },
  { type: "other", label: "Other" },
];

const ICON_BG: Record<ColumnType, string> = {
  numeric: "bg-accent/15 text-accentl",
  categorical: "bg-success/15 text-emerald-300",
  temporal: "bg-warn/15 text-amber-300",
  boolean: "bg-pink/15 text-pink-300",
  other: "bg-border text-textdim",
};

interface ChipProps { column: SchemaColumn; }

/** Single draggable chip — uses `@dnd-kit/core` for drag state. */
function Chip({ column }: ChipProps) {
  const { attributes, listeners, setNodeRef, isDragging } = useDraggable({
    id: `chip:${column.name}`,
    data: { kind: "column", column: column.name, type: column.type },
  });

  return (
    <div
      ref={setNodeRef}
      {...listeners}
      {...attributes}
      className={clsx(
        "inline-flex items-center gap-2 px-2.5 py-1.5",
        "bg-panel2 border border-border rounded-md text-[12px] text-text",
        "font-mono cursor-grab active:cursor-grabbing select-none",
        "hover:bg-panel3 hover:border-border2 transition-colors",
        isDragging && "opacity-40"
      )}
    >
      <span
        className={clsx(
          "inline-flex items-center justify-center w-[18px] h-[18px]",
          "rounded text-[11px] font-bold flex-shrink-0",
          ICON_BG[column.type]
        )}
      >
        {typeBadge(column.type)}
      </span>
      {column.name}
    </div>
  );
}

/** Sidebar palette — chips grouped by column type. */
export function ColumnPalette() {
  const { data } = useSchema(true);

  const grouped = new Map<ColumnType, SchemaColumn[]>();
  for (const col of data?.columns ?? []) {
    const list = grouped.get(col.type) ?? [];
    list.push(col);
    grouped.set(col.type, list);
  }

  return (
    <aside className="w-[240px] flex-shrink-0 bg-[#14141a] border-r border-border
                      px-3 py-3.5 overflow-y-auto">
      <h2 className="text-[11px] uppercase tracking-[1.4px] text-textmute font-semibold mb-3.5">
        Columns
      </h2>
      {(!data || data.columns.length === 0) ? (
        <p className="text-textmute text-[13px] px-1">
          Load a dataset to see columns.
        </p>
      ) : (
        TYPE_GROUPS.map(({ type, label }) => {
          const cols = grouped.get(type) ?? [];
          if (cols.length === 0) return null;
          return (
            <section key={type} className="mb-3.5">
              <h3 className="text-[10px] uppercase tracking-[1.2px] text-accentl
                             font-semibold mb-2 mx-1 opacity-85">
                {label}
              </h3>
              <div className="flex flex-col gap-1.5">
                {cols.map((c) => <Chip key={c.name} column={c} />)}
              </div>
            </section>
          );
        })
      )}
    </aside>
  );
}
