import clsx from "clsx";

interface SchemaColumn {
  name: string;
  type: string;
  dtype: string;
  nulls?: number;
  min?: string;
  max?: string;
}

interface Payload {
  kind: "schema";
  columns: SchemaColumn[];
}

const TYPE_BORDER: Record<string, string> = {
  numeric: "border-l-accent",
  categorical: "border-l-success",
  temporal: "border-l-warn",
  boolean: "border-l-pink",
  other: "border-l-textmute",
};

const TYPE_DOT: Record<string, string> = {
  numeric: "bg-accent shadow-[0_0_6px_#6366f1]",
  categorical: "bg-success shadow-[0_0_6px_#10b981]",
  temporal: "bg-warn shadow-[0_0_6px_#f59e0b]",
  boolean: "bg-pink shadow-[0_0_6px_#ec4899]",
  other: "bg-textmute",
};

/** Schema rendered as a responsive grid of compact cards. */
export function SchemaView({ payload }: { payload: Payload }) {
  const counts = payload.columns.reduce<Record<string, number>>((acc, c) => {
    acc[c.type] = (acc[c.type] ?? 0) + 1;
    return acc;
  }, {});

  const summary: { kind: string; label: string }[] = [
    { kind: "numeric", label: "numeric" },
    { kind: "categorical", label: "categorical" },
    { kind: "temporal", label: "temporal" },
    { kind: "boolean", label: "boolean" },
    { kind: "other", label: "other" },
  ].filter((s) => counts[s.kind] > 0);

  return (
    <section className="bg-panel border border-border rounded-[10px] m-2 p-4 shadow-card">
      <header className="flex items-center justify-between gap-3 flex-wrap mb-4">
        <h3 className="flex items-center gap-2.5 text-[16px] font-semibold">
          <span className="w-2 h-2 rounded-sm vn-logo-dot" />
          Schema
          <span className="text-[12px] text-textmute font-normal font-mono">
            {payload.columns.length} column{payload.columns.length === 1 ? "" : "s"}
          </span>
        </h3>
        <div className="flex gap-1.5 flex-wrap">
          {summary.map((s) => (
            <span
              key={s.kind}
              className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full
                         bg-panel2 border border-border text-[11px] text-textd"
            >
              <span className={clsx("w-1.5 h-1.5 rounded-full", TYPE_DOT[s.kind])} />
              {counts[s.kind]} {s.label}
            </span>
          ))}
        </div>
      </header>

      <div className="grid gap-2"
           style={{ gridTemplateColumns: "repeat(auto-fill, minmax(260px, 1fr))" }}>
        {payload.columns.map((c) => (
          <div
            key={c.name}
            className={clsx(
              "bg-panel2 border border-border border-l-[3px] rounded-lg px-3 py-2.5",
              "transition-all hover:bg-panel3 hover:border-border2 hover:-translate-y-px",
              TYPE_BORDER[c.type] ?? "border-l-textmute"
            )}
          >
            <div className="flex items-center justify-between gap-2 mb-1.5">
              <span className="font-mono text-[13px] text-text font-medium truncate">
                {c.name}
              </span>
              <span className="font-mono text-[10px] px-2 py-0.5 rounded
                               bg-accent/10 border border-accent/25 text-accentl
                               whitespace-nowrap flex-shrink-0">
                {c.dtype}
              </span>
            </div>
            <div className="flex gap-1.5 flex-wrap font-mono text-[10px]">
              {c.min !== undefined && c.max !== undefined && c.min !== "" && (
                <span className="px-1.5 py-0.5 bg-bg border border-border rounded text-textdim">
                  {c.min} → {c.max}
                </span>
              )}
              {c.nulls !== undefined && c.nulls > 0 ? (
                <span className="px-1.5 py-0.5 bg-bg border border-danger/30 rounded text-red-300">
                  {c.nulls.toLocaleString()} null{c.nulls === 1 ? "" : "s"}
                </span>
              ) : (
                <span className="px-1.5 py-0.5 bg-bg border border-success/25 rounded text-emerald-300">
                  complete
                </span>
              )}
            </div>
          </div>
        ))}
      </div>
    </section>
  );
}
