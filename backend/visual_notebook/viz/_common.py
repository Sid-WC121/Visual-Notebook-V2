"""Shared chart styling — keep all viz functions visually consistent."""

from __future__ import annotations

INDIGO = "#6366f1"
INDIGO_LIGHT = "#818cf8"
EMERALD = "#10b981"
AMBER = "#f59e0b"
PINK = "#ec4899"
TEXT = "#e8e8ee"
TEXT_DIM = "#9a9aa8"
BORDER = "#2a2a30"
PANEL = "#16161a"

# A 12-step gradient from indigo → emerald, used by the heatmap.
HEATMAP_PALETTE = [
    "#1c1c4d", "#2a2a6f", "#3a3a91", "#4d4db4",
    "#5e69c8", "#6f87d3", "#7fa3d8", "#86c0c9",
    "#86d6a8", "#7fde85", "#62d670", "#10b981",
]


def base_grid() -> dict:
    return {"left": 50, "right": 24, "top": 36, "bottom": 48, "containLabel": True}


def base_tooltip() -> dict:
    return {
        "trigger": "item",
        "backgroundColor": "#1c1c22",
        "borderColor": BORDER,
        "borderWidth": 1,
        "textStyle": {"color": TEXT, "fontSize": 12},
    }


def axis_style() -> dict:
    return {
        "axisLine": {"lineStyle": {"color": "#3a3a44"}},
        "axisLabel": {"color": TEXT_DIM, "fontSize": 11},
        "axisTick": {"lineStyle": {"color": "#3a3a44"}},
        "splitLine": {"lineStyle": {"color": "#22222a", "opacity": 0.6}},
    }


def title(text: str) -> dict:
    return {
        "text": text,
        "left": 12,
        "top": 8,
        "textStyle": {"color": TEXT, "fontSize": 13, "fontWeight": "normal"},
    }
