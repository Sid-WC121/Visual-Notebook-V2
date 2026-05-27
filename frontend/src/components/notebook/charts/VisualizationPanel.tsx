import React, { useMemo, useState, useRef } from "react";
import { Search, ArrowLeft, X } from "lucide-react";
import { Button, ButtonSpinner } from "@/components/ui/Button";
import { InlineChip } from "@/components/ui/InlineChip";
import { Slot } from "@/components/ui/Slot";
import { Label } from "@/components/ui/Label";
import { useVisualizationPanel, TYPE_ORDER } from "@/hooks/useVisualizationPanel";
import { VIZ_CATEGORIES, CATEGORY_LABELS } from "@/constants/charts";
import { getVizIcon } from "@/utils/vizIcons";
import type { VizCategory } from "@/constants/charts";
import type { VizChartDef } from "@/types/charts";

export interface VisualizationPanelProps {
  cellId: string;
  stateId: string;
  onClose: () => void;
}

function ChartCard({
  def,
  isSelected,
  onClick,
}: {
  def: VizChartDef;
  isSelected: boolean;
  onClick: () => void;
}) {
  return (
    <button
      onClick={onClick}
      className={`flex flex-col gap-1.5 p-3 rounded-lg border text-left transition-all
        ${
          isSelected
            ? "border-accent bg-accent50 shadow-glow"
            : "border-border bg-panel hover:border-border2 hover:bg-panel2"
        }`}
    >
      <div className="flex items-center gap-2">
        <span className="text-accent">
          {React.createElement(getVizIcon(def.icon), { size: 16 })}
        </span>
        <span className="text-[13px] font-medium text-text">{def.label}</span>
      </div>
      <p className="text-[11px] text-textmute leading-relaxed line-clamp-2">{def.description}</p>
      <div className="flex flex-wrap gap-1 mt-0.5">
        {def.slots.map((s) => (
          <span
            key={s.name}
            className="inline-flex items-center gap-0.5 px-1.5 py-0.5 rounded text-[10px] bg-panel2 text-textdim border border-border"
          >
            {s.optional && <span className="opacity-50">?</span>}
            {s.accepts}
          </span>
        ))}
      </div>
    </button>
  );
}

export function VisualizationPanel({ cellId, stateId, onClose }: VisualizationPanelProps) {
  const {
    chartTypeId,
    setChartTypeId,
    extras,
    setExtra,
    isCascading,
    cascadeError,
    active,
    allFilled,
    onGenerate,
    makeAssignHandler,
    groupedColumns,
    chartDefs,
  } = useVisualizationPanel(cellId, stateId, onClose);

  const [query, setQuery] = useState("");
  const [category, setCategory] = useState<VizCategory>("all");
  const [inCatalog, setInCatalog] = useState(true);
  const searchRef = useRef<HTMLInputElement>(null);

  const filtered = useMemo(() => {
    const q = query.trim().toLowerCase();
    return chartDefs.filter((def) => {
      const matchesCategory = category === "all" || def.category === category;
      if (!matchesCategory) return false;
      if (!q) return true;
      return (
        def.label.toLowerCase().includes(q) ||
        def.description.toLowerCase().includes(q) ||
        def.tags.some((t) => t.toLowerCase().includes(q)) ||
        def.slots.some((s) => s.label.toLowerCase().includes(q))
      );
    });
  }, [chartDefs, query, category]);

  const handleSelect = (id: string) => {
    setChartTypeId(id);
    setInCatalog(false);
  };

  const handleBack = () => {
    setInCatalog(true);
    setQuery("");
  };

  if (inCatalog || !active) {
    return (
      <div className="flex flex-col gap-3">
        <div className="flex items-center gap-2">
          <div className="relative flex-1">
            <Search
              size={14}
              className="absolute left-2.5 top-1/2 -translate-y-1/2 text-textmute"
            />
            <input
              ref={searchRef}
              type="text"
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              placeholder="Search charts…"
              className="w-full bg-panel text-text border border-border rounded-lg pl-8 pr-3 py-2 text-[13px]
                focus:outline-hidden focus:border-accent focus:shadow-glow"
            />
            {query && (
              <button
                onClick={() => {
                  setQuery("");
                  searchRef.current?.focus();
                }}
                className="absolute right-2.5 top-1/2 -translate-y-1/2 text-textmute hover:text-text"
              >
                <X size={14} />
              </button>
            )}
          </div>
          <Button onClick={onClose} variant="secondary" size="sm">
            Close
          </Button>
        </div>

        <div className="flex flex-wrap gap-1">
          {VIZ_CATEGORIES.map((cat) => (
            <button
              key={cat}
              onClick={() => setCategory(cat)}
              className={`px-2.5 py-1 rounded-full text-[11px] font-medium transition-colors
                ${
                  category === cat
                    ? "bg-accent text-white"
                    : "bg-panel text-textdim hover:bg-panel2 hover:text-text border border-border"
                }`}
            >
              {CATEGORY_LABELS[cat]}
            </button>
          ))}
        </div>

        <div className="text-[11px] text-textmute">
          {filtered.length} chart{filtered.length === 1 ? "" : "s"} available
        </div>

        <div className="grid grid-cols-2 gap-2 max-h-80 overflow-y-auto pr-1">
          {filtered.map((def) => (
            <ChartCard
              key={def.id}
              def={def}
              isSelected={chartTypeId === def.id}
              onClick={() => handleSelect(def.id)}
            />
          ))}
          {filtered.length === 0 && (
            <div className="col-span-2 flex flex-col items-center justify-center py-8 text-textmute">
              <Search size={24} className="mb-2 opacity-40" />
              <p className="text-[12px]">No charts match your search.</p>
            </div>
          )}
        </div>
      </div>
    );
  }

  return (
    <div className="flex flex-col gap-3">
      <div className="flex items-center gap-2">
        <Button onClick={handleBack} variant="secondary" size="sm" className="rounded-full">
          <ArrowLeft size={14} />
        </Button>
        <div className="flex items-center gap-2">
          <span className="text-accent">{active.icon}</span>
          <span className="text-[14px] font-semibold text-text">{active.label}</span>
        </div>
      </div>

      {active.description && (
        <div className="text-[12px] text-textmute italic">{active.description}</div>
      )}

      <div className="flex gap-3">
        <div className="shrink-0 w-45">
          <Label variant="mute" className="mb-2">
            Columns
          </Label>
          <div className="flex flex-col gap-1">
            {TYPE_ORDER.map((type) => {
              const cols = groupedColumns.get(type) ?? [];
              if (cols.length === 0) return null;
              return cols.map((col) => (
                <InlineChip
                  key={col.name}
                  column={col}
                  cellId={cellId}
                  onAssign={makeAssignHandler(col)}
                />
              ));
            })}
          </div>
        </div>

        <div className="flex-1 flex flex-col gap-2">
          <div className="flex flex-wrap gap-2">
            {active.slots.map((s) => (
              <Slot key={s.name} cellId={cellId} slot={s} />
            ))}
          </div>

          {active.extras.length > 0 && (
            <div className="flex gap-2 items-end flex-wrap">
              {active.extras.map((e) => (
                <div key={e.name} className="flex flex-col gap-1">
                  <Label className="mb-1">{e.label}</Label>
                  {e.type === "select" && e.options ? (
                    <select
                      value={(extras[e.name] as string) ?? e.default}
                      onChange={(ev) => setExtra(e.name, ev.target.value)}
                      className="bg-panel text-text border border-border rounded text-[12px] px-2 py-1 w-28
                        focus:outline-hidden focus:border-accent focus:shadow-glow"
                    >
                      {e.options.map((opt) => (
                        <option key={opt} value={opt}>
                          {opt}
                        </option>
                      ))}
                    </select>
                  ) : (
                    <input
                      type="number"
                      value={(extras[e.name] as number) ?? e.default}
                      min={e.min}
                      max={e.max}
                      step={e.step ?? 1}
                      onChange={(ev) => setExtra(e.name, Number(ev.target.value))}
                      className="bg-panel text-text border border-border rounded text-[12px] px-2 py-1 w-20
                        focus:outline-hidden focus:border-accent focus:shadow-glow"
                    />
                  )}
                </div>
              ))}
            </div>
          )}

          {cascadeError ? <p className="text-[11px] text-danger">{cascadeError}</p> : null}

          <Button
            onClick={onGenerate}
            disabled={!allFilled || isCascading}
            variant={allFilled ? "primary" : "secondary"}
            className="self-start"
          >
            {isCascading ? (
              <>
                <ButtonSpinner /> Generating…
              </>
            ) : (
              <>Generate</>
            )}
          </Button>
        </div>
      </div>
    </div>
  );
}
