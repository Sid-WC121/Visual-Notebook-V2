import { CircleMarker, MapContainer, TileLayer, useMap } from "react-leaflet";

import type { MapPayload } from "@/api/types";

interface Props {
  payload: MapPayload;
}

/**
 * Recenter the map when `payload.center` changes — Leaflet's
 * MapContainer caches the initial center and won't re-fly otherwise.
 */
function Recenter({ center }: { center: [number, number] }) {
  const map = useMap();
  map.setView(center, map.getZoom(), { animate: true });
  return null;
}

export function MapCanvas({ payload }: Props) {
  if (payload.error) {
    return (
      <section className="bg-panel border border-border rounded-[10px] m-2 p-12 text-center
                          shadow-card text-textdim">
        {payload.error}
      </section>
    );
  }
  if (!payload.center || payload.points.length === 0) {
    return (
      <section className="bg-panel border border-border rounded-[10px] m-2 p-12 text-center
                          shadow-card text-textmute">
        No coordinates to plot.
      </section>
    );
  }

  return (
    <section className="bg-panel border border-border rounded-[10px] m-2
                        shadow-card overflow-hidden" style={{ height: 520 }}>
      <MapContainer
        center={payload.center}
        zoom={3}
        style={{ height: "100%", width: "100%" }}
        scrollWheelZoom
      >
        <TileLayer
          url="https://{s}.basemaps.cartocdn.com/dark_all/{z}/{x}/{y}{r}.png"
          attribution='&copy; <a href="https://www.openstreetmap.org/">OSM</a>, &copy; <a href="https://carto.com/">CARTO</a>'
          subdomains="abcd"
        />
        <Recenter center={payload.center} />
        {payload.points.map(([lat, lon], i) => (
          <CircleMarker
            key={i}
            center={[lat, lon]}
            radius={3}
            pathOptions={{
              color: "#818cf8",
              fillColor: "#a5b4fc",
              fillOpacity: 0.7,
              weight: 1,
            }}
          />
        ))}
      </MapContainer>
    </section>
  );
}
