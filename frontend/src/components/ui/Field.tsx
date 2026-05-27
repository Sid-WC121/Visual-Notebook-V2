import { useId } from "react";
import { MultiSelect } from "@/components/ui/MultiSelect";
import { Label } from "@/components/ui/Label";
import { INPUT_CLASSES } from "@/constants/ui";
import { MultiAggBuilder, type AggSpec } from "@/components/ui/builders/MultiAggBuilder";
import {
  ConditionGroupsBuilder,
  type Condition,
} from "@/components/ui/builders/ConditionGroupsBuilder";
import type { ParamSpec } from "@/types/operations";
import type { ColumnType } from "@/types/schema";

export interface FieldProps {
  spec: ParamSpec;
  value: unknown;
  onChange: (v: unknown) => void;
  schema: { name: string; type: ColumnType }[];
  colStats?: { distinct_values?: unknown[] | null } | null;
  parentType?: ColumnType;
}

export function Field({ spec, value, onChange, schema, colStats, parentType }: FieldProps) {
  const fieldId = useId();
  const labelId = `${fieldId}-label`;

  const label = (
    <Label id={labelId} size="sm" htmlFor={fieldId}>
      {spec.label}
    </Label>
  );

  if (
    spec.kind === "column" ||
    spec.kind === "column_numeric" ||
    spec.kind === "column_categorical" ||
    spec.kind === "column_categorical_optional" ||
    spec.kind === "column_temporal" ||
    spec.kind === "column_numeric_optional" ||
    spec.kind === "column_optional" ||
    spec.kind === "column_geo_lat" ||
    spec.kind === "column_geo_lon"
  ) {
    const optional =
      spec.kind === "column_numeric_optional" ||
      spec.kind === "column_categorical_optional" ||
      spec.kind === "column_optional";
    const optionalPlaceholder =
      spec.kind === "column_numeric_optional" && spec.name === "value"
        ? "(None - count rows)"
        : "(None)";
    const isGeo = spec.kind === "column_geo_lat" || spec.kind === "column_geo_lon";
    const filter = (t: ColumnType) => {
      if (spec.kind === "column" || spec.kind === "column_optional") return true;
      if (spec.kind === "column_numeric" || spec.kind === "column_numeric_optional")
        return t === "numeric";
      if (spec.kind === "column_rangeable") return t === "numeric" || t === "temporal";
      if (spec.kind === "column_categorical" || spec.kind === "column_categorical_optional")
        return t === "categorical" || t === "boolean";
      if (spec.kind === "column_temporal") return t === "temporal";
      if (spec.kind === "column_geo_lat") return t === "geo_lat";
      if (spec.kind === "column_geo_lon") return t === "geo_lon";
      return true;
    };
    const opts = schema.filter((c) => filter(c.type));
    const val = (value as string) ?? "";

    return (
      <div className="flex flex-col gap-1.5">
        {label}
        <select
          id={fieldId}
          aria-labelledby={labelId}
          value={val}
          onChange={(e) => onChange(e.target.value)}
          className={`${INPUT_CLASSES} ${val === "" ? "text-textmute" : "text-text"}`}
        >
          {optional ? (
            <option value="">{optionalPlaceholder}</option>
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
        {isGeo && opts.length === 0 && (
          <p className="text-[11px] text-textmute leading-snug">
            No {spec.kind === "column_geo_lat" ? "latitude" : "longitude"}-tagged
            columns. Use <span className="font-mono">Data → Mark as coordinate</span>{" "}
            to tag a numeric column first.
          </p>
        )}
      </div>
    );
  }

  if (spec.kind === "columns_multi") {
    return (
      <MultiSelect
        id={fieldId}
        labelId={labelId}
        label={spec.label}
        options={schema.map((c) => c.name)}
        selected={(value as string[]) ?? []}
        onChange={onChange}
        placeholder="Select columns (empty = all)..."
      />
    );
  }

  if (spec.kind === "columns_numeric_multi") {
    return (
      <MultiSelect
        id={fieldId}
        labelId={labelId}
        label={spec.label}
        options={schema.filter((c) => c.type === "numeric").map((c) => c.name)}
        selected={(value as string[]) ?? []}
        onChange={onChange}
        placeholder="Select number fields..."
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
          id={fieldId}
          aria-labelledby={labelId}
          value={val}
          onChange={(e) => onChange(e.target.value)}
          className={`${INPUT_CLASSES} ${val === "" ? "text-textmute" : "text-text"}`}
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
        id={fieldId}
        labelId={labelId}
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
          id={fieldId}
          aria-labelledby={labelId}
          value={val}
          onChange={(e) => onChange(e.target.value)}
          className={`${INPUT_CLASSES} ${val === "" ? "text-textmute" : "text-text"}`}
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

  if (spec.kind === "mapping_pairs") {
    return (
      <div className="flex flex-col gap-1.5">
        {label}
        <textarea
          id={fieldId}
          aria-labelledby={labelId}
          value={(value as string) ?? ""}
          onChange={(e) => onChange(e.target.value)}
          className={`${INPUT_CLASSES} text-text min-h-28 resize-y leading-relaxed`}
          placeholder={"1 = Credit card\n2 = Cash"}
        />
      </div>
    );
  }

  if (spec.kind === "number" || spec.kind === "int") {
    if (parentType === "temporal") {
      return (
        <div className="flex flex-col gap-1.5">
          {label}
          <input
            id={fieldId}
            aria-labelledby={labelId}
            type="datetime-local"
            value={typeof value === "string" ? value.slice(0, 16) : ""}
            onChange={(e) => onChange(e.target.value)}
            className={`${INPUT_CLASSES} text-text`}
          />
        </div>
      );
    }

    return (
      <div className="flex flex-col gap-1.5">
        {label}
        <input
          id={fieldId}
          aria-labelledby={labelId}
          type="number"
          step={spec.kind === "int" ? 1 : "any"}
          value={(value as number) ?? 0}
          onChange={(e) => onChange(Number(e.target.value))}
          className={`${INPUT_CLASSES} text-text`}
        />
      </div>
    );
  }

  // ---- Custom builder kinds ----
  if (spec.kind === "multi_agg") {
    return (
      <MultiAggBuilder
        label={spec.label}
        value={value as AggSpec[] | undefined}
        onChange={(v) => onChange(v)}
        schema={schema}
      />
    );
  }
  if (spec.kind === "condition_groups") {
    return (
      <ConditionGroupsBuilder
        label={spec.label}
        value={value as Condition[][] | undefined}
        onChange={(v) => onChange(v)}
        schema={schema}
      />
    );
  }
  // `secondary_dataset` and `secondary_column` are handled by the dedicated
  // JoinPanel, so they should never reach this generic Field. If they do
  // (e.g. a notebook recipe replay), fall back to a read-only text input —
  // safer than crashing or rendering an empty <select>.
  if (spec.kind === "secondary_dataset" || spec.kind === "secondary_column") {
    return (
      <div className="flex flex-col gap-1.5">
        {label}
        <input
          id={fieldId}
          aria-labelledby={labelId}
          type="text"
          value={(value as string) ?? ""}
          onChange={(e) => onChange(e.target.value)}
          className={`${INPUT_CLASSES} text-text`}
          placeholder="Used internally by the Join panel"
        />
      </div>
    );
  }

  return (
    <div className="flex flex-col gap-1.5">
      {label}
      <input
        id={fieldId}
        aria-labelledby={labelId}
        type="text"
        value={(value as string) ?? ""}
        onChange={(e) => onChange(e.target.value)}
        className={`${INPUT_CLASSES} text-text`}
      />
    </div>
  );
}
