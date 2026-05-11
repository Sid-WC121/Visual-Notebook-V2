import { useEffect, useState } from "react";
import { useColumnStats, useSchema } from "@/api/hooks";
import type { OperationDef } from "@/api/types";
import { Field } from "@/components/ui/Field";

export interface OpFormProps {
  op: OperationDef;
  stateId: string;
  onBack: () => void;
  onApply: (values: Record<string, unknown>) => Promise<void>;
  isPending: boolean;
  error: string | null;
}

export function OpForm({ op, stateId, onBack, onApply, isPending, error }: OpFormProps) {
  const { data: schema } = useSchema(stateId);
  const [values, setValues] = useState<Record<string, unknown>>({});

  useEffect(() => {
    // eslint-disable-next-line react-hooks/set-state-in-effect
    setValues((prevValues) => {
      const init: Record<string, unknown> = { ...prevValues };
      let changed = false;
      for (const p of op.params) {
        if (init[p.name] !== undefined) continue;
        changed = true;
        if (p.default !== undefined && p.default !== null) init[p.name] = p.default;
        else if (p.kind === "multi_values_from_column" || p.kind === "columns_multi")
          init[p.name] = [];
        else init[p.name] = "";
      }
      return changed ? init : prevValues;
    });
  }, [op]);

  const columnParamName = op.params.find((p) => p.kind.startsWith("column"))?.name;
  const chosenColumn = (columnParamName ? values[columnParamName] : "") as string;
  const colStats = useColumnStats(chosenColumn || null, stateId, !!chosenColumn);

  useEffect(() => {
    if (!colStats.data) return;
    // eslint-disable-next-line react-hooks/set-state-in-effect
    setValues((prev) => {
      let changed = false;
      const next = { ...prev };
      for (const p of op.params) {
        if (p.depends_on !== columnParamName) continue;
        if (op.id === "filter_range" && (p.name === "min" || p.name === "max")) {
          const v = p.name === "min" ? colStats.data.min : colStats.data.max;
          if (typeof v === "number" && next[p.name] !== v) {
            next[p.name] = v;
            changed = true;
          } else if (typeof v === "string" && next[p.name] !== parseFloat(v)) {
            next[p.name] = parseFloat(v);
            changed = true;
          }
        }
      }
      return changed ? next : prev;
    });
  }, [colStats.data, columnParamName, op.id, op.params]);

  return (
    <div className="flex flex-col gap-3">
      <div className="flex items-center gap-2">
        <button
          onClick={onBack}
          className="text-[11px] text-textmute hover:text-text transition-colors"
        >
          ← Back
        </button>
        <span className="text-[13px] font-semibold text-text">{op.label}</span>
      </div>

      {op.params.length === 0 ? (
        <p className="text-textdim text-[13px]">No parameters required.</p>
      ) : (
        <div className="flex flex-col gap-3">
          {op.params.map((p) => (
            <Field
              key={p.name}
              spec={p}
              value={values[p.name]}
              onChange={(v) => setValues((prev) => ({ ...prev, [p.name]: v }))}
              schema={schema?.columns ?? []}
              colStats={p.depends_on === columnParamName ? colStats.data : undefined}
            />
          ))}
        </div>
      )}
      {error && <p className="text-[11px] text-red-600">{error}</p>}

      <button
        onClick={() => onApply(values)}
        disabled={isPending}
        className="self-start px-4 py-1.5 rounded-md text-[12px] font-medium
             bg-accent border border-accent text-white
             hover:bg-indigo-700 transition-colors disabled:opacity-50"
      >
        {isPending ? "Applying cascade…" : "Apply"}
      </button>
    </div>
  );
}
