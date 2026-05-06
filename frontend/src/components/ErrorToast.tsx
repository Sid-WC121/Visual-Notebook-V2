import { useUIStore } from "@/store/ui";

/** Simple red banner. Cleared by `setError(null)` after a successful op. */
export function ErrorToast() {
  const error = useUIStore((s) => s.errorMessage);
  if (!error) return null;
  return (
    <div className="mx-5 mt-3">
      <div
        className="flex items-center gap-3 px-4 py-2.5 rounded-lg
                   bg-danger/10 border border-danger/40 border-l-[3px] border-l-danger
                   text-red-300 font-mono text-[12px]"
      >
        <span className="w-4 h-4 rounded-full bg-danger text-white text-[11px]
                         font-bold flex items-center justify-center flex-shrink-0">
          !
        </span>
        <span>
          <span className="font-semibold text-red-200">Error:</span> {error}
        </span>
      </div>
    </div>
  );
}
