import type { ColumnType, ParamSpec } from "@/api/types";
import { MultiSelect } from "@/components/ui/MultiSelect";

const inputCls =
  "bg-panel text-text border border-border rounded-md text-[13px] px-2.5 py-2 w-full " +
  "focus:outline-none focus:border-accent focus:shadow-glow";

export interface FieldProps {
  spec: ParamSpec;
  value: unknown;
  onChange: (v: unknown) => void;
  schema: { name: string; type: ColumnType }[];
  colStats?: { distinct_values?: unknown[] | null } | null;
}

export function Field({ spec, value, onChange, schema, colStats }: FieldProps) {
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
      <MultiSelect
        label={spec.label}
        options={schema.map((c) => c.name)}
        selected={(value as string[]) ?? []}
        onChange={onChange}
        placeholder="Select columns (empty = all)..."
      />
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
      <MultiSelect
        label={spec.label}
        options={distincts.map((v) => String(v))}
        selected={(value as string[]) ?? []}
        onChange={onChange}
        placeholder="Select values..."
      />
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
