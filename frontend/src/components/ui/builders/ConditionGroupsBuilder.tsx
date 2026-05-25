import { Plus, X } from "lucide-react";
import { Label } from "@/components/ui/Label";
import { INPUT_CLASSES } from "@/constants/ui";

export interface Condition {
  column: string;
  operator: string;
  value: string;
}

const OP_OPTIONS = ["=", "!=", ">", ">=", "<", "<="] as const;

export interface ConditionGroupsBuilderProps {
  label: string;
  value: Condition[][] | undefined;
  onChange: (v: Condition[][]) => void;
  schema: { name: string }[];
}

/**
 * Builder for the composite filter. Two levels of nesting:
 *   outer list = OR-joined groups
 *   inner list = AND-joined conditions
 *
 * Each condition is (column, operator, value). Visually we show a small
 * "OR" divider between groups and an "AND" label between conditions in
 * the same group, so users can tell which connective applies where.
 */
export function ConditionGroupsBuilder(props: ConditionGroupsBuilderProps) {
  const { label, value, onChange, schema } = props;
  const groups = value ?? [];

  const updateGroup = (gi: number, ci: number, patch: Partial<Condition>) =>
    onChange(
      groups.map((g, j) =>
        j !== gi ? g : g.map((c, k) => (k === ci ? { ...c, ...patch } : c)),
      ),
    );

  const addCondition = (gi: number) =>
    onChange(
      groups.map((g, j) =>
        j !== gi ? g : [...g, { column: "", operator: "=", value: "" }],
      ),
    );
  const removeCondition = (gi: number, ci: number) =>
    onChange(groups.map((g, j) => (j !== gi ? g : g.filter((_, k) => k !== ci))));

  const addGroup = () =>
    onChange([...groups, [{ column: "", operator: "=", value: "" }]]);
  const removeGroup = (gi: number) => onChange(groups.filter((_, j) => j !== gi));

  return (
    <div className="flex flex-col gap-1.5">
      {label && <Label size="sm">{label}</Label>}
      <div className="flex flex-col gap-1.5">
        {groups.length === 0 && (
          <p className="text-[11px] text-textmute italic">No groups yet.</p>
        )}
        {groups.map((conds, gi) => (
          <div key={gi}>
            {gi > 0 && (
              <div className="flex items-center gap-2 my-2">
                <div className="flex-1 h-px bg-border" />
                <span className="text-[9px] uppercase tracking-wider font-bold text-accent px-1.5 py-0.5 rounded bg-accent50">
                  OR
                </span>
                <div className="flex-1 h-px bg-border" />
              </div>
            )}
            <div className="rounded-md border border-border bg-panel2 p-2 flex flex-col gap-1.5">
              <div className="flex items-center justify-between">
                <span className="text-[10px] uppercase tracking-wider text-textmute font-semibold">
                  Group {gi + 1} (all AND)
                </span>
                <button
                  type="button"
                  onClick={() => removeGroup(gi)}
                  aria-label="Remove group"
                  className="h-5 w-5 flex items-center justify-center rounded text-textmute hover:text-danger hover:bg-danger/5 transition-colors"
                >
                  <X size={11} />
                </button>
              </div>
              {conds.map((c, ci) => (
                <div key={ci}>
                  {ci > 0 && (
                    <div className="text-[9px] uppercase tracking-wider font-semibold text-textmute pl-2 my-0.5">
                      and
                    </div>
                  )}
                  {/* Two-row layout: column on top (full width so the user
                      can read the column name), then operator/value/remove
                      on a tighter second row. Keeps the picker usable even
                      when the panel is narrow. */}
                  <div className="flex flex-col gap-1">
                    <select
                      value={c.column}
                      onChange={(e) => updateGroup(gi, ci, { column: e.target.value })}
                      className={`${INPUT_CLASSES} ${
                        c.column === "" ? "text-textmute" : "text-text"
                      }`}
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
                    <div className="flex items-center gap-1.5">
                      <select
                        value={c.operator}
                        onChange={(e) => updateGroup(gi, ci, { operator: e.target.value })}
                        className={`${INPUT_CLASSES} text-text w-16 shrink-0`}
                      >
                        {OP_OPTIONS.map((o) => (
                          <option key={o} value={o}>
                            {o}
                          </option>
                        ))}
                      </select>
                      <input
                        type="text"
                        value={c.value}
                        onChange={(e) => updateGroup(gi, ci, { value: e.target.value })}
                        placeholder="value"
                        className={`${INPUT_CLASSES} text-text flex-1 min-w-0`}
                      />
                      <button
                        type="button"
                        onClick={() => removeCondition(gi, ci)}
                        aria-label="Remove condition"
                        className="h-7 w-7 shrink-0 flex items-center justify-center rounded-md text-textmute hover:text-danger hover:bg-danger/5 transition-colors"
                      >
                        <X size={13} />
                      </button>
                    </div>
                  </div>
                </div>
              ))}
              <button
                type="button"
                onClick={() => addCondition(gi)}
                className="flex items-center gap-1 self-start px-2 py-0.5 rounded text-[11px] text-textdim hover:text-accent transition-colors"
              >
                <Plus size={11} /> AND condition
              </button>
            </div>
          </div>
        ))}
        <button
          type="button"
          onClick={addGroup}
          className="flex items-center gap-1.5 self-start px-2.5 py-1 rounded-md border border-dashed border-border2 text-[11px] text-textdim hover:text-accent hover:border-accent transition-colors mt-1"
        >
          <Plus size={12} /> OR group
        </button>
      </div>
    </div>
  );
}
