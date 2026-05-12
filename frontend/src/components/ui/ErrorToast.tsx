import { useEffect } from "react";
import { useUIStore } from "@/store/ui";
import { Button } from "./Button";
import { X, AlertCircle } from "lucide-react";

export function ErrorToast() {
  const error = useUIStore((s) => s.errorMessage);
  const setError = useUIStore((s) => s.setError);

  useEffect(() => {
    if (!error) return;
    const t = setTimeout(() => setError(null), 8000);
    return () => clearTimeout(t);
  }, [error, setError]);

  if (!error) return null;
  return (
    <div className="mx-5 mt-3">
      <div
        className="flex items-center gap-3 px-4 py-2.5 rounded-md
                   bg-red-50 border border-red-200 border-l-[3px] border-l-danger
                   text-red-700 font-mono text-[12px]"
      >
        <AlertCircle size={16} className="text-danger flex-shrink-0" />
        <span className="flex-1 min-w-0">
          <span className="font-semibold">Error:</span> {error}
        </span>
        <Button
          variant="ghost"
          size="sm"
          onClick={() => setError(null)}
          aria-label="Close"
          className="flex-shrink-0 px-1 text-red-600 hover:bg-red-100 hover:text-red-800 border-none"
        >
          <X size={16} />
        </Button>
      </div>
    </div>
  );
}
