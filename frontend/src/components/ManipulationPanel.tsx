import { useEffect, useState } from "react";

import { useColumnStats, useOperations, useSchema } from "@/api/hooks";
import type { ColumnType, OperationDef, ParamSpec, TableCellData } from "@/api/types";
import { useNotebookStore } from "@/store/notebook";

const DATA_OP_ICONS: Record<string, string> = {
  filter_range: "⊂",
  filter_equals: "=",
  filter_in_values: "∈",
  filter_text_contains: "∋",
  filter_not_null: "≠∅",
  filter_null: "=∅",
  drop_rows_any_null: "✂∅",
  keep_rows_any_null: "⊃∅",
  group_by: "⊞",
  sort_by: "↕",
  keep_top_n: "⊤",
  drop_column: "⌫",
  rename_column: "✏",
};

interface ManipulationPanelProps {
  cell: TableCellData;
  cellIndex: number;
  onClose: () => void;
}

export function ManipulationPanel({ cell, cellIndex, onClose }: ManipulationPanelProps) {
  const [selectedOp, setSelectedOp] = useState<OperationDef | null>(null);
  const { data: ops } = useOperations();
  const applyChainAndCascade = useNotebookStore((s) => s.applyChainAndCascade);
  const isCascading = useNotebookStore((s) => s.isCascading);
  const cascadeError = useNotebookStore((s) => s.cascadeError);

  const dataOps = (ops?.operations ?? []).filter((o) => o.kind === "data" && o.menu !== "View");

  if (selectedOp) {
    return (
      <OpForm
        op={selectedOp}
        stateId={cell.stateId}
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

  return (
    <div className="flex flex-col gap-1.5">
      <p className="text-[11px] text-textmute mb-1">Choose an operation to apply:</p>
      <div className="grid grid-cols-2 gap-1.5">
        {dataOps.map((op) => (
          <button
            key={op.id}
            onClick={() => setSelectedOp(op)}
            className="flex items-center gap-2 px-3 py-2 rounded-lg border border-border
                       bg-panel text-left text-[12px] text-text font-medium
                       hover:bg-panel2 hover:border-border2 transition-colors"
          >
            <span className="text-[14px] text-accent font-mono w-5 flex-shrink-0">
              {DATA_OP_ICONS[op.id] ?? "◈"}
            </span>
            {op.label}
          </button>
        ))}
      </div>
    </div>
  );
}

interface OpFormProps {
  op: OperationDef;
  stateId: string;
  onBack: () => void;
  onApply: (values: Record<string, unknown>) => Promise<void>;
  isPending: boolean;
  error: string | null;
}

function OpForm({ op, stateId, onBack, onApply, isPending, error }: OpFormProps) {
  const { data: schema } = useSchema(stateId);
  const [values, setValues] = useState<Record<string, unknown>>({});

  useEffect(() => {
    const init: Record<string, unknown> = {};
    for (const p of op.params) {
      if (p.default !== undefined && p.default !== null) init[p.name] = p.default;
      else if (p.kind === "multi_values_from_column" || p.kind === "columns_multi")
        init[p.name] = [];
      else init[p.name] = "";
    }
    setValues(init);
  }, [op]);

  const columnParamName = op.params.find((p) => p.kind.startsWith("column"))?.name;
  const chosenColumn = (columnParamName ? values[columnParamName] : "") as string;
  const colStats = useColumnStats(chosenColumn || null, stateId, !!chosenColumn);

  useEffect(() => {
    if (!colStats.data) return;
    setValues((prev) => {
      const next = { ...prev };
      for (const p of op.params) {
        if (p.depends_on !== columnParamName) continue;
        if (op.id === "filter_range" && (p.name === "min" || p.name === "max")) {
          const v = p.name === "min" ? colStats.data.min : colStats.data.max;
          if (typeof v === "number") next[p.name] = v;
          else if (typeof v === "string") next[p.name] = parseFloat(v);
        }
      }
      return next;
    });
  }, [colStats.data, columnParamName, op]);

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
const inputCls =
  "bg-panel text-text border border-border rounded-md text-[13px] px-2.5 py-2 w-full " +
  "focus:outline-none focus:border-accent focus:shadow-glow";

interface FieldProps {
  spec: ParamSpec;
  value: unknown;
  onChange: (v: unknown) => void;
  schema: { name: string; type: ColumnType }[];
  colStats?: { distinct_values?: unknown[] | null } | null;
}

function Field({ spec, value, onChange, schema, colStats }: FieldProps) {
  const label = (
    <label className="text-[10px] uppercase tracking-[0.9px] text-textdim font-semibold">
      {spec.label}
    </label>
  );

  if (
    spec.kind === "column" ||
    spec.kind === "column_numeric" ||
    spec.kind === "column_categorical" ||
    spec.kind === "column_temporal" ||
    spec.kind === "column_numeric_optional"
  ) {
    const optional = spec.kind === "column_numeric_optional";
    const filter = (t: ColumnType) => {
      if (spec.kind === "column") return true;
      if (spec.kind === "column_numeric" || spec.kind === "column_numeric_optional")
        return t === "numeric";
      if (spec.kind === "column_categorical") return t === "categorical" || t === "boolean";
      if (spec.kind === "column_temporal") return t === "temporal";
      return true;
    };
    const opts = schema.filter((c) => filter(c.type));
    return (
      <div className="flex flex-col gap-1.5">
        {label}
        <select
          value={(value as string) ?? ""}
          onChange={(e) => onChange(e.target.value)}
          className={inputCls}
        >
          {optional ? (
            <option value="">— none (count rows) —</option>
          ) : (
            <option value="" disabled>
              —
            </option>
          )}
          {opts.map((c) => (
            <option key={c.name} value={c.name}>
              {c.name}
            </option>
          ))}
        </select>
      </div>
    );
  }

  if (spec.kind === "columns_multi") {
    // Multi-select of column names (not values). Empty = all columns.
    return (
      <div className="flex flex-col gap-1.5">
        {label}
        <select
          multiple
          value={(value as string[]) ?? []}
          onChange={(e) => onChange(Array.from(e.target.selectedOptions, (o) => o.value))}
          className={`${inputCls} min-h-[120px]`}
        >
          {schema.map((c) => (
            <option key={c.name} value={c.name}>
              {c.name}
            </option>
          ))}
        </select>
        <span className="text-[10px] text-textmute">
          Hold ⌘ / Ctrl for multiple selection. Empty = all columns.
        </span>
      </div>
    );
  }

  if (spec.kind === "value_from_column") {
    const distincts = colStats?.distinct_values ?? [];
    return (
      <div className="flex flex-col gap-1.5">
        {label}
        <select
          value={(value as string) ?? ""}
          onChange={(e) => onChange(e.target.value)}
          className={inputCls}
        >
          {distincts.map((v) => (
            <option key={String(v)} value={String(v)}>
              {String(v)}
            </option>
          ))}
        </select>
      </div>
    );
  }

  if (spec.kind === "multi_values_from_column") {
    const distincts = colStats?.distinct_values ?? [];
    return (
      <div className="flex flex-col gap-1.5">
        {label}
        <select
          multiple
          value={(value as string[]) ?? []}
          onChange={(e) => onChange(Array.from(e.target.selectedOptions, (o) => o.value))}
          className={`${inputCls} min-h-[120px]`}
        >
          {distincts.map((v) => (
            <option key={String(v)} value={String(v)}>
              {String(v)}
            </option>
          ))}
        </select>
      </div>
    );
  }

  if (spec.kind === "enum") {
    return (
      <div className="flex flex-col gap-1.5">
        {label}
        <select
          value={(value as string) ?? ""}
          onChange={(e) => onChange(e.target.value)}
          className={inputCls}
        >
          {(spec.options ?? []).map((o) => (
            <option key={o} value={o}>
              {o}
            </option>
          ))}
        </select>
      </div>
    );
  }

  if (spec.kind === "number" || spec.kind === "int") {
    return (
      <div className="flex flex-col gap-1.5">
        {label}
        <input
          type="number"
          step={spec.kind === "int" ? 1 : "any"}
          value={(value as number) ?? 0}
          onChange={(e) => onChange(Number(e.target.value))}
          className={inputCls}
        />
      </div>
    );
  }

  return (
    <div className="flex flex-col gap-1.5">
      {label}
      <input
        type="text"
        value={(value as string) ?? ""}
        onChange={(e) => onChange(e.target.value)}
        className={inputCls}
      />
    </div>
  );
}
