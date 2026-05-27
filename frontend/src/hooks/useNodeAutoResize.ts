import { useEffect, useRef } from "react";
import { useUpdateNodeInternals } from "@xyflow/react";

/**
 * Tell ReactFlow to re-measure a node's handle positions whenever the
 * node's DOM size changes.
 *
 * Why this exists: our table and chart nodes have *async* content
 * (TanStack Query for the table preview, ECharts mount, Leaflet map
 * tiles). When the node first mounts, ReactFlow measures it against the
 * `width`/`height` hint passed by `cellsToNodes()`. Once the real
 * content lays out, the node grows / shrinks but ReactFlow doesn't
 * notice — so the bottom-handle is still anchored to the *initial*
 * height. The edge then either points into nowhere or, when the node is
 * taller than the hint, ends up clipped by the card behind it.
 *
 * Moving the node forces ReactFlow to re-measure, which is why the user
 * sees the edge "snap into place" only after dragging.
 *
 * `useUpdateNodeInternals` is the public API for telling ReactFlow to
 * re-read a node's geometry. We pair it with a `ResizeObserver` so any
 * height change — initial paint, query resolution, map tile load —
 * triggers the update.
 */
export function useNodeAutoResize(nodeId: string) {
  const ref = useRef<HTMLDivElement | null>(null);
  const updateNodeInternals = useUpdateNodeInternals();

  useEffect(() => {
    const el = ref.current;
    if (!el) return;
    // Fire once on mount in case the node already finished laying out
    // before this effect ran (common for cached query data).
    updateNodeInternals(nodeId);
    // Two delayed ticks catch the "content loaded after first paint" case
    // where ResizeObserver hasn't yet noticed the size change (e.g. ECharts
    // mounting, Leaflet tiles resolving, async TanStack Query data).
    const t1 = window.setTimeout(() => updateNodeInternals(nodeId), 100);
    const t2 = window.setTimeout(() => updateNodeInternals(nodeId), 500);
    const observer = new ResizeObserver(() => {
      updateNodeInternals(nodeId);
    });
    observer.observe(el);
    return () => {
      observer.disconnect();
      window.clearTimeout(t1);
      window.clearTimeout(t2);
    };
  }, [nodeId, updateNodeInternals]);

  return ref;
}
