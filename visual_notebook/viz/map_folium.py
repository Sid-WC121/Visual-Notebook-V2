"""Folium map. Returns HTML for embedding in a Bokeh `Div`.

Auto-detects lat/lon column conventions if `params` doesn't specify them
(`lat`/`latitude` and `lon`/`lng`/`longitude`).
"""

from __future__ import annotations

import folium
import polars as pl

LAT_CANDIDATES = ("lat", "latitude")
LON_CANDIDATES = ("lon", "lng", "long", "longitude")


def map_folium(df: pl.DataFrame, params: dict) -> str:
    """Build a Folium map of points, return rendered HTML."""
    lat_col = params.get("lat") or _auto_detect(df.columns, LAT_CANDIDATES)
    lon_col = params.get("lon") or _auto_detect(df.columns, LON_CANDIDATES)
    if lat_col is None or lon_col is None:
        return (
            "<div class='vn-empty'>"
            "<div class='vn-empty-icon'>🗺️</div>"
            "No latitude/longitude columns detected."
            "</div>"
        )

    sub = df.select([lat_col, lon_col]).drop_nulls()
    points = list(zip(sub.get_column(lat_col), sub.get_column(lon_col)))
    if not points:
        return "<div class='vn-empty'>No valid coordinates to plot.</div>"

    sample = points[: int(params.get("max_points", 2000))]
    avg_lat = sum(p[0] for p in sample) / len(sample)
    avg_lon = sum(p[1] for p in sample) / len(sample)

    m = folium.Map(
        location=[avg_lat, avg_lon],
        zoom_start=int(params.get("zoom", 4)),
        tiles="cartodbdark_matter",
    )
    for lat, lon in sample:
        folium.CircleMarker(
            location=[lat, lon],
            radius=3,
            color="#818cf8",
            fill=True,
            fill_opacity=0.7,
        ).add_to(m)

    # Wrap in a fixed-height container — Leaflet's map element uses
    # `height: 100%`, which collapses to 0 unless the parent gives it
    # something to size against. The viz panel no longer forces a
    # height (so schema views can grow), so we set one here.
    inner = m.get_root().render()
    return (
        '<div style="width:100%;height:520px;position:relative;'
        'border-radius:10px;overflow:hidden;background:#1c1c22">'
        f"{inner}"
        '</div>'
    )


def _auto_detect(columns: list[str], candidates: tuple[str, ...]) -> str | None:
    lower = {c.lower(): c for c in columns}
    for cand in candidates:
        if cand in lower:
            return lower[cand]
    return None
