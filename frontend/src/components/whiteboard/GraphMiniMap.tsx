import { useMemo } from "react";
import { useStore, useReactFlow } from "@xyflow/react";
import type { CellData } from "@/types/notebook";

/**
 * Custom MiniMap that renders the lineage as a small *graph diagram*:
 * circles for nodes + lines for edges. The stock ReactFlow MiniMap shows
 * the nodes-only (no edges) and as scaled rectangles, which is less
 * informative for a tree visualisation.
 *
 * Computes:
 *   - flow bounds from the visible nodes
 *   - a viewBox so the whole graph fits the minimap area
 *   - the viewport rectangle from the live transform (zoom + pan)
 */

const MAP_W = 200;
const MAP_H = 130;
const PADDING = 30; // flow-coords padding inside the viewBox

function colourFor(node: { type?: string; data?: unknown }): string {
  if (node.type === "ghostNode") return "transparent";
  if (node.type === "chartNode") return "#7c3aed"; // violet-600
  const data = node.data as unknown as CellData;
  if (data && "parentId" in data && data.parentId === null) return "#2563eb"; // blue-600
  return "#059669"; // emerald-600
}

export function GraphMiniMap() {
  const { setCenter, getViewport } = useReactFlow();

  // Pull live nodes, edges, and transform from the xyflow store.
  const nodes = useStore((s) => s.nodes);
  const edges = useStore((s) => s.edges);
  const transform = useStore((s) => s.transform); // [tx, ty, zoom]
  const viewportWidth = useStore((s) => s.width);
  const viewportHeight = useStore((s) => s.height);

  // Compute SVG viewBox to fit all nodes + a viewport indicator.
  const { viewBox, dots, lines, vbX, vbY, vbW, vbH } = useMemo(() => {
    const realNodes = nodes.filter((n) => n.type !== "ghostNode");
    if (realNodes.length === 0) {
      return { viewBox: "0 0 1000 700", dots: [], lines: [], vbX: 0, vbY: 0, vbW: 1000, vbH: 700 };
    }
    const positions = realNodes.map((n) => ({
      id: n.id,
      x: n.position.x + (n.width ?? 920) / 2,
      y: n.position.y + (n.height ?? 560) / 2,
      colour: colourFor(n),
    }));
    const xs = positions.map((p) => p.x);
    const ys = positions.map((p) => p.y);
    const minX = Math.min(...xs) - PADDING * 4;
    const maxX = Math.max(...xs) + PADDING * 4;
    const minY = Math.min(...ys) - PADDING * 4;
    const maxY = Math.max(...ys) + PADDING * 4;
    const w = maxX - minX;
    const h = maxY - minY;

    // Bigger nodes, thinner edges — keeps the dots prominent while making
    // the graph wiring feel like background structure.
    const dotR = Math.min(w, h) * 0.045;
    const nodeStrokeW = dotR * 0.18;
    const edgeStrokeW = dotR * 0.12;

    const dots = positions.map((p) => ({ ...p, r: dotR, strokeW: nodeStrokeW }));

    const posById = new Map(positions.map((p) => [p.id, p]));
    const lines = edges
      .map((e) => {
        const src = posById.get(e.source);
        const tgt = posById.get(e.target);
        if (!src || !tgt) return null;
        return { id: e.id, x1: src.x, y1: src.y, x2: tgt.x, y2: tgt.y, strokeW: edgeStrokeW };
      })
      .filter((l): l is NonNullable<typeof l> => l !== null);

    return {
      viewBox: `${minX} ${minY} ${w} ${h}`,
      dots,
      lines,
      vbX: minX,
      vbY: minY,
      vbW: w,
      vbH: h,
    };
  }, [nodes, edges]);

  // Compute the viewport rect (in flow-coords): the part of the canvas
  // currently visible to the user.
  const viewportRect = useMemo(() => {
    const [tx, ty, zoom] = transform;
    if (!zoom || !viewportWidth || !viewportHeight) return null;
    return {
      x: -tx / zoom,
      y: -ty / zoom,
      w: viewportWidth / zoom,
      h: viewportHeight / zoom,
    };
  }, [transform, viewportWidth, viewportHeight]);

  // Pan handler: click a spot on the minimap → centre the canvas there.
  // We deliberately preserve the user's current zoom level: by default
  // setCenter() snaps zoom to ~1.0, which feels like a violent jump.
  // The minimap is a *pan* affordance, not a zoom one.
  const handleClick = (e: React.MouseEvent<SVGSVGElement>) => {
    const rect = e.currentTarget.getBoundingClientRect();
    const px = (e.clientX - rect.left) / rect.width;
    const py = (e.clientY - rect.top) / rect.height;
    const fx = vbX + px * vbW;
    const fy = vbY + py * vbH;
    const { zoom } = getViewport();
    setCenter(fx, fy, { duration: 250, zoom });
  };

  return (
    <div
      style={{ width: MAP_W, height: MAP_H }}
      className="rounded-md border border-border bg-panel shadow-card overflow-hidden"
    >
      <svg
        width="100%"
        height="100%"
        viewBox={viewBox}
        preserveAspectRatio="xMidYMid meet"
        onClick={handleClick}
        className="cursor-pointer"
      >
        {/* Edges */}
        {lines.map((l) => (
          <line
            key={l.id}
            x1={l.x1}
            y1={l.y1}
            x2={l.x2}
            y2={l.y2}
            stroke="#94a3b8"
            strokeWidth={l.strokeW}
            strokeLinecap="round"
          />
        ))}

        {/* Nodes */}
        {dots.map((d) => (
          <circle
            key={d.id}
            cx={d.x}
            cy={d.y}
            r={d.r}
            fill={d.colour}
            stroke="#0f172a"
            strokeWidth={d.strokeW}
          />
        ))}

        {/* Viewport rectangle outline (amber, matches the temporal/order_date
            badge colour so it pops against the white minimap background). */}
        {viewportRect && (
          <rect
            x={viewportRect.x}
            y={viewportRect.y}
            width={viewportRect.w}
            height={viewportRect.h}
            fill="none"
            stroke="#f59e0b"
            strokeWidth={Math.max(viewportRect.w, viewportRect.h) * 0.006}
          />
        )}
      </svg>
    </div>
  );
}
