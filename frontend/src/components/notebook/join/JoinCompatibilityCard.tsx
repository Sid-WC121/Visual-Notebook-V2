import clsx from "clsx";
import { AlertTriangle, CheckCircle2, Loader2, ShieldCheck, XCircle } from "lucide-react";
import { useJoinCompatibility } from "@/hooks/api/useSecondaryDatasets";
import type { JoinCompatResponse } from "@/types/joins";

export interface JoinCompatibilityCardProps {
  secondaryName: string;
  leftOn: string;
  rightOn: string;
  primaryStateId?: string;
}

/**
 * Compact "is this join going to work?" card.
 * Single bar showing key overlap, sample of matching values, warnings.
 * Dataset rows / distinct counts live in the per-dataset cards above —
 * no need to duplicate them here.
 */
export function JoinCompatibilityCard(props: JoinCompatibilityCardProps) {
  const { secondaryName, leftOn, rightOn, primaryStateId } = props;
  const req =
    secondaryName && leftOn && rightOn
      ? {
          secondary_dataset: secondaryName,
          left_on: leftOn,
          right_on: rightOn,
          primary_state_id: primaryStateId,
        }
      : null;

  const compat = useJoinCompatibility(req);

  if (!leftOn || !rightOn) {
    return (
      <div className="flex items-center gap-2 py-3 text-[11px] text-textmute">
        <ShieldCheck size={13} className="shrink-0" />
        Pick a key on each side to run the compatibility check.
      </div>
    );
  }
  if (compat.isLoading) {
    return (
      <div className="flex items-center gap-2 py-3 text-[11px] text-textdim">
        <Loader2 size={12} className="animate-spin" /> Checking compatibility…
      </div>
    );
  }
  if (compat.isError) {
    return (
      <div className="flex items-start gap-2 text-[11px] text-danger bg-danger/5 border border-danger/20 rounded-md px-3 py-2">
        <XCircle size={14} className="shrink-0 mt-0.5" />
        <span className="font-mono">
          {(compat.error as Error)?.message ?? "Compatibility check failed"}
        </span>
      </div>
    );
  }
  if (!compat.data) return null;

  return <CompatBody data={compat.data} />;
}

function CompatBody({ data }: { data: JoinCompatResponse }) {
  // The "denominator" for the bar is the larger of the two distinct-key sets,
  // so the bar visually represents "how much of the join key universe is shared".
  const universe = Math.max(data.primary.distinct_keys, data.secondary.distinct_keys, 1);
  const pct = Math.round((data.overlap.matching_keys / universe) * 100);

  const tone: "good" | "warn" | "bad" = !data.compatible
    ? "bad"
    : data.warnings.length > 0 || pct < 30
      ? "warn"
      : "good";

  // Hide warnings that just restate what the header already says — e.g. the
  // backend's "No overlapping keys" message is redundant with the red header.
  const warnings = data.warnings.filter((w) => !/^No overlapping keys/i.test(w));

  return (
    <div
      className={clsx(
        "rounded-xl border px-3.5 py-3 flex flex-col gap-2.5",
        tone === "good" && "border-success/40 bg-success/5",
        tone === "warn" && "border-amber-200 bg-amber-50",
        tone === "bad" && "border-danger/40 bg-danger/5",
      )}
    >
      {/* Header */}
      <div className="flex items-center justify-between gap-3">
        <div className="flex items-center gap-2 min-w-0">
          {tone === "good" && <CheckCircle2 size={15} className="text-success shrink-0" />}
          {tone === "warn" && <AlertTriangle size={15} className="text-amber-600 shrink-0" />}
          {tone === "bad" && <XCircle size={15} className="text-danger shrink-0" />}
          <span
            className={clsx(
              "text-[12px] font-semibold truncate",
              tone === "good" && "text-success",
              tone === "warn" && "text-amber-700",
              tone === "bad" && "text-danger",
            )}
          >
            {tone === "good" && "Ready to join"}
            {tone === "warn" && "Review warnings"}
            {tone === "bad" && "No overlap"}
          </span>
        </div>
        <span className="text-[10px] font-mono text-textdim shrink-0">
          {data.overlap.matching_keys.toLocaleString()} / {universe.toLocaleString()} keys
        </span>
      </div>

      {/* Single match bar */}
      <div className="flex items-center gap-2">
        <div className="flex-1 relative h-1.5 rounded-full bg-panel2 overflow-hidden border border-border">
          <div
            className={clsx(
              "absolute inset-y-0 left-0 transition-all duration-300",
              tone === "good" && "bg-success",
              tone === "warn" && "bg-amber-400",
              tone === "bad" && "bg-danger",
            )}
            style={{ width: `${Math.min(100, Math.max(0, pct))}%` }}
          />
        </div>
        <span
          className={clsx(
            "text-[11px] font-mono font-semibold shrink-0 tabular-nums",
            tone === "good" && "text-success",
            tone === "warn" && "text-amber-700",
            tone === "bad" && "text-danger",
          )}
        >
          {pct}%
        </span>
      </div>

      {/* Sample chips inline */}
      {data.overlap.sample.length > 0 && (
        <div className="flex items-baseline gap-2 flex-wrap">
          <span className="text-[10px] uppercase tracking-wide text-textmute font-semibold">
            Sample
          </span>
          {data.overlap.sample.map((s) => (
            <span
              key={s}
              className="text-[10px] font-mono px-1.5 py-0.5 rounded bg-panel border border-border text-textd"
            >
              {s}
            </span>
          ))}
          {data.overlap.truncated && (
            <span className="text-[10px] font-mono text-textmute">+ many</span>
          )}
        </div>
      )}

      {/* Warnings (filtered to remove duplicates of the header text) */}
      {warnings.length > 0 && (
        <ul className="flex flex-col gap-1 mt-0.5">
          {warnings.map((w, i) => (
            <li
              key={i}
              className="flex items-start gap-1.5 text-[11px] text-amber-800 leading-snug"
            >
              <AlertTriangle size={11} className="text-amber-600 mt-0.5 shrink-0" />
              <span>{w}</span>
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}
