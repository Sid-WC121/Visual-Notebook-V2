import { useEffect, useState } from "react";

import { useColumnStats, useExecute, useSchema } from "@/api/hooks";
import type { ColumnType, ParamSpec } from "@/api/types";
import { useUIStore } from "@/store/ui";

/**
 * Auto-generated form for an `Operation`. The shape is driven by
 * `op.params` (a list of `ParamSpec`s); each kind maps to a widget:
 *
 *   column / column_numeric / column_categorical / column_temporal → <select>
 *   value_from_column                                              → <select> (populated from column stats)
 *   multi_values_from_column                                        → <select multiple>
 *   enum                                                            → <select>
 *   number / int                                                    → <input type="number">
 *   text                                                            → <input type="text">
 *
 * When the op declares a `column`-shaped param, we fetch its stats and
 * use them to (a) pre-fill `min/max` for filter_range, (b) populate the
 * options list for `value_from_column` / `multi_values_from_column`.
 */
export function DialogModal() {
  const op = useUIStore((s) => s.dialogOp);
  const close = useUIStore((s) => s.closeDialog);
  const setError = useUIStore((s) => s.setError);
  const setCurrentChart = useUIStore((s) => s.setCurrentChart);
  const execute = useExecute();
  const { data: schema } = useSchema(true);

  // local form state, keyed by ParamSpec.name
  const [values, setValues] = useState<Record<string, unknown>>({});

  // Reset form when the open op changes; pre-fill defaults.
  useEffect(() => {
    if (!op) return;
    const init: Record<string, unknown> = {};
    for (const p of op.params) {
      if (p.default !== undefined && p.default !== null) init[p.name] = p.default;
      else if (p.kind === "multi_values_from_column") init[p.name] = [];
      else init[p.name] = "";
    }
    setValues(init);
  }, [op]);

  // Track currently-chosen column to auto-fill dependent fields.
  const columnParamName = op?.params.find((p) =>
    p.kind.startsWith("column")
  )?.name;
  const chosenColumn = (columnParamName ? values[columnParamName] : "") as string;
  const colStats = useColumnStats(chosenColumn || null, !!chosenColumn);

  // Apply derived auto-fills when column stats arrive.
  useEffect(() => {
    if (!op || !colStats.data) return;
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
  }, [op, colStats.data, columnParamName]);

  if (!op) return null;

  const onApply = () => {
    execute.mutate(
      { op_id: op.id, params: values },
      {
        onSuccess: (data) => {
          if (data.kind === "viz" && data.spec) setCurrentChart(data.spec);
          if (data.kind === "view" && data.payload) setCurrentChart(data.payload);
          setError(null);
          close();
        },
        onError: (err) => {
          setError((err as Error).message);
        },
      }
    );
  };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center p-6
                    bg-black/60 backdrop-blur-sm" onClick={close}>
      <div
        className="w-full max-w-md bg-panel2 border border-border border-l-[3px]
                   border-l-accent rounded-[10px] shadow-pop p-5"
        onClick={(e) => e.stopPropagation()}
      >
        <h3 className="text-[15px] font-semibold mb-4">{op.label}</h3>

        {op.params.length === 0 ? (
          <p className="text-textdim text-[13px] mb-4">No parameters required.</p>
        ) : (
          <div className="flex flex-col gap-3 mb-4">
            {op.params.map((p) => (
              <Field
                key={p.name}
                spec={p}
                value={values[p.name]}
                onChange={(v) => setValues((prev) => ({ ...prev, [p.name]: v }))}
                schema={schema?.columns ?? []}
                colStats={
                  p.depends_on === columnParamName ? colStats.data : undefined
                }
              />
            ))}
            {chosenColumn && colStats.data && (
              <Hint stats={colStats.data} />
            )}
          </div>
        )}

        <div className="flex gap-2 justify-end">
          <button
            onClick={close}
            className="px-4 py-1.5 rounded-md text-[13px] bg-panel border border-border
                       hover:bg-panel3 hover:border-border2 transition-colors text-text"
          >
            Cancel
          </button>
          <button
            onClick={onApply}
            disabled={execute.isPending}
            className="px-4 py-1.5 rounded-md text-[13px] font-medium
                       bg-gradient-to-b from-accent to-[#4f46e5] border border-[#4f46e5]
                       text-white shadow-[0_2px_8px_rgba(99,102,241,0.25)]
                       hover:from-[#6d70f3] hover:to-[#5953e8]
                       disabled:opacity-50"
          >
            {execute.isPending ? "Applying…" : "Apply"}
          </button>
        </div>
      </div>
    </div>
  );
}

interface FieldProps {
  spec: ParamSpec;
  value: unknown;
  onChange: (v: unknown) => void;
  schema: { name: string; type: ColumnType }[];
  colStats?: { distinct_values?: unknown[] | null };
}

function Field({ spec, value, onChange, schema, colStats }: FieldProps) {
  const labelEl = (
    <label className="text-[10px] uppercase tracking-[0.9px] text-textdim font-semibold">
      {spec.label}
    </label>
  );

  // ── column selectors ─────────────────────────────────────────────
  if (spec.kind === "column" || spec.kind.startsWith("column_")) {
    const filter = (t: ColumnType) =>
      spec.kind === "column"
        ? true
        : spec.kind === "column_numeric"
        ? t === "numeric"
        : spec.kind === "column_categorical"
        ? t === "categorical" || t === "boolean"
        : spec.kind === "column_temporal"
        ? t === "temporal"
        : true;
    const opts = schema.filter((c) => filter(c.type));
    return (
      <div className="flex flex-col gap-1.5">
        {labelEl}
        <select
          value={(value as string) ?? ""}
          onChange={(e) => onChange(e.target.value)}
          className={inputCls}
        >
          <option value="" disabled>—</option>
          {opts.map((c) => (
            <option key={c.name} value={c.name}>{c.name}</option>
          ))}
        </select>
      </div>
    );
  }

  // ── value derived from column ─────────────────────────────────────
  if (spec.kind === "value_from_column") {
    const distincts = colStats?.distinct_values ?? [];
    return (
      <div className="flex flex-col gap-1.5">
        {labelEl}
        <select
          value={(value as string) ?? ""}
          onChange={(e) => onChange(e.target.value)}
          className={inputCls}
        >
          {distincts.length === 0 ? (
            <option value="">—</option>
          ) : (
            distincts.map((v) => (
              <option key={String(v)} value={String(v)}>{String(v)}</option>
            ))
          )}
        </select>
      </div>
    );
  }
  if (spec.kind === "multi_values_from_column") {
    const distincts = colStats?.distinct_values ?? [];
    return (
      <div className="flex flex-col gap-1.5">
        {labelEl}
        <select
          multiple
          value={(value as string[]) ?? []}
          onChange={(e) =>
            onChange(Array.from(e.target.selectedOptions, (o) => o.value))
          }
          className={`${inputCls} min-h-[140px]`}
        >
          {distincts.map((v) => (
            <option key={String(v)} value={String(v)}>{String(v)}</option>
          ))}
        </select>
      </div>
    );
  }

  // ── enum ─────────────────────────────────────────────────────────
  if (spec.kind === "enum") {
    return (
      <div className="flex flex-col gap-1.5">
        {labelEl}
        <select
          value={(value as string) ?? ""}
          onChange={(e) => onChange(e.target.value)}
          className={inputCls}
        >
          {(spec.options ?? []).map((o) => (
            <option key={o} value={o}>{o}</option>
          ))}
        </select>
      </div>
    );
  }

  // ── number / int ─────────────────────────────────────────────────
  if (spec.kind === "number" || spec.kind === "int") {
    return (
      <div className="flex flex-col gap-1.5">
        {labelEl}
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

  // ── text fallback ────────────────────────────────────────────────
  return (
    <div className="flex flex-col gap-1.5">
      {labelEl}
      <input
        type="text"
        value={(value as string) ?? ""}
        onChange={(e) => onChange(e.target.value)}
        className={inputCls}
      />
    </div>
  );
}

const inputCls =
  "bg-bg text-text border border-border rounded-md text-[13px] px-2.5 py-2 " +
  "focus:outline-none focus:border-accent focus:shadow-glow";

function Hint({
  stats,
}: {
  stats: { column_type: string; min?: unknown; max?: unknown;
           distinct_values?: unknown[] | null; null_count: number };
}) {
  const pillCls: Record<string, string> = {
    numeric: "bg-accent/15 text-accentl",
    categorical: "bg-success/15 text-emerald-300",
    temporal: "bg-warn/15 text-amber-300",
    boolean: "bg-pink/15 text-pink-300",
    other: "bg-border text-textdim",
  };
  return (
    <div className="text-[11.5px] text-textdim flex gap-2 flex-wrap items-center">
      <span className={`px-2 py-0.5 rounded-full text-[9px] uppercase tracking-wider font-bold
                       ${pillCls[stats.column_type] ?? pillCls.other}`}>
        {stats.column_type}
      </span>
      {(stats.column_type === "numeric" || stats.column_type === "temporal") &&
        stats.min !== undefined && stats.max !== undefined && (
          <span>
            range <code className="font-mono bg-bg border border-border px-1.5 py-0.5 rounded">
              {String(stats.min)} → {String(stats.max)}
            </code>
          </span>
        )}
      {(stats.column_type === "categorical" || stats.column_type === "boolean") &&
        stats.distinct_values && (
          <span>{stats.distinct_values.length} distinct value{stats.distinct_values.length === 1 ? "" : "s"}</span>
        )}
      {stats.null_count > 0 && (
        <span>{stats.null_count.toLocaleString()} null{stats.null_count === 1 ? "" : "s"}</span>
      )}
    </div>
  );
}
