import { useReset, useSession } from "@/api/hooks";
import { formatNumber } from "@/lib/format";
import { useNotebookStore } from "@/store/notebook";

interface Props {
  totalRows?: number;
}

/** Top bar — solid indigo dot, dataset meta, export + reset (when loaded). */
export function Header({ totalRows }: Props) {
  const { data: session } = useSession();
  const reset = useReset();
  const hasData = !!session?.has_data;
  const isCascading = useNotebookStore((s) => s.isCascading);

  // Cookie session is sent automatically by the browser; no need to wire
  // axios. Just hit the endpoint — the server streams back a CSV.
  const onExport = () => {
    window.open("/api/export", "_blank");
  };

  return (
    <header
      className="sticky top-0 z-50 flex items-center justify-between gap-4 px-6 py-3.5
                       bg-white/80 backdrop-blur-md border-b border-border"
    >
      {isCascading && (
        <div className="absolute bottom-[-1px] left-0 w-full h-[2px] overflow-hidden">
          <div className="h-full bg-accent animate-progress-ind"></div>
        </div>
      )}
      <div className="flex items-center gap-2.5">
        <div className="w-2.5 h-2.5 rounded-sm bg-accent" />
        <h1 className="text-[15px] font-semibold tracking-tight">Visual Notebook</h1>
      </div>

      <div className="flex items-center gap-3 font-mono text-[12px] text-textdim">
        {hasData ? (
          <>
            <span className="text-text font-semibold">{session?.dataset_name}</span>
            {totalRows !== undefined && <span>· {formatNumber(totalRows)} rows</span>}
            <button
              onClick={onExport}
              className="ml-3 px-3 py-1.5 rounded-md text-[12px] font-sans
                         bg-accent text-white border border-accent
                         hover:bg-indigo-700 hover:border-indigo-700 transition-colors"
            >
              Export CSV
            </button>
            <button
              onClick={() => reset.mutate()}
              className="px-3 py-1.5 rounded-md text-[12px] font-sans
                         bg-panel border border-border hover:bg-panel2
                         hover:border-border2 transition-colors text-text"
            >
              Change file
            </button>
          </>
        ) : (
          <span>no dataset loaded</span>
        )}
      </div>
    </header>
  );
}
