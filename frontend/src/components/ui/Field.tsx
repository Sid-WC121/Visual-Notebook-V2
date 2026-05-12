import type { ColumnType } from "@/types/schema";
import type { ParamSpec } from "@/types/operations";
import { MultiSelect } from "@/components/ui/MultiSelect";
import { cn } from "@/lib/utils";

const inputCls =
  "bg-panel border border-border rounded-md text-[13px] px-2.5 py-2 w-full " +
  "focus:outline-none focus:border-accent focus:shadow-glow transition-colors";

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
    const val = (value as string) ?? "";

    return (
      <div className="flex flex-col gap-1.5">
        {label}
        <select
          value={val}
          onChange={(e) => onChange(e.target.value)}
          className={cn(inputCls, val === "" ? "text-textmute" : "text-text")}
        >
          {optional ? (
            <option value="">(None - count rows)</option>
          ) : (
            <option value="" disabled hidden>
              Select a column...
            </option>
          )}
          {opts.map((c) => (
            <option key={c.name} value={c.name} className="text-text">
              {c.name}
            </option>
          ))}
        </select>
      </div>
    );
  }

  if (spec.kind === "columns_multi") {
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
    const val = (value as string) ?? "";

    return (
      <div className="flex flex-col gap-1.5">
        {label}
        <select
          value={val}
          onChange={(e) => onChange(e.target.value)}
          className={cn(inputCls, val === "" ? "text-textmute" : "text-text")}
        >
          <option value="" disabled hidden>
            Select a value...
          </option>
          {distincts.map((v) => (
            <option key={String(v)} value={String(v)} className="text-text">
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
    const val = (value as string) ?? "";
    const placeholder = `Select ${spec.label.toLowerCase()}...`;
    return (
      <div className="flex flex-col gap-1.5">
        {label}
        <select
          value={val}
          onChange={(e) => onChange(e.target.value)}
          className={cn(inputCls, val === "" ? "text-textmute" : "text-text")}
        >
          <option value="" disabled hidden>
            {placeholder}
          </option>
          {(spec.options ?? []).map((o) => (
            <option key={o} value={o} className="text-text">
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
          className={cn(inputCls, "text-text")}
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
        className={cn(inputCls, "text-text")}
      />
    </div>
  );
}
