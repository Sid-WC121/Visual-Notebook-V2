import { useEffect } from "react";
import clsx from "clsx";
import { useUIStore } from "@/store/ui";

/** Inline red banner. Cleared by `setError(null)` on the next success. */
export function ErrorToast() {
  const error = useUIStore((s) => s.errorMessage);
  if (!error) return null;
  return (
    <div className="mx-5 mt-3">
      <div
        className="flex items-center gap-3 px-4 py-2.5 rounded-md
                   bg-red-50 border border-red-200 border-l-[3px] border-l-danger
                   text-red-700 font-mono text-[12px]"
      >
        <span className="w-4 h-4 rounded-full bg-danger text-white text-[11px]
                         font-bold flex items-center justify-center flex-shrink-0">
          !
        </span>
        <span>
          <span className="font-semibold">Error:</span> {error}
        </span>
      </div>
    </div>
  );
}

/** Fixed bottom-right toast. Auto-dismisses after 5 s. */
export function Toast() {
  const toast = useUIStore((s) => s.toastMessage);
  const setToast = useUIStore((s) => s.setToast);

  useEffect(() => {
    if (!toast) return;
    const t = setTimeout(() => setToast(null), 5000);
    return () => clearTimeout(t);
  }, [toast, setToast]);

  if (!toast) return null;

  return (
    <div className="fixed bottom-5 right-5 z-50 max-w-sm">
      <div
        className={clsx(
          "flex items-center gap-3 px-4 py-2.5 rounded-md shadow-lg border font-mono text-[12px]",
          toast.kind === "warn"
            ? "bg-amber-50 border-amber-300 text-amber-800"
            : "bg-sky-50 border-sky-300 text-sky-800"
        )}
      >
        <span
          className={clsx(
            "w-4 h-4 rounded-full text-white text-[11px] font-bold",
            "flex items-center justify-center flex-shrink-0",
            toast.kind === "warn" ? "bg-amber-500" : "bg-sky-500"
          )}
        >
          !
        </span>
        <span className="flex-1">{toast.text}</span>
        <button
          onClick={() => setToast(null)}
          className="text-[16px] leading-none opacity-50 hover:opacity-100 ml-1"
        >
          ×
        </button>
      </div>
    </div>
  );
}
