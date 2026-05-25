import { useEffect } from "react";
import { ChevronUp, ChevronDown, ScrollText, X } from "lucide-react";
import { useUiStore } from "@/store/ui";
import { useFocusChain } from "@/hooks/useFocusChain";

/**
 * Heads-up display shown at the top-centre of the canvas while the user is
 * inside notebook-scroll mode. Lets them step up/down the chain explicitly
 * (in case wheel doesn't work for them) and exit the mode.
 *
 * Returns null when no chain is active — render unconditionally.
 */
export function FocusChainHUD() {
  const focusedChain = useUiStore((s) => s.focusedChain);
  const focusedIndex = useUiStore((s) => s.focusedIndex);
  const { exit, goTo } = useFocusChain();

  // ESC to leave the mode
  useEffect(() => {
    if (focusedChain.length === 0) return;
    const onKey = (e: KeyboardEvent) => {
      if (e.key === "Escape") exit();
      else if (e.key === "ArrowDown") goTo(focusedIndex + 1, focusedChain);
      else if (e.key === "ArrowUp") goTo(focusedIndex - 1, focusedChain);
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [focusedChain, focusedIndex, exit, goTo]);

  if (focusedChain.length === 0) return null;

  return (
    <div className="absolute top-3 left-1/2 -translate-x-1/2 z-20 flex items-center gap-2 rounded-full border border-accent/30 bg-accent50 px-3 py-1.5 shadow-card backdrop-blur-sm">
      <ScrollText size={14} className="text-accent shrink-0" />
      <span className="text-[11px] font-semibold text-accent whitespace-nowrap">
        Notebook scroll
      </span>
      <div className="w-px h-4 bg-accent/30" />
      <button
        onClick={() => goTo(focusedIndex - 1, focusedChain)}
        disabled={focusedIndex === 0}
        className="flex items-center justify-center h-6 w-6 rounded-md text-accent hover:bg-accent/10 disabled:opacity-30 disabled:hover:bg-transparent transition-colors"
        aria-label="Previous step"
      >
        <ChevronUp size={13} />
      </button>
      <span className="text-[11px] font-mono text-accent tabular-nums whitespace-nowrap">
        {focusedIndex + 1} / {focusedChain.length}
      </span>
      <button
        onClick={() => goTo(focusedIndex + 1, focusedChain)}
        disabled={focusedIndex === focusedChain.length - 1}
        className="flex items-center justify-center h-6 w-6 rounded-md text-accent hover:bg-accent/10 disabled:opacity-30 disabled:hover:bg-transparent transition-colors"
        aria-label="Next step"
      >
        <ChevronDown size={13} />
      </button>
      <div className="w-px h-4 bg-accent/30" />
      <button
        onClick={exit}
        className="flex items-center justify-center h-6 w-6 rounded-md text-accent hover:bg-accent/10 transition-colors"
        aria-label="Exit notebook scroll mode"
        title="Exit (ESC)"
      >
        <X size={13} />
      </button>
    </div>
  );
}
