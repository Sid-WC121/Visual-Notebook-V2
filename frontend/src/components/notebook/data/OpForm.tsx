import { useEffect, useState } from "react";
import { useColumnStats } from "@/hooks/useColumnStats";
import { useSchema } from "@/hooks/useSchema";
import type { OperationDef } from "@/types/operations";
import { Field } from "@/components/ui/Field";
import { Button } from "@/components/ui/Button";
import { ChevronLeft } from "lucide-react";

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

  const isValid = op.params.every((p) => {
    const val = values[p.name];
    if (p.kind.startsWith("column")) {
      if (p.kind === "column_numeric_optional" || p.kind === "columns_multi") return true;
      return !!val;
    }
    if (p.kind === "text") return typeof val === "string" && val.trim().length > 0;
    if (p.kind === "number" || p.kind === "int") return typeof val === "number" && !isNaN(val);
    if (p.kind === "value_from_column" || p.kind === "enum")
      return val !== undefined && val !== null && val !== "";
    return true;
  });

  useEffect(() => {
    if (!colStats.data) return;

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
    <div className="flex flex-col gap-4">
      <div className="flex flex-col items-start gap-1">
        <Button
          variant="ghost"
          size="sm"
          onClick={onBack}
          className="px-1 -ml-1 text-textdim hover:text-text"
        >
          <ChevronLeft size={14} /> Back
        </Button>
        <h3 className="text-[15px] font-bold text-text ml-1">{op.label}</h3>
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

      <Button
        onClick={() => onApply(values)}
        disabled={!isValid || isPending}
        isLoading={isPending}
        variant="primary"
        className="self-start"
      >
        {isPending ? "Applying cascade…" : "Apply"}
      </Button>
    </div>
  );
}
