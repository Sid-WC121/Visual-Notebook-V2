import { useEffect, useState } from "react";
import {
  CircleMarker,
  MapContainer,
  Rectangle,
  TileLayer,
  useMap,
  useMapEvents,
} from "react-leaflet";
import { Crop } from "lucide-react";
import L from "leaflet";
import type { LatLngBoundsExpression, LeafletMouseEvent } from "leaflet";
import { useNotebookStore } from "@/store/notebook";
import { SimpleTooltip } from "@/components/ui/Tooltip";
import type { MapPayload } from "@/types/execution";

export interface MapCanvasProps {
  payload: MapPayload;
  /**
   * If set, enables the area-filter mode: user can drag a rectangle on the
   * map to filter the upstream dataset to points inside that bounding box.
   * Filter is applied via `applyChainAfterChart(chartId, …)`.
   */
  chartId?: string;
}

interface FitToPointsProps {
  points: [number, number][];
}

/**
 * Sizes/positions the viewport to the data, and keeps it in sync.
 *
 * Why this is more involved than `setView()`:
 *  - The chart cell is rendered inside a ReactFlow node, which uses CSS
 *    `transform: translate(...)` for panning. Leaflet measures its
 *    container at mount, and any subsequent transform/resize leaves it
 *    showing tiles for the wrong region (only a few load, the rest stay
 *    blank — "map in pieces").
 *  - The fix is to invalidate the size repeatedly: once after mount, once
 *    when the data changes, and again every time the container resizes.
 *  - We use a `ResizeObserver` on the actual `.leaflet-container` DOM
 *    node so we catch every layout change, not just window resizes.
 */
function FitToPoints({ points }: FitToPointsProps) {
  const map = useMap();

  const fit = () => {
    map.invalidateSize();
    if (points.length === 0) return;
    if (points.length === 1) {
      map.setView(points[0], 10, { animate: false });
      return;
    }
    const bounds = L.latLngBounds(points);
    map.fitBounds(bounds, { padding: [24, 24], maxZoom: 10, animate: false });
  };

  // Initial fit + re-fit when points change. Two ticks: one short to grab
  // the DOM as soon as it's painted, one a bit later in case the parent
  // (React Flow node) finishes its own transform.
  useEffect(() => {
    const t1 = window.setTimeout(fit, 50);
    const t2 = window.setTimeout(fit, 350);
    return () => {
      window.clearTimeout(t1);
      window.clearTimeout(t2);
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [map, points]);

  // Keep recalculating whenever the container itself resizes (zooming the
  // React Flow canvas changes the rendered size of every node).
  useEffect(() => {
    const container = map.getContainer();
    const ro = new ResizeObserver(() => {
      map.invalidateSize();
    });
    ro.observe(container);
    return () => ro.disconnect();
  }, [map]);

  return null;
}

interface BBox {
  latMin: number;
  latMax: number;
  lonMin: number;
  lonMax: number;
}

/**
 * Captures click-drag on the map to define a rectangular area. While active
 * we disable map dragging (so the user's drag draws the rectangle instead
 * of panning the map). On `disabled` we revert and clear the box.
 */
function AreaPicker({
  enabled,
  onBox,
}: {
  enabled: boolean;
  onBox: (bbox: BBox | null) => void;
}) {
  const [start, setStart] = useState<{ lat: number; lng: number } | null>(null);
  const [current, setCurrent] = useState<{ lat: number; lng: number } | null>(null);

  const map = useMap();

  // Toggle map drag based on whether we're picking.
  // Simpler than syncing in an effect: react-leaflet keeps the map stable.
  if (enabled) {
    map.dragging.disable();
  } else {
    map.dragging.enable();
  }

  useMapEvents({
    mousedown(e: LeafletMouseEvent) {
      if (!enabled) return;
      setStart({ lat: e.latlng.lat, lng: e.latlng.lng });
      setCurrent({ lat: e.latlng.lat, lng: e.latlng.lng });
    },
    mousemove(e: LeafletMouseEvent) {
      if (!enabled || !start) return;
      setCurrent({ lat: e.latlng.lat, lng: e.latlng.lng });
    },
    mouseup(e: LeafletMouseEvent) {
      if (!enabled || !start) return;
      const a = start;
      const b = { lat: e.latlng.lat, lng: e.latlng.lng };
      const bbox: BBox = {
        latMin: Math.min(a.lat, b.lat),
        latMax: Math.max(a.lat, b.lat),
        lonMin: Math.min(a.lng, b.lng),
        lonMax: Math.max(a.lng, b.lng),
      };
      setStart(null);
      setCurrent(null);
      // Tiny boxes (accidental clicks) are ignored.
      if (bbox.latMax - bbox.latMin < 1e-6 || bbox.lonMax - bbox.lonMin < 1e-6) {
        onBox(null);
        return;
      }
      onBox(bbox);
    },
  });

  if (!start || !current) return null;
  const bounds: LatLngBoundsExpression = [
    [Math.min(start.lat, current.lat), Math.min(start.lng, current.lng)],
    [Math.max(start.lat, current.lat), Math.max(start.lng, current.lng)],
  ];
  return (
    <Rectangle
      bounds={bounds}
      pathOptions={{ color: "#4f46e5", weight: 2, fillOpacity: 0.1 }}
    />
  );
}

export function MapCanvas({ payload, chartId }: MapCanvasProps) {
  const [picking, setPicking] = useState(false);
  const [box, setBox] = useState<BBox | null>(null);
  const applyChainAfterChart = useNotebookStore((s) => s.applyChainAfterChart);
  const isCascading = useNotebookStore((s) => s.isCascading);

  if (payload.error) {
    return (
      <section className="bg-panel border border-border rounded-lg m-2 p-12 text-center shadow-card text-textdim">
        {payload.error}
      </section>
    );
  }
  if (!payload.center || payload.points.length === 0) {
    return (
      <section className="bg-panel border border-border rounded-lg m-2 p-12 text-center shadow-card text-textmute">
        No coordinates to plot.
      </section>
    );
  }

  const canFilter = !!chartId && !!payload.lat_col && !!payload.lon_col;

  // Called the moment the user releases the drag — apply the filter
  // immediately so the experience mirrors clicking a histogram bin
  // (no extra confirm step). The yellow box stays painted while the
  // cascade is running so the user has a visual reference.
  async function handleBox(bbox: BBox | null) {
    if (!bbox) {
      setBox(null);
      return;
    }
    setBox(bbox);
    setPicking(false);
    if (!chartId || !payload.lat_col || !payload.lon_col) return;
    try {
      await applyChainAfterChart(chartId, [
        {
          op_id: "filter_geo_area",
          params: {
            lat_column: payload.lat_col,
            lon_column: payload.lon_col,
            lat_min: bbox.latMin,
            lat_max: bbox.latMax,
            lon_min: bbox.lonMin,
            lon_max: bbox.lonMax,
          },
        },
      ]);
    } catch {
      /* error surfaces via store; box stays visible so user sees what they tried */
    }
  }

  return (
    <section
      className="bg-panel border border-border rounded-lg m-2 shadow-card overflow-hidden relative"
      style={{ height: 520 }}
    >
      <MapContainer
        center={payload.center}
        zoom={3}
        style={{ height: "100%", width: "100%" }}
        scrollWheelZoom
        // While in picking mode, disable double-click zoom too (user might
        // double-click trying to finalise the box).
        doubleClickZoom={!picking}
      >
        <TileLayer
          url="https://{s}.basemaps.cartocdn.com/light_all/{z}/{x}/{y}{r}.png"
          attribution='&copy; <a href="https://www.openstreetmap.org/">OSM</a>, &copy; <a href="https://carto.com/">CARTO</a>'
          subdomains="abcd"
        />
        <FitToPoints points={payload.points} />
        {payload.points.map(([lat, lon], i) => (
          <CircleMarker
            key={i}
            center={[lat, lon]}
            radius={3}
            pathOptions={{
              color: "#4f46e5",
              fillColor: "#6366f1",
              fillOpacity: 0.7,
              weight: 1,
            }}
          />
        ))}
        {/* Persists the last-drawn box so the user can see which area
            produced the current filtered child table. */}
        {box && (
          <Rectangle
            bounds={[
              [box.latMin, box.lonMin],
              [box.latMax, box.lonMax],
            ]}
            pathOptions={{
              color: "#f59e0b",
              weight: 2,
              fillOpacity: 0.12,
              fillColor: "#f59e0b",
            }}
          />
        )}
        <AreaPicker enabled={picking} onBox={handleBox} />
      </MapContainer>

      {/* Overlay controls (outside the MapContainer DOM tree so they don't
          interfere with Leaflet's pointer events). */}
      {canFilter && (
        <div className="absolute top-2 right-2 z-[1000] flex items-center gap-1 rounded-lg border border-border bg-panel/95 shadow-card p-1 backdrop-blur-sm">
          <SimpleTooltip
            content={
              picking
                ? "Cancel selection"
                : isCascading
                ? "Filtering…"
                : "Drag on the map to filter to an area"
            }
          >
            <button
              onClick={() => {
                if (picking) setPicking(false);
                else {
                  setBox(null);
                  setPicking(true);
                }
              }}
              disabled={isCascading}
              className={
                "flex items-center gap-1.5 px-2.5 py-1.5 rounded-md text-[11px] font-medium transition-colors disabled:opacity-50 " +
                (picking
                  ? "bg-accent text-white"
                  : "text-textd hover:bg-accent50 hover:text-accent")
              }
            >
              <Crop size={13} />
              {picking ? "Cancel" : isCascading ? "Filtering…" : "Select area"}
            </button>
          </SimpleTooltip>
          {box && !picking && !isCascading && (
            <span className="text-[10px] font-mono text-textdim px-2 whitespace-nowrap">
              {box.latMin.toFixed(2)},{box.lonMin.toFixed(2)} → {box.latMax.toFixed(2)},
              {box.lonMax.toFixed(2)}
            </span>
          )}
        </div>
      )}
    </section>
  );
}
