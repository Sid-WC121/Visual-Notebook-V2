import clsx from "clsx";
import { useState } from "react";
import { usePreview } from "@/hooks/usePreview";
import { useSchema } from "@/hooks/useSchema";
import type { ColumnType } from "@/types/schema";
import { formatCellValue, typeBadge } from "@/utils/format";
import { TYPE_BADGE_BG } from "@/constants/ui";
import { Button } from "@/components/ui/Button";
import { Label } from "@/components/ui/Label";
import { SimpleTooltip } from "@/components/ui/Tooltip";
import type { TablePreviewProps } from "@/types/props";

const PAGE_SIZE = 50;

export function TablePreview({ stateId }: TablePreviewProps) {
  const [offset, setOffset] = useState(0);

  const { data: preview, isFetching } = usePreview(stateId, PAGE_SIZE, offset);
  const { data: schema } = useSchema(stateId);

  if (!preview) {
    return (
      <section
        className="bg-panel border border-border rounded-lg m-2 p-12 text-center
                          shadow-card text-textmute"
      >
        Loading preview…
      </section>
    );
  }

  const typeByCol = new Map((schema?.columns ?? []).map((c) => [c.name, c.type]));

  const total = preview.total;
  const start = preview.offset;
  const end = preview.offset + preview.shown;
  const hasPrev = offset > 0;
  const hasNext = end < total;
  const lastPageOffset = Math.max(0, Math.floor((total - 1) / PAGE_SIZE) * PAGE_SIZE);

  return (
    <section className="bg-panel border border-border rounded-lg shadow-card overflow-hidden">
      <header
        className="flex items-center justify-between gap-3 px-3.5 py-2.5
                         bg-panel2 border-b border-border flex-wrap"
      >
        <Label variant="mute" tracking="wider" size="sm">
          Preview
        </Label>
        <div className="flex items-center gap-3 ml-auto">
          <div className="font-mono text-[11px] text-textdim">
            rows <b className="text-text font-semibold">{(start + 1).toLocaleString()}</b>
            {"–"}
            <b className="text-text font-semibold">{end.toLocaleString()}</b>
            {" of "}
            <b className="text-text font-semibold">{total.toLocaleString()}</b>
            {" · "}
            <b className="text-text font-semibold">{preview.columns.length}</b> cols
          </div>

          <div className="flex items-center gap-0.5">
            <SimpleTooltip content="First page">
              <Button
                variant="pagination"
                size="square"
                onClick={() => setOffset(0)}
                disabled={!hasPrev}
                aria-label="First"
              >
                «
              </Button>
            </SimpleTooltip>
            <SimpleTooltip content="Previous page">
              <Button
                variant="pagination"
                size="square"
                onClick={() => setOffset(Math.max(0, offset - PAGE_SIZE))}
                disabled={!hasPrev}
                aria-label="Previous"
              >
                ‹
              </Button>
            </SimpleTooltip>
            <SimpleTooltip content="Next page">
              <Button
                variant="pagination"
                size="square"
                onClick={() => setOffset(offset + PAGE_SIZE)}
                disabled={!hasNext}
                aria-label="Next"
              >
                ›
              </Button>
            </SimpleTooltip>
            <SimpleTooltip content="Last page">
              <Button
                variant="pagination"
                size="square"
                onClick={() => setOffset(lastPageOffset)}
                disabled={!hasNext}
                aria-label="Last"
              >
                »
              </Button>
            </SimpleTooltip>
          </div>
        </div>
      </header>

      <div
        className={clsx(
          "max-h-100 overflow-auto bg-panel transition-opacity",
          isFetching && "opacity-70",
        )}
      >
        <table className="w-full border-separate border-spacing-0 font-mono text-[12px]">
          <thead className="sticky top-0 z-1">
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
                          "inline-flex items-center justify-center w-4.5 h-4.5",
                          "rounded-sm text-[10px] font-bold",
                          TYPE_BADGE_BG[t],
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
                  ri % 2 === 1 && "bg-panel2",
                  "hover:bg-accent50!",
                )}
              >
                {row.map((cell, ci) => {
                  const t = (typeByCol.get(preview.columns[ci]) ?? "other") as ColumnType;
                  if (cell === null || cell === undefined) {
                    return (
                      <td
                        key={ci}
                        className="px-3 py-1.5 border-b border-border
                                     text-textmute italic max-w-65 truncate"
                      >
                        null
                      </td>
                    );
                  }
                  if (t === "numeric") {
                    return (
                      <td
                        key={ci}
                        className="px-3 py-1.5 border-b border-border
                                     text-text text-right max-w-65 truncate"
                      >
                        {formatCellValue(cell)}
                      </td>
                    );
                  }
                  if (t === "boolean") {
                    const truthy = String(cell).toLowerCase() === "true" || cell === true;
                    return (
                      <td
                        key={ci}
                        className={clsx(
                          "px-3 py-1.5 border-b border-border max-w-65 truncate",
                          truthy ? "text-emerald-700" : "text-pink-700",
                        )}
                      >
                        {String(cell).toLowerCase()}
                      </td>
                    );
                  }
                  return (
                    <td
                      key={ci}
                      className="px-3 py-1.5 border-b border-border
                                   text-text max-w-65 truncate"
                    >
                      {formatCellValue(cell)}
                    </td>
                  );
                })}
              </tr>
            ))}
            {preview.rows.length === 0 && (
              <tr>
                <td
                  colSpan={preview.columns.length}
                  className="px-3 py-12 text-center text-textmute"
                >
                  No rows to display.
                </td>
              </tr>
            )}
          </tbody>
        </table>
      </div>
    </section>
  );
}
