import { Plus, X } from "lucide-react";
import { Label } from "@/components/ui/Label";
import { INPUT_CLASSES } from "@/constants/ui";

export interface CaseBranch {
  condition: { column: string; operator: string; value: string };
  value: string;
}

const OP_OPTIONS = ["=", "!=", ">", ">=", "<", "<="] as const;

export interface CaseBranchesBuilderProps {
  label: string;
  value: CaseBranch[] | undefined;
  onChange: (v: CaseBranch[]) => void;
  schema: { name: string }[];
}

/**
 * Builder for multi-branch CASE WHEN. Each row is one WHEN/THEN pair.
 * The ELSE/default value lives in a sibling param (`default_value`)
 * and is rendered by the standard Field component.
 *
 * Branches are evaluated top-to-bottom — the first match wins. Useful
 * to reorder them visually, so we expose move-up/down? For now keep it
 * minimal: add + remove.
 */
export function CaseBranchesBuilder(props: CaseBranchesBuilderProps) {
  const { label, value, onChange, schema } = props;
  const branches = value ?? [];

  const updateCond = (i: number, patch: Partial<CaseBranch["condition"]>) =>
    onChange(
      branches.map((b, j) =>
        j === i ? { ...b, condition: { ...b.condition, ...patch } } : b,
      ),
    );
  const updateValue = (i: number, v: string) =>
    onChange(branches.map((b, j) => (j === i ? { ...b, value: v } : b)));
  const remove = (i: number) => onChange(branches.filter((_, j) => j !== i));
  const add = () =>
    onChange([
      ...branches,
      { condition: { column: "", operator: "=", value: "" }, value: "" },
    ]);

  return (
    <div className="flex flex-col gap-1.5">
      <Label size="sm">{label}</Label>
      <div className="flex flex-col gap-1.5">
        {branches.length === 0 && (
          <p className="text-[11px] text-textmute italic">No branches yet.</p>
        )}
        {branches.map((b, i) => (
          <div
            key={i}
            className="rounded-md border border-border bg-panel2 p-2 flex flex-col gap-1.5"
          >
            <div className="flex items-center justify-between">
              <span className="text-[10px] uppercase tracking-wider text-textmute font-semibold">
                When #{i + 1}
              </span>
              <button
                type="button"
                onClick={() => remove(i)}
                aria-label="Remove branch"
                className="h-5 w-5 flex items-center justify-center rounded text-textmute hover:text-danger hover:bg-danger/5 transition-colors"
              >
                <X size={11} />
              </button>
            </div>
            <div className="flex items-center gap-1.5">
              <select
                value={b.condition.column}
                onChange={(e) => updateCond(i, { column: e.target.value })}
                className={`${INPUT_CLASSES} ${
                  b.condition.column === "" ? "text-textmute" : "text-text"
                } flex-[2]`}
              >
                <option value="" disabled hidden>
                  Column…
                </option>
                {schema.map((s) => (
                  <option key={s.name} value={s.name}>
                    {s.name}
                  </option>
                ))}
              </select>
              <select
                value={b.condition.operator}
                onChange={(e) => updateCond(i, { operator: e.target.value })}
                className={`${INPUT_CLASSES} text-text w-16`}
              >
                {OP_OPTIONS.map((o) => (
                  <option key={o} value={o}>
                    {o}
                  </option>
                ))}
              </select>
              <input
                type="text"
                value={b.condition.value}
                onChange={(e) => updateCond(i, { value: e.target.value })}
                placeholder="value"
                className={`${INPUT_CLASSES} text-text flex-[2]`}
              />
            </div>
            <div className="flex items-center gap-1.5">
              <span className="text-[10px] uppercase tracking-wider text-textmute font-semibold w-12 shrink-0">
                then
              </span>
              <input
                type="text"
                value={b.value}
                onChange={(e) => updateValue(i, e.target.value)}
                placeholder="result value (literal)"
                className={`${INPUT_CLASSES} text-text flex-1`}
              />
            </div>
          </div>
        ))}
        <button
          type="button"
          onClick={add}
          className="flex items-center gap-1.5 self-start px-2.5 py-1 rounded-md border border-dashed border-border2 text-[11px] text-textdim hover:text-accent hover:border-accent transition-colors"
        >
          <Plus size={12} /> Add WHEN branch
        </button>
      </div>
    </div>
  );
}
