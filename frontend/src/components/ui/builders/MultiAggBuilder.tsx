import { Plus, X } from "lucide-react";
import { Label } from "@/components/ui/Label";
import { INPUT_CLASSES } from "@/constants/ui";

export interface AggSpec {
  column: string;
  agg: string;
}

const AGG_OPTIONS = ["count", "sum", "mean", "min", "max"] as const;

export interface MultiAggBuilderProps {
  label: string;
  value: AggSpec[] | undefined;
  onChange: (v: AggSpec[]) => void;
  schema: { name: string }[];
}

/**
 * List-of-pairs builder used by `group_by`'s `aggregations` param: one
 * row per aggregation, each row is a (column, agg fn) pair. `count` is
 * the one agg that doesn't need a column — we still show the dropdown
 * but the column choice is ignored on the backend.
 */
export function MultiAggBuilder({ label, value, onChange, schema }: MultiAggBuilderProps) {
  const rows = value ?? [];

  const update = (i: number, patch: Partial<AggSpec>) => {
    const next = rows.map((r, j) => (j === i ? { ...r, ...patch } : r));
    onChange(next);
  };
  const remove = (i: number) => onChange(rows.filter((_, j) => j !== i));
  const add = () => onChange([...rows, { column: "", agg: "count" }]);

  return (
    <div className="flex flex-col gap-1.5">
      <Label size="sm">{label}</Label>
      <div className="flex flex-col gap-1.5">
        {rows.length === 0 && (
          <p className="text-[11px] text-textmute italic">No aggregations yet.</p>
        )}
        {rows.map((row, i) => {
          const isCount = row.agg === "count";
          return (
            <div key={i} className="flex items-center gap-1.5">
              <select
                value={row.agg}
                onChange={(e) => update(i, { agg: e.target.value })}
                className={`${INPUT_CLASSES} text-text w-24 shrink-0`}
              >
                {AGG_OPTIONS.map((a) => (
                  <option key={a} value={a}>
                    {a}
                  </option>
                ))}
              </select>
              <span className="text-[10px] text-textmute shrink-0">of</span>
              <select
                value={row.column}
                onChange={(e) => update(i, { column: e.target.value })}
                className={`${INPUT_CLASSES} ${
                  row.column === "" && !isCount ? "text-textmute" : "text-text"
                } flex-1 min-w-0`}
              >
                {isCount ? (
                  <option value="">(rows)</option>
                ) : (
                  <option value="" disabled hidden>
                    Select a column…
                  </option>
                )}
                {schema.map((c) => (
                  <option key={c.name} value={c.name}>
                    {c.name}
                  </option>
                ))}
              </select>
              <button
                type="button"
                onClick={() => remove(i)}
                aria-label="Remove aggregation"
                className="h-7 w-7 shrink-0 flex items-center justify-center rounded-md text-textmute hover:text-danger hover:bg-danger/5 transition-colors"
              >
                <X size={14} />
              </button>
            </div>
          );
        })}
        <button
          type="button"
          onClick={add}
          className="flex items-center gap-1.5 self-start px-2.5 py-1 rounded-md border border-dashed border-border2 text-[11px] text-textdim hover:text-accent hover:border-accent transition-colors"
        >
          <Plus size={12} /> Add aggregation
        </button>
      </div>
    </div>
  );
}
