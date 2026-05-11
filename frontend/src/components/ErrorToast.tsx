import { useEffect } from "react";

import { useUIStore } from "@/store/ui";

/** Dismissable inline red banner. Auto-clears after 8s, or click × to close. */
export function ErrorToast() {
  const error = useUIStore((s) => s.errorMessage);
  const setError = useUIStore((s) => s.setError);

  // Auto-dismiss so the banner doesn't sit forever after a transient
  // type-mismatch / parse error. Cleared on every new error too.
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
        <span
          className="w-4 h-4 rounded-full bg-danger text-white text-[11px]
                         font-bold flex items-center justify-center flex-shrink-0"
        >
          !
        </span>
        <span className="flex-1 min-w-0">
          <span className="font-semibold">Error:</span> {error}
        </span>
        <button
          onClick={() => setError(null)}
          aria-label="Chiudi"
          className="flex-shrink-0 w-5 h-5 inline-flex items-center justify-center
                     rounded text-red-600 hover:bg-red-100 hover:text-red-800
                     transition-colors text-[14px] leading-none"
        >
          ×
        </button>
      </div>
    </div>
  );
}
