import { useReset, useSession } from "@/api/hooks";
import { formatNumber } from "@/lib/format";

interface Props {
  totalRows?: number;
}

/** Top bar — gradient logo, title, dataset meta, reset button (when loaded). */
export function Header({ totalRows }: Props) {
  const { data: session } = useSession();
  const reset = useReset();
  const hasData = !!session?.has_data;

  return (
    <header className="flex items-center justify-between gap-4 px-6 py-4
                       bg-panel border-b border-border">
      <div className="flex items-center gap-3">
        <div className="vn-logo-dot w-3 h-3 rounded" />
        <h1 className="text-base font-semibold tracking-tight">Visual Notebook</h1>
      </div>

      <div className="flex items-center gap-3 font-mono text-[12.5px] text-textdim">
        {hasData ? (
          <>
            <span className="text-textd font-semibold">{session?.dataset_name}</span>
            {totalRows !== undefined && (
              <span>· {formatNumber(totalRows)} rows</span>
            )}
            <button
              onClick={() => reset.mutate()}
              className="ml-3 px-3 py-1.5 rounded-md text-[12px]
                         bg-panel2 hover:bg-panel3 border border-border
                         hover:border-border2 transition-colors text-text"
            >
              Load different file
            </button>
          </>
        ) : (
          <span>no dataset loaded</span>
        )}
      </div>
    </header>
  );
}
