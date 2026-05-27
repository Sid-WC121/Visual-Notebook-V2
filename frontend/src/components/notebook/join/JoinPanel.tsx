import { useEffect, useMemo, useState } from "react";
import clsx from "clsx";
import { ChevronLeft, Play } from "lucide-react";
import { Button, ButtonSpinner } from "@/components/ui/Button";
import { Label } from "@/components/ui/Label";
import { useSchema } from "@/hooks/api/useSchema";
import {
  useJoinCompatibility,
  useSecondaryDatasets,
  useSecondaryPreview,
} from "@/hooks/api/useSecondaryDatasets";
import { useNotebookStore } from "@/store/notebook";
import { INPUT_CLASSES } from "@/constants/ui";
import type { JoinKind } from "@/types/joins";
import { JoinDiagram } from "@/components/notebook/join/JoinDiagram";
import { SecondaryPicker } from "@/components/notebook/join/SecondaryPicker";
import { SecondaryPreview } from "@/components/notebook/join/SecondaryPreview";
import { JoinCompatibilityCard } from "@/components/notebook/join/JoinCompatibilityCard";

export interface JoinPanelProps {
  stateId: string;
  cellId: string;
  initialKind?: JoinKind;
  onBack: () => void;
  onClose: () => void;
}

const JOIN_KINDS: { id: JoinKind; label: string; sub: string }[] = [
  { id: "join_inner", label: "Inner", sub: "Only matching rows" },
  { id: "join_left", label: "Left", sub: "All primary rows" },
  { id: "join_outer", label: "Outer", sub: "All rows from both" },
  { id: "join_anti", label: "Anti", sub: "Primary rows without match" },
  { id: "union_rows", label: "Union", sub: "Stack rows vertically" },
];

export function JoinPanel({
  stateId,
  cellId,
  initialKind = "join_inner",
  onBack,
  onClose,
}: JoinPanelProps) {
  const [kind, setKind] = useState<JoinKind>(initialKind);
  const [secondaryName, setSecondaryName] = useState<string | null>(null);
  const [leftOn, setLeftOn] = useState<string>("");
  const [rightOn, setRightOn] = useState<string>("");

  const primarySchema = useSchema(stateId);
  const secondaryList = useSecondaryDatasets();
  const secondaryPreview = useSecondaryPreview(secondaryName);

  const applyChainAndCascade = useNotebookStore((s) => s.applyChainAndCascade);
  const isCascading = useNotebookStore((s) => s.isCascading);
  const cascadeError = useNotebookStore((s) => s.cascadeError);

  // When a secondary is selected and no rightOn is chosen yet, prefer a column
  // with the same name as the chosen leftOn — common case for FK joins.
  useEffect(() => {
    if (!secondaryName) return;
    if (!secondaryPreview.data) return;
    if (rightOn) return;
    if (!leftOn) return;
    const match = secondaryPreview.data.columns.find((c) => c.name === leftOn);
    if (match) {
      // Defer to avoid cascading render lint error for intentional init pattern
      queueMicrotask(() => setRightOn(match.name));
    }
  }, [secondaryName, secondaryPreview.data, leftOn, rightOn]);

  // Pre-select the first secondary if there is exactly one (saves a click).
  useEffect(() => {
    const datasets = secondaryList.data?.datasets ?? [];
    if (!secondaryName && datasets.length === 1) {
      queueMicrotask(() => setSecondaryName(datasets[0].name));
    }
  }, [secondaryList.data, secondaryName]);

  const isUnion = kind === "union_rows";
  const compatReq =
    !isUnion && secondaryName && leftOn && rightOn
      ? {
          secondary_dataset: secondaryName,
          left_on: leftOn,
          right_on: rightOn,
          primary_state_id: stateId,
        }
      : null;
  const compat = useJoinCompatibility(compatReq);

  // `blockedFooterText` is what shows next to the disabled Run button.
  // When the compat card above is already screaming the same thing
  // (e.g. "No overlap — join will return 0 rows"), we leave the footer empty
  // to avoid duplication — the disabled button is enough of a signal.
  const { canRun, blockedFooterText } = useMemo<{
    canRun: boolean;
    blockedFooterText: string | null;
  }>(() => {
    if (!secondaryName) return { canRun: false, blockedFooterText: "Pick a secondary dataset." };
    if (isUnion) return { canRun: true, blockedFooterText: null };
    if (!leftOn || !rightOn)
      return { canRun: false, blockedFooterText: "Pick a key on each side." };
    if (compat.isLoading) return { canRun: false, blockedFooterText: null };
    if (compat.data && !compat.data.compatible) {
      // Compat card already explains why — keep the footer silent.
      return { canRun: false, blockedFooterText: null };
    }
    return { canRun: true, blockedFooterText: null };
  }, [secondaryName, isUnion, leftOn, rightOn, compat.isLoading, compat.data]);

  async function handleRun() {
    if (!secondaryName) return;
    const params: Record<string, unknown> = isUnion
      ? { secondary_dataset: secondaryName }
      : { secondary_dataset: secondaryName, left_on: leftOn, right_on: rightOn };
    await applyChainAndCascade(cellId, [{ op_id: kind, params }]);
    if (!useNotebookStore.getState().cascadeError) onClose();
  }

  const primaryCols = primarySchema.data?.columns ?? [];
  const secondaryCols = secondaryPreview.data?.columns ?? [];

  return (
    <div className="flex flex-col gap-4">
      {/* Top bar */}
      <div className="flex items-center justify-between">
        <Button
          variant="ghost"
          size="sm"
          onClick={onBack}
          className="px-1 -ml-1 text-textdim hover:text-text"
        >
          <ChevronLeft size={14} /> Back
        </Button>
      </div>

      {/* Hero diagram + intro */}
      <div className="flex items-start gap-3.5">
        <div className="shrink-0 w-13 h-13 rounded-xl border border-indigo-100 bg-accent50 flex items-center justify-center">
          <JoinDiagram kind={kind} size={42} active />
        </div>
        <div className="flex-1 min-w-0">
          <h3 className="text-[15px] font-bold text-text leading-tight">
            Combine with another dataset
          </h3>
          <p className="text-[11px] text-textdim mt-0.5 leading-snug">
            Upload or pick a secondary dataset to combine with.
          </p>
        </div>
      </div>

      {/* Join type selector */}
      <div className="flex flex-col gap-1.5">
        <Label size="sm">Join type</Label>
        <div className="grid grid-cols-5 gap-1.5">
          {JOIN_KINDS.map((j) => {
            const active = j.id === kind;
            return (
              <button
                key={j.id}
                onClick={() => setKind(j.id)}
                className={clsx(
                  "group flex flex-col items-center gap-1 px-1 py-2 rounded-lg border transition-all",
                  active
                    ? "border-accent bg-accent50 ring-2 ring-accent/15"
                    : "border-border bg-panel hover:bg-panel2 hover:border-border2",
                )}
              >
                <JoinDiagram kind={j.id} size={30} active={active} />
                <span
                  className={clsx(
                    "text-[11px] font-semibold",
                    active ? "text-accent" : "text-text",
                  )}
                >
                  {j.label}
                </span>
                <span className="text-[9px] text-textmute leading-tight text-center px-0.5">
                  {j.sub}
                </span>
              </button>
            );
          })}
        </div>
      </div>

      {/* Two-column body: picker on the left, preview+keys on the right */}
      <div className="grid grid-cols-1 lg:grid-cols-[1fr_1.3fr] gap-4">
        {/* Left column */}
        <div className="flex flex-col gap-3">
          <SecondaryPicker
            selectedName={secondaryName}
            onSelect={(n) => {
              setSecondaryName(n);
              setRightOn("");
            }}
          />
        </div>

        {/* Right column */}
        <div className="flex flex-col gap-3 min-w-0">
          {secondaryName ? (
            <>
              <SecondaryPreview name={secondaryName} highlightColumn={rightOn || null} />

              {!isUnion && (
                <div className="grid grid-cols-2 gap-2">
                  <div className="flex flex-col gap-1.5">
                    <Label size="sm">
                      <span className="text-accent">Primary</span> key
                    </Label>
                    <select
                      value={leftOn}
                      onChange={(e) => setLeftOn(e.target.value)}
                      className={`${INPUT_CLASSES} ${leftOn === "" ? "text-textmute" : "text-text"}`}
                    >
                      <option value="" disabled hidden>
                        Select a column…
                      </option>
                      {primaryCols.map((c) => (
                        <option key={c.name} value={c.name} className="text-text">
                          {c.name}
                        </option>
                      ))}
                    </select>
                  </div>
                  <div className="flex flex-col gap-1.5">
                    <Label size="sm">
                      <span className="text-accent">Secondary</span> key
                    </Label>
                    <select
                      value={rightOn}
                      onChange={(e) => setRightOn(e.target.value)}
                      className={`${INPUT_CLASSES} ${rightOn === "" ? "text-textmute" : "text-text"}`}
                    >
                      <option value="" disabled hidden>
                        Select a column…
                      </option>
                      {secondaryCols.map((c) => (
                        <option key={c.name} value={c.name} className="text-text">
                          {c.name}
                        </option>
                      ))}
                    </select>
                  </div>
                </div>
              )}

              {!isUnion && (
                <JoinCompatibilityCard
                  secondaryName={secondaryName}
                  leftOn={leftOn}
                  rightOn={rightOn}
                  primaryStateId={stateId}
                />
              )}

              {isUnion && (
                <UnionHint
                  primaryCols={primaryCols.map((c) => c.name)}
                  secondaryCols={secondaryCols.map((c) => c.name)}
                />
              )}
            </>
          ) : (
            <div className="flex items-center justify-center h-full min-h-40 rounded-lg border border-dashed border-border bg-panel">
              <p className="text-[12px] text-textmute text-center px-4">
                Pick or upload a secondary dataset on the left to start.
              </p>
            </div>
          )}
        </div>
      </div>

      {cascadeError && <p className="text-[11px] text-danger font-mono">{cascadeError}</p>}

      {/* Footer action */}
      <div className="flex items-center justify-between gap-3 border-t border-border pt-3">
        <div className="text-[11px] min-w-0 flex-1">
          {blockedFooterText ? (
            <span className="text-textmute">{blockedFooterText}</span>
          ) : canRun && !isUnion && compat.data ? (
            <span className="text-textmute">
              Expected matches:{" "}
              <span className="text-text font-medium">
                {compat.data.overlap.matching_keys.toLocaleString()}
              </span>{" "}
              keys
            </span>
          ) : null}
        </div>
        <Button
          onClick={handleRun}
          disabled={!canRun || isCascading}
          variant="primary"
          title={blockedFooterText ?? undefined}
        >
          {isCascading ? (
            <>
              <ButtonSpinner /> Joining…
            </>
          ) : (
            <>
              <Play size={12} /> Run {JOIN_KINDS.find((j) => j.id === kind)?.label} join
            </>
          )}
        </Button>
      </div>
    </div>
  );
}

function UnionHint({
  primaryCols,
  secondaryCols,
}: {
  primaryCols: string[];
  secondaryCols: string[];
}) {
  const setP = new Set(primaryCols);
  const setS = new Set(secondaryCols);
  const shared = primaryCols.filter((c) => setS.has(c));
  const onlyP = primaryCols.filter((c) => !setS.has(c));
  const onlyS = secondaryCols.filter((c) => !setP.has(c));

  return (
    <div className="rounded-xl border border-indigo-100 bg-accent50/60 p-3 flex flex-col gap-2 text-[11px]">
      <div className="flex items-center justify-between">
        <span className="font-semibold text-accent">Union composition</span>
        <span className="font-mono text-textmute">
          {shared.length} shared · {onlyP.length + onlyS.length} unique
        </span>
      </div>
      <div className="grid grid-cols-3 gap-2">
        <UnionList title="Shared" columns={shared} tone="good" />
        <UnionList title="Only primary" columns={onlyP} tone="warn" />
        <UnionList title="Only secondary" columns={onlyS} tone="warn" />
      </div>
      <p className="text-[10px] text-textdim italic">
        Missing columns will become null after the union.
      </p>
    </div>
  );
}

function UnionList({
  title,
  columns,
  tone,
}: {
  title: string;
  columns: string[];
  tone: "good" | "warn";
}) {
  return (
    <div className="flex flex-col gap-1">
      <span
        className={clsx(
          "text-[9px] uppercase tracking-wide font-semibold",
          tone === "good" ? "text-success" : "text-amber-700",
        )}
      >
        {title} · {columns.length}
      </span>
      <div className="flex flex-wrap gap-1">
        {columns.length === 0 ? (
          <span className="text-[10px] text-textmute italic">—</span>
        ) : (
          columns.slice(0, 8).map((c) => (
            <span
              key={c}
              className="text-[10px] font-mono px-1.5 py-0.5 rounded bg-panel border border-border text-textd"
            >
              {c}
            </span>
          ))
        )}
        {columns.length > 8 && (
          <span className="text-[10px] font-mono text-textmute">+{columns.length - 8}</span>
        )}
      </div>
    </div>
  );
}
