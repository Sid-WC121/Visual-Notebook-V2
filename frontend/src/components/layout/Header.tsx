import { useReset } from "@/hooks/useReset";
import { useSession } from "@/hooks/useSession";
import { formatNumber } from "@/utils/format";
import { useNotebookStore } from "@/store/notebook";
import { Download, Upload } from "lucide-react";
import { Button } from "@/components/ui/Button";
import type { HeaderProps } from "@/types/props";

export function Header({ totalRows }: HeaderProps) {
  const { data: session } = useSession();
  const reset = useReset();
  const hasData = !!session?.has_data;
  const isCascading = useNotebookStore((s) => s.isCascading);

  const onExport = () => {
    window.open("/api/export", "_blank");
  };

  return (
    <header className="sticky top-0 z-50 flex items-center justify-between gap-4 px-6 py-3.5 bg-panel/80 backdrop-blur-md border-b border-border">
      {isCascading && (
        <div className="absolute -bottom-px left-0 w-full h-0.5 overflow-hidden">
          <div className="h-full bg-accent animate-progress-ind"></div>
        </div>
      )}
      <div className="flex items-center gap-2.5">
        <div className="w-2.5 h-2.5 rounded-xs bg-accent" />
        <h1 className="text-[15px] font-semibold tracking-tight">Visual Notebook</h1>
      </div>

      <div className="flex items-center gap-3 font-mono text-[12px] text-textdim">
        {hasData ? (
          <>
            <span className="text-text font-semibold">{session?.dataset_name}</span>
            {totalRows !== undefined && <span>· {formatNumber(totalRows)} rows</span>}
            <Button onClick={onExport} className="ml-3" variant="primary">
              <Download size={14} />
              Export CSV
            </Button>
            <Button onClick={() => reset.mutate()} variant="secondary">
              <Upload size={14} />
              Change file
            </Button>
          </>
        ) : (
          <span>no dataset loaded</span>
        )}
      </div>
    </header>
  );
}
