import clsx from "clsx";
import { useEffect, useRef, useState } from "react";

import { useOperations } from "@/api/hooks";
import type { OperationDef } from "@/api/types";
import { useUIStore } from "@/store/ui";

const MENU_ORDER: OperationDef["menu"][] = [
  "Data", "Filter", "Group", "Visualize", "View",
];

/** Fully custom dropdown menu — pure React, no Bokeh-style portal hacks.
 * One trigger per category, click-outside closes everything. */
export function MenuBar() {
  const { data } = useOperations();
  const openDialog = useUIStore((s) => s.openDialog);
  const [openMenu, setOpenMenu] = useState<string | null>(null);
  const barRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    function onDocClick(e: MouseEvent) {
      if (barRef.current && !barRef.current.contains(e.target as Node)) {
        setOpenMenu(null);
      }
    }
    document.addEventListener("click", onDocClick);
    return () => document.removeEventListener("click", onDocClick);
  }, []);

  const grouped = new Map<string, OperationDef[]>();
  for (const op of data?.operations ?? []) {
    const list = grouped.get(op.menu) ?? [];
    list.push(op);
    grouped.set(op.menu, list);
  }

  return (
    <div
      ref={barRef}
      className="flex items-center gap-1 px-5 py-2 bg-panel border-b border-border
                 relative z-30 flex-wrap"
    >
      {MENU_ORDER.map((menu) => {
        const ops = grouped.get(menu) ?? [];
        const open = openMenu === menu;
        return (
          <div key={menu} className="relative">
            <button
              onClick={(e) => {
                e.stopPropagation();
                setOpenMenu(open ? null : menu);
              }}
              className={clsx(
                "inline-flex items-center gap-2 px-3.5 py-2 rounded-md text-[13px]",
                "border text-text transition-colors select-none",
                open
                  ? "bg-panel3 border-accent shadow-glow"
                  : "bg-panel2 border-border hover:bg-panel3 hover:border-border2"
              )}
            >
              {menu}
              <span
                className={clsx(
                  "text-[9px] transition-transform",
                  open ? "rotate-180 text-accentl" : "text-textdim"
                )}
              >
                ▾
              </span>
            </button>
            {open && (
              <div
                className="absolute top-[calc(100%+6px)] left-0 min-w-[240px]
                           bg-panel2 border border-border2 rounded-[10px] p-1.5
                           shadow-pop z-40"
                onClick={(e) => e.stopPropagation()}
              >
                {ops.length === 0 ? (
                  <div className="px-3.5 py-2 text-textmute italic text-[12px]">
                    No operations
                  </div>
                ) : (
                  ops.map((op) => (
                    <button
                      key={op.id}
                      onClick={() => {
                        setOpenMenu(null);
                        openDialog(op);
                      }}
                      className="block w-full text-left px-3.5 py-2 text-[13px] rounded-md
                                 text-text transition-colors
                                 hover:bg-gradient-to-b hover:from-accent hover:to-[#4f46e5]
                                 hover:text-white"
                    >
                      {op.label}
                    </button>
                  ))
                )}
              </div>
            )}
          </div>
        );
      })}
    </div>
  );
}
