import clsx from "clsx";

import { usePreview, useSchema } from "@/api/hooks";
import type { ColumnType } from "@/api/types";
import { formatCellValue, typeBadge } from "@/lib/format";

const TYPE_BADGE_BG: Record<ColumnType, string> = {
  numeric: "bg-accent/15 text-accentl",
  categorical: "bg-success/15 text-emerald-300",
  temporal: "bg-warn/15 text-amber-300",
  boolean: "bg-pink/15 text-pink-300",
  other: "bg-border text-textdim",
};

/**
 * Top-50 preview of the current state. Custom HTML table — sticky
 * header, alternating rows, hover highlight, type badges in header.
 * Right-aligns numeric cells, italicises nulls.
 */
export function TablePreview() {
  const { data: preview, isLoading } = usePreview(true, 50);
  const { data: schema } = useSchema(true);

  if (isLoading) {
    return (
      <section className="bg-panel border border-border rounded-[10px] m-2 p-12 text-center
                          shadow-card text-textmute">
        Loading preview…
      </section>
    );
  }

  if (!preview) return null;

  const typeByCol = new Map(
    (schema?.columns ?? []).map((c) => [c.name, c.type])
  );

  return (
    <section className="bg-panel border border-border rounded-[10px] m-2 shadow-card overflow-hidden">
      <header className="flex items-center justify-between px-3.5 py-2.5
                         bg-[#14141a] border-b border-[#22222a]">
        <h3 className="text-[11px] uppercase tracking-[1.4px] text-textmute font-semibold">
          Preview
        </h3>
        <div className="font-mono text-[11px] text-textdim flex items-center gap-2">
          <span>showing <b className="text-text font-semibold">{preview.shown}</b></span>
          <span>of <b className="text-text font-semibold">{preview.total.toLocaleString()}</b></span>
          <span>· <b className="text-text font-semibold">{preview.columns.length}</b> cols</span>
        </div>
      </header>

      <div className="max-h-[480px] overflow-auto bg-panel">
        <table className="w-full border-separate border-spacing-0 font-mono text-[12px]">
          <thead className="sticky top-0 z-[1]">
            <tr>
              {preview.columns.map((name) => {
                const t = (typeByCol.get(name) ?? "other") as ColumnType;
                return (
                  <th
                    key={name}
                    className="text-left px-3 py-2 bg-panel2 border-b border-border
                               text-[11px] uppercase tracking-[0.6px] font-semibold
                               text-textd whitespace-nowrap font-sans"
                  >
                    <span className="inline-flex items-center gap-1.5">
                      <span
                        className={clsx(
                          "inline-flex items-center justify-center w-[18px] h-[18px]",
                          "rounded text-[10px] font-bold",
                          TYPE_BADGE_BG[t]
                        )}
                      >
                        {typeBadge(t)}
                      </span>
                      {name}
                    </span>
                  </th>
                );
              })}
            </tr>
          </thead>
          <tbody>
            {preview.rows.map((row, ri) => (
              <tr
                key={ri}
                className={clsx(
                  "transition-colors",
                  ri % 2 === 1 && "bg-[#18181d]",
                  "hover:!bg-panel3"
                )}
              >
                {row.map((cell, ci) => {
                  const t = (typeByCol.get(preview.columns[ci]) ?? "other") as ColumnType;
                  if (cell === null || cell === undefined) {
                    return (
                      <td key={ci}
                          className="px-3 py-1.5 border-b border-[#1c1c22]
                                     text-textmute italic opacity-70 max-w-[260px] truncate">
                        null
                      </td>
                    );
                  }
                  if (t === "numeric") {
                    return (
                      <td key={ci}
                          className="px-3 py-1.5 border-b border-[#1c1c22]
                                     text-textd text-right max-w-[260px] truncate">
                        {formatCellValue(cell)}
                      </td>
                    );
                  }
                  if (t === "boolean") {
                    const truthy = String(cell).toLowerCase() === "true" || cell === true;
                    return (
                      <td key={ci}
                          className={clsx(
                            "px-3 py-1.5 border-b border-[#1c1c22] max-w-[260px] truncate",
                            truthy ? "text-emerald-300" : "text-pink-300"
                          )}>
                        {String(cell).toLowerCase()}
                      </td>
                    );
                  }
                  return (
                    <td key={ci}
                        className="px-3 py-1.5 border-b border-[#1c1c22]
                                   text-text max-w-[260px] truncate">
                      {formatCellValue(cell)}
                    </td>
                  );
                })}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </section>
  );
}
