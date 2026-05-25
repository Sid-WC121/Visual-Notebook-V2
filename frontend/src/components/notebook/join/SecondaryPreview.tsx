import { useSecondaryPreview } from "@/hooks/api/useSecondaryDatasets";
import { formatCellValue, formatCount } from "@/utils/format";
import { Loader2 } from "lucide-react";

export interface SecondaryPreviewProps {
  name: string;
  highlightColumn?: string | null;
}

/**
 * Compact preview of a secondary dataset: a 5-row sample + column badges.
 * Used as part of the JoinPanel right column so the user can sanity-check
 * the file they just uploaded before picking keys.
 */
export function SecondaryPreview({ name, highlightColumn }: SecondaryPreviewProps) {
  const { data, isLoading, isError, error } = useSecondaryPreview(name);

  if (isLoading) {
    return (
      <div className="flex items-center gap-2 py-3 text-[11px] text-textdim">
        <Loader2 size={12} className="animate-spin" /> Loading preview…
      </div>
    );
  }
  if (isError) {
    return (
      <p className="text-[11px] text-danger font-mono">
        {(error as Error)?.message ?? "Preview failed"}
      </p>
    );
  }
  if (!data) return null;

  const rows = data.sample_rows.slice(0, 5);
  return (
    <div className="flex flex-col gap-1">
      <span className="text-[10px] text-textmute font-mono self-end">
        {formatCount(data.rows, "row")} · {data.columns.length} cols
      </span>

      <div className="overflow-x-auto rounded-md border border-border bg-panel">
        <table className="w-full text-[11px] border-collapse">
          <thead>
            <tr className="bg-panel2 border-b border-border">
              {data.sample_columns.map((c) => {
                const meta = data.columns.find((col) => col.name === c);
                const isHl = highlightColumn === c;
                return (
                  <th
                    key={c}
                    className={
                      "px-2 py-1.5 text-left font-medium whitespace-nowrap " +
                      (isHl ? "bg-accent50 text-accent" : "text-text")
                    }
                  >
                    <div className="flex flex-col gap-0.5">
                      <span>{c}</span>
                      <span className="text-[9px] font-mono text-textmute">
                        {meta?.dtype ?? "?"}
                      </span>
                    </div>
                  </th>
                );
              })}
            </tr>
          </thead>
          <tbody>
            {rows.map((row, ri) => (
              <tr key={ri} className="border-b border-border last:border-b-0">
                {row.map((v, ci) => {
                  const colName = data.sample_columns[ci];
                  const isHl = highlightColumn === colName;
                  return (
                    <td
                      key={ci}
                      className={
                        "px-2 py-1 font-mono text-textd whitespace-nowrap " +
                        (isHl ? "bg-accent50/60" : "")
                      }
                    >
                      {formatCellValue(v)}
                    </td>
                  );
                })}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
