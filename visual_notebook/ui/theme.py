"""Visual theme.

Bokeh 3.x renders most widgets inside Shadow DOM. CSS in a
`GlobalInlineStyleSheet` only reaches the main document — class
selectors do not penetrate shadow boundaries. So this module is a
collection of factories: each component asks for the stylesheet(s)
relevant to its own shadow root.

CSS custom properties defined on `:root` in the global sheet *do*
inherit into shadow DOMs, but to keep components self-contained we
inline colours in each per-component sheet.
"""

from __future__ import annotations

from bokeh.models import GlobalInlineStyleSheet, InlineStyleSheet
from bokeh.themes import Theme

# ────────────────────────────────────────────────────────────────────────
# Bokeh figure theme
# ────────────────────────────────────────────────────────────────────────

_BOKEH_THEME_JSON = {
    "attrs": {
        "figure": {
            "background_fill_color": "#16161a",
            "border_fill_color": "#16161a",
            "outline_line_color": "#2a2a30",
        },
        "Axis": {
            "axis_line_color": "#3a3a44",
            "major_tick_line_color": "#3a3a44",
            "minor_tick_line_color": "#27272d",
            "axis_label_text_color": "#c8c8d0",
            "major_label_text_color": "#9a9aa8",
            "axis_label_text_font_size": "12px",
            "major_label_text_font_size": "11px",
        },
        "Grid": {"grid_line_color": "#22222a", "grid_line_alpha": 0.6},
        "Title": {
            "text_color": "#e8e8ee",
            "text_font_size": "14px",
            "text_font_style": "normal",
        },
        "Legend": {
            "background_fill_color": "#1c1c22",
            "border_line_color": "#2a2a30",
            "label_text_color": "#c8c8d0",
        },
    }
}


def make_theme() -> Theme:
    return Theme(json=_BOKEH_THEME_JSON)


# ────────────────────────────────────────────────────────────────────────
# Global CSS (body, html, scrollbars, fonts, custom properties)
# Reaches main document only; widget shadow DOMs inherit the custom
# properties but not the class rules.
# ────────────────────────────────────────────────────────────────────────

_GLOBAL_CSS = """
:root {
  --vn-bg:        #0e0e12;
  --vn-panel:     #16161a;
  --vn-panel-2:   #1c1c22;
  --vn-border:    #2a2a30;
  --vn-border-2:  #3a3a44;
  --vn-text:      #e8e8ee;
  --vn-text-dim:  #9a9aa8;
  --vn-text-mute: #6a6a78;
  --vn-accent:    #6366f1;
  --vn-accent-2:  #818cf8;
  --vn-success:   #10b981;
  --vn-danger:    #ef4444;
  --vn-shadow:    0 4px 20px rgba(0,0,0,0.4);
  --vn-radius:    10px;
  --vn-radius-sm: 6px;
  --vn-mono:      ui-monospace, "SF Mono", Menlo, Consolas, monospace;
  --vn-sans:      -apple-system, system-ui, "Segoe UI", Roboto, sans-serif;
}

html, body {
  background: #0e0e12;
  color: #e8e8ee;
  font-family: -apple-system, system-ui, "Segoe UI", Roboto, sans-serif;
  margin: 0;
  padding: 0;
}

::-webkit-scrollbar { width: 10px; height: 10px; }
::-webkit-scrollbar-track { background: #0e0e12; }
::-webkit-scrollbar-thumb { background: #3a3a44; border-radius: 4px; }
::-webkit-scrollbar-thumb:hover { background: #4a4a55; }

/* Belt-and-suspenders: if Bokeh portals dropdown menus to the document
   body (instead of keeping them in the widget's shadow root), the global
   sheet is the only one that can reach them. */
.bk-menu {
    background: #1c1c22 !important;
    border: 1px solid #4a4a55 !important;
    border-radius: 10px !important;
    box-shadow: 0 16px 48px rgba(0,0,0,0.7), 0 0 0 1px rgba(99,102,241,0.15) !important;
    padding: 6px !important;
    min-width: 240px !important;
    z-index: 9999 !important;
}
.bk-menu > * {
    color: #e8e8ee !important;
    background: transparent !important;
    border-radius: 6px !important;
    padding: 9px 14px !important;
    font-size: 13px !important;
    font-family: -apple-system, system-ui, "Segoe UI", Roboto, sans-serif !important;
    cursor: pointer !important;
}
.bk-menu > *:hover {
    background: linear-gradient(180deg, #6366f1 0%, #4f46e5 100%) !important;
    color: white !important;
}
"""


def make_global_css() -> GlobalInlineStyleSheet:
    return GlobalInlineStyleSheet(css=_GLOBAL_CSS)


# ────────────────────────────────────────────────────────────────────────
# Per-component stylesheets — each lives inside its widget's shadow root.
# ────────────────────────────────────────────────────────────────────────

_HEADER_CSS = """
:host {
    display: block;
    background: linear-gradient(180deg, #16161a 0%, #121215 100%);
    border-bottom: 1px solid #2a2a30;
    padding: 16px 24px;
}
.vn-header-row {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 16px;
}
.vn-title-block { display: flex; align-items: center; gap: 12px; }
.vn-logo {
    width: 12px; height: 12px; border-radius: 3px;
    background: linear-gradient(135deg, #6366f1, #818cf8);
    box-shadow: 0 0 12px rgba(99,102,241,0.4);
}
.vn-title {
    font-size: 18px;
    font-weight: 600;
    letter-spacing: 0.2px;
    color: #e8e8ee;
}
.vn-meta {
    font-size: 13px;
    color: #9a9aa8;
    font-family: ui-monospace, "SF Mono", Menlo, monospace;
}
.vn-meta b { color: #c8c8d0; font-weight: 500; }
"""


def make_header_css() -> InlineStyleSheet:
    return InlineStyleSheet(css=_HEADER_CSS)


_DROPZONE_CSS = """
:host {
    display: block;
    margin: 80px auto;
    max-width: 760px;
    padding: 0 24px;
}
@keyframes vn-float {
    0%, 100% { transform: translateY(0); }
    50%      { transform: translateY(-6px); }
}
@keyframes vn-shimmer {
    0%   { background-position: 0% 50%; }
    50%  { background-position: 100% 50%; }
    100% { background-position: 0% 50%; }
}
.vn-zone {
    position: relative;
    display: flex;
    flex-direction: column;
    align-items: center;
    justify-content: center;
    padding: 76px 40px;
    background: radial-gradient(circle at 50% 0%, rgba(99,102,241,0.10) 0%, transparent 60%),
                linear-gradient(180deg, #18181d 0%, #131318 100%);
    border: 2px dashed #3a3a44;
    border-radius: 20px;
    transition: border-color 0.2s ease, transform 0.2s ease, box-shadow 0.25s ease;
    cursor: pointer;
    user-select: none;
    box-shadow: 0 16px 48px rgba(0,0,0,0.55), inset 0 1px 0 rgba(255,255,255,0.02);
    text-align: center;
    overflow: hidden;
}
.vn-zone::before {
    content: "";
    position: absolute;
    inset: -2px;
    border-radius: 20px;
    background: linear-gradient(120deg,
        transparent 0%, transparent 40%,
        rgba(99,102,241,0.12) 50%,
        transparent 60%, transparent 100%);
    background-size: 200% 200%;
    animation: vn-shimmer 6s ease-in-out infinite;
    pointer-events: none;
    opacity: 0.6;
}
.vn-zone:hover {
    border-color: #6366f1;
    transform: translateY(-2px);
    box-shadow: 0 20px 56px rgba(0,0,0,0.6), 0 0 0 1px rgba(99,102,241,0.2);
}
.vn-zone.vn-drag-active {
    border-color: #a5b4fc;
    background: radial-gradient(circle at 50% 50%, rgba(99,102,241,0.18) 0%, rgba(99,102,241,0.05) 70%);
    box-shadow: 0 0 0 4px rgba(99,102,241,0.25), 0 24px 64px rgba(99,102,241,0.25);
    transform: scale(1.01);
}
.vn-icon {
    position: relative;
    font-size: 64px;
    margin-bottom: 24px;
    line-height: 1;
    width: 96px;
    height: 96px;
    display: flex;
    align-items: center;
    justify-content: center;
    border-radius: 24px;
    background: linear-gradient(135deg, rgba(99,102,241,0.18) 0%, rgba(129,140,248,0.10) 100%);
    border: 1px solid rgba(99,102,241,0.3);
    color: #a5b4fc;
    animation: vn-float 4s ease-in-out infinite;
    box-shadow: 0 8px 32px rgba(99,102,241,0.18);
}
.vn-title {
    font-size: 24px;
    font-weight: 600;
    margin-bottom: 8px;
    font-family: -apple-system, system-ui, sans-serif;
    background: linear-gradient(180deg, #ffffff 0%, #c8c8d0 100%);
    -webkit-background-clip: text;
    background-clip: text;
    color: transparent;
    letter-spacing: -0.2px;
}
.vn-subtitle {
    font-size: 14px;
    color: #9a9aa8;
    margin-bottom: 24px;
    font-family: -apple-system, system-ui, sans-serif;
}
.vn-formats { display: inline-flex; gap: 8px; flex-wrap: wrap; justify-content: center; }
.vn-formats span {
    font-family: ui-monospace, "SF Mono", Menlo, monospace;
    font-size: 11px;
    padding: 5px 12px;
    background: #1c1c22;
    border: 1px solid #2a2a30;
    border-radius: 999px;
    color: #c8c8d0;
    letter-spacing: 0.6px;
}
.vn-error {
    margin-top: 20px;
    color: #ef4444;
    font-size: 13px;
    font-family: ui-monospace, "SF Mono", Menlo, monospace;
    min-height: 18px;
}
.vn-tip {
    margin-top: 32px;
    font-size: 12px;
    color: #6a6a78;
    text-align: center;
    font-family: -apple-system, system-ui, sans-serif;
    display: flex;
    align-items: center;
    gap: 6px;
    justify-content: center;
}
.vn-tip::before {
    content: "";
    width: 6px;
    height: 6px;
    border-radius: 50%;
    background: #10b981;
    box-shadow: 0 0 8px #10b981;
}
"""


def make_dropzone_css() -> InlineStyleSheet:
    return InlineStyleSheet(css=_DROPZONE_CSS)


_HISTORY_CSS = """
/* Applied to a Bokeh row — don't override display, Bokeh uses flex. */
:host {
    background: #14141a;
    border-bottom: 1px solid #2a2a30;
    padding: 12px 18px;
    overflow-x: auto;
}
"""


def make_history_css() -> InlineStyleSheet:
    return InlineStyleSheet(css=_HISTORY_CSS)


_MENUBAR_CSS = """
:host {
    display: block;
    background: #16161a;
    border-bottom: 1px solid #2a2a30;
    padding: 8px 18px;
}
"""


def make_menubar_css() -> InlineStyleSheet:
    return InlineStyleSheet(css=_MENUBAR_CSS)


_BODY_CSS = """
/* Don't set `display` on :host — Bokeh's row uses `display: flex` to
   lay children out horizontally, and overriding it to `block` collapses
   the row into a vertical stack. */
:host {
    padding: 8px;
    background: #0e0e12;
}
"""


def make_body_css() -> InlineStyleSheet:
    return InlineStyleSheet(css=_BODY_CSS)


_SECTION_CSS = """
:host {
    display: block;
    background: #16161a;
    border: 1px solid #2a2a30;
    border-radius: 10px;
    padding: 14px 16px;
    margin: 8px;
    box-shadow: 0 4px 20px rgba(0,0,0,0.3);
}
.vn-section-title {
    font-size: 11px;
    text-transform: uppercase;
    letter-spacing: 1.4px;
    color: #6a6a78;
    margin-bottom: 12px;
    font-weight: 600;
    font-family: -apple-system, system-ui, sans-serif;
}
"""


def make_section_css() -> InlineStyleSheet:
    return InlineStyleSheet(css=_SECTION_CSS)


_DIALOG_CSS = """
:host {
    display: block;
    background: #1c1c22;
    border: 1px solid #2a2a30;
    border-left: 3px solid #6366f1;
    border-radius: 10px;
    padding: 18px 20px;
    margin: 12px 18px;
    box-shadow: 0 8px 28px rgba(0,0,0,0.45);
}
.vn-dialog-title {
    font-size: 15px;
    font-weight: 600;
    color: #e8e8ee;
    margin-bottom: 14px;
    font-family: -apple-system, system-ui, sans-serif;
}
.vn-dialog-empty {
    color: #9a9aa8;
    font-size: 13px;
    margin-bottom: 12px;
    font-family: -apple-system, system-ui, sans-serif;
}
/* Hint line under the column selector — shows live stats. */
.vn-dialog-hint {
    font-size: 11.5px;
    color: #9a9aa8;
    margin: -4px 0 10px 0;
    font-family: -apple-system, system-ui, sans-serif;
    display: flex;
    align-items: center;
    gap: 8px;
    flex-wrap: wrap;
}
.vn-dialog-hint code {
    font-family: ui-monospace, "SF Mono", Menlo, monospace;
    color: #c8c8d0;
    background: #14141a;
    padding: 1px 6px;
    border-radius: 4px;
    border: 1px solid #2a2a30;
    font-size: 11px;
}
.vn-dialog-hint-err { color: #ef4444; }
.vn-dialog-pill {
    font-size: 9px;
    text-transform: uppercase;
    letter-spacing: 1px;
    font-weight: 700;
    padding: 2px 7px;
    border-radius: 999px;
}
.vn-dialog-pill-numeric     { background: rgba(99,102,241,0.18); color: #a5b4fc; }
.vn-dialog-pill-categorical { background: rgba(16,185,129,0.18); color: #6ee7b7; }
.vn-dialog-pill-temporal    { background: rgba(245,158,11,0.18); color: #fcd34d; }
.vn-dialog-pill-boolean     { background: rgba(236,72,153,0.18); color: #f9a8d4; }
.vn-dialog-pill-other       { background: #2a2a30; color: #9a9aa8; }
"""


def make_dialog_css() -> InlineStyleSheet:
    return InlineStyleSheet(css=_DIALOG_CSS)


_BUTTON_DEFAULT_CSS = """
:host { display: inline-block; margin-right: 4px; }
.bk-btn {
    font-family: -apple-system, system-ui, sans-serif !important;
    font-size: 13px !important;
    font-weight: 500 !important;
    padding: 8px 14px !important;
    border-radius: 6px !important;
    border: 1px solid #2a2a30 !important;
    background: #1c1c22 !important;
    color: #e8e8ee !important;
    transition: all 0.12s ease !important;
    white-space: nowrap !important;
    cursor: pointer !important;
}
.bk-btn:hover:not([disabled]) {
    background: #232329 !important;
    border-color: #3a3a44 !important;
}
.bk-btn[disabled] { opacity: 0.45 !important; cursor: not-allowed !important; }
"""


def make_button_default_css() -> InlineStyleSheet:
    return InlineStyleSheet(css=_BUTTON_DEFAULT_CSS)


_BUTTON_PRIMARY_CSS = """
:host { display: inline-block; margin-right: 4px; }
.bk-btn {
    font-family: -apple-system, system-ui, sans-serif !important;
    font-size: 13px !important;
    font-weight: 500 !important;
    padding: 8px 16px !important;
    border-radius: 6px !important;
    border: 1px solid #4f46e5 !important;
    background: linear-gradient(180deg, #6366f1 0%, #4f46e5 100%) !important;
    color: white !important;
    transition: all 0.12s ease !important;
    cursor: pointer !important;
    box-shadow: 0 2px 8px rgba(99,102,241,0.25) !important;
}
.bk-btn:hover:not([disabled]) {
    background: linear-gradient(180deg, #6d70f3 0%, #5953e8 100%) !important;
}
"""


def make_button_primary_css() -> InlineStyleSheet:
    return InlineStyleSheet(css=_BUTTON_PRIMARY_CSS)


_BUTTON_CHIP_CSS = """
:host { display: inline-block; }
.bk-btn {
    font-family: -apple-system, system-ui, sans-serif !important;
    font-size: 12px !important;
    font-weight: 500 !important;
    padding: 6px 12px !important;
    border-radius: 999px !important;
    border: 1px solid #2a2a30 !important;
    background: #1c1c22 !important;
    color: #c8c8d0 !important;
    cursor: pointer !important;
    white-space: nowrap !important;
}
.bk-btn:hover:not([disabled]) { background: #232329 !important; border-color: #3a3a44 !important; }
"""


_BUTTON_CHIP_CURRENT_CSS = """
:host { display: inline-block; }
.bk-btn {
    font-family: -apple-system, system-ui, sans-serif !important;
    font-size: 12px !important;
    font-weight: 600 !important;
    padding: 6px 12px !important;
    border-radius: 999px !important;
    border: 1px solid #4f46e5 !important;
    background: linear-gradient(180deg, #6366f1 0%, #4f46e5 100%) !important;
    color: white !important;
    cursor: default !important;
    white-space: nowrap !important;
    box-shadow: 0 0 0 3px rgba(99,102,241,0.2) !important;
}
"""


def make_chip_css(is_current: bool) -> InlineStyleSheet:
    return InlineStyleSheet(
        css=_BUTTON_CHIP_CURRENT_CSS if is_current else _BUTTON_CHIP_CSS
    )


_DROPDOWN_CSS = """
:host { display: inline-block; margin-right: 4px; position: relative; z-index: 1; }
:host(.bk-active), :host:focus-within { z-index: 1000; }
.bk-btn {
    font-family: -apple-system, system-ui, sans-serif !important;
    font-size: 13px !important;
    font-weight: 500 !important;
    padding: 8px 14px !important;
    border-radius: 6px !important;
    border: 1px solid #2a2a30 !important;
    background: #1c1c22 !important;
    color: #e8e8ee !important;
    cursor: pointer !important;
    white-space: nowrap !important;
}
.bk-btn:hover:not([disabled]) { background: #232329 !important; border-color: #3a3a44 !important; }
.bk-btn[disabled] { opacity: 0.4 !important; }
/* Dropdown menu — make it pop. */
.bk-menu {
    background: #1c1c22 !important;
    border: 1px solid #4a4a55 !important;
    border-radius: 10px !important;
    box-shadow:
        0 0 0 1px rgba(99,102,241,0.15),
        0 16px 48px rgba(0,0,0,0.7),
        0 4px 16px rgba(0,0,0,0.5) !important;
    padding: 6px !important;
    min-width: 240px !important;
    z-index: 9999 !important;
}
.bk-menu > * {
    color: #e8e8ee !important;
    background: transparent !important;
    border-radius: 6px !important;
    padding: 9px 14px !important;
    font-size: 13px !important;
    font-family: -apple-system, system-ui, sans-serif !important;
    cursor: pointer !important;
    transition: background 0.08s ease !important;
}
.bk-menu > *:hover {
    background: linear-gradient(180deg, #6366f1 0%, #4f46e5 100%) !important;
    color: white !important;
}
.bk-menu > *.bk-divider, .bk-menu hr {
    background: #2a2a30 !important;
    height: 1px !important;
    padding: 0 !important;
    margin: 4px 8px !important;
}
"""


def make_dropdown_css() -> InlineStyleSheet:
    return InlineStyleSheet(css=_DROPDOWN_CSS)


_INPUT_CSS = """
:host { display: block; margin-bottom: 10px; }
label, .bk-input-group > label {
    color: #9a9aa8 !important;
    font-size: 11px !important;
    text-transform: uppercase !important;
    letter-spacing: 0.8px !important;
    font-weight: 600 !important;
    font-family: -apple-system, system-ui, sans-serif !important;
    margin-bottom: 6px !important;
    display: block !important;
}
input.bk-input, select.bk-input, textarea.bk-input {
    background: #14141a !important;
    color: #e8e8ee !important;
    border: 1px solid #2a2a30 !important;
    border-radius: 6px !important;
    font-family: -apple-system, system-ui, sans-serif !important;
    font-size: 13px !important;
    padding: 8px 10px !important;
    width: 100% !important;
}
input.bk-input:focus, select.bk-input:focus, textarea.bk-input:focus {
    outline: none !important;
    border-color: #6366f1 !important;
    box-shadow: 0 0 0 3px rgba(99,102,241,0.18) !important;
}
/* MultiSelect uses a <select multiple>; style the items */
select.bk-input[multiple] {
    padding: 4px !important;
    height: auto !important;
    min-height: 140px !important;
}
select.bk-input[multiple] option {
    padding: 6px 8px !important;
    color: #c8c8d0 !important;
    background: #14141a !important;
    border-radius: 4px !important;
}
select.bk-input[multiple] option:checked {
    background: linear-gradient(180deg, #6366f1 0%, #4f46e5 100%) !important;
    color: white !important;
}
"""


def make_input_css() -> InlineStyleSheet:
    return InlineStyleSheet(css=_INPUT_CSS)


_TABLE_CSS = """
:host {
    display: block;
    margin: 6px 8px;
}
.vn-table-card {
    background: #16161a;
    border: 1px solid #2a2a30;
    border-radius: 10px;
    overflow: hidden;
    box-shadow: 0 4px 16px rgba(0,0,0,0.3);
}
.vn-table-head {
    display: flex; align-items: center; justify-content: space-between;
    padding: 10px 14px;
    background: #14141a;
    border-bottom: 1px solid #22222a;
    font-family: -apple-system, system-ui, sans-serif;
}
.vn-table-head-title {
    font-size: 11px;
    text-transform: uppercase;
    letter-spacing: 1.4px;
    color: #6a6a78;
    font-weight: 600;
}
.vn-table-head-meta {
    font-size: 11px;
    color: #9a9aa8;
    font-family: ui-monospace, "SF Mono", Menlo, monospace;
    display: flex; gap: 8px; align-items: center;
}
.vn-table-head-meta b {
    color: #e8e8ee; font-weight: 600;
}
.vn-table-scroll {
    max-height: 480px;
    overflow: auto;
    background: #16161a;
}
.vn-tbl {
    width: 100%;
    border-collapse: separate;
    border-spacing: 0;
    font-family: ui-monospace, "SF Mono", Menlo, monospace;
    font-size: 12px;
}
.vn-tbl thead { position: sticky; top: 0; z-index: 1; }
.vn-tbl th {
    background: #1c1c22;
    color: #c8c8d0;
    text-align: left;
    padding: 9px 12px;
    border-bottom: 1px solid #2a2a30;
    font-size: 11px;
    text-transform: uppercase;
    letter-spacing: 0.6px;
    font-weight: 600;
    white-space: nowrap;
    font-family: -apple-system, system-ui, sans-serif;
}
.vn-th-inner { display: inline-flex; align-items: center; gap: 7px; }
.vn-th-icon {
    display: inline-flex; align-items: center; justify-content: center;
    width: 18px; height: 18px;
    border-radius: 5px;
    font-size: 10px; font-weight: 700;
    flex-shrink: 0;
}
.vn-th-numeric     { background: rgba(99,102,241,0.18); color: #a5b4fc; }
.vn-th-categorical { background: rgba(16,185,129,0.18); color: #6ee7b7; }
.vn-th-temporal    { background: rgba(245,158,11,0.18); color: #fcd34d; }
.vn-th-boolean     { background: rgba(236,72,153,0.18); color: #f9a8d4; }
.vn-th-other       { background: #2a2a30; color: #9a9aa8; }
.vn-tbl td {
    padding: 7px 12px;
    border-bottom: 1px solid #1c1c22;
    color: #e8e8ee;
    white-space: nowrap;
    overflow: hidden;
    text-overflow: ellipsis;
    max-width: 260px;
}
.vn-tbl tbody tr:nth-child(even) td { background: #18181d; }
.vn-tbl tbody tr:hover td { background: #232329 !important; }
.vn-cell-null { color: #6a6a78; font-style: italic; opacity: 0.7; }
.vn-cell-num  { color: #c8c8d0; text-align: right; }
.vn-cell-bool-t { color: #6ee7b7; }
.vn-cell-bool-f { color: #f9a8d4; }
.vn-table-empty {
    padding: 60px 20px;
    text-align: center;
    color: #6a6a78;
    font-family: -apple-system, system-ui, sans-serif;
    font-size: 13px;
}
"""


def make_table_css() -> InlineStyleSheet:
    return InlineStyleSheet(css=_TABLE_CSS)


_PALETTE_CSS = """
:host {
    display: block;
    background: #14141a;
    border-right: 1px solid #2a2a30;
    padding: 14px 12px;
    height: 100%;
    overflow-y: auto;
    box-sizing: border-box;
}
.vn-palette-title {
    font-size: 11px;
    text-transform: uppercase;
    letter-spacing: 1.4px;
    color: #6a6a78;
    font-weight: 600;
    margin-bottom: 14px;
    font-family: -apple-system, system-ui, sans-serif;
}
.vn-palette-empty {
    color: #6a6a78;
    font-size: 13px;
    padding: 12px 4px;
    font-family: -apple-system, system-ui, sans-serif;
}
.vn-palette-section { margin-bottom: 14px; }
.vn-palette-section-title {
    font-size: 10px;
    text-transform: uppercase;
    letter-spacing: 1.2px;
    color: #818cf8;
    font-weight: 600;
    margin: 6px 0 8px 4px;
    font-family: -apple-system, system-ui, sans-serif;
    opacity: 0.85;
}
.vn-chips {
    display: flex;
    flex-direction: column;
    gap: 5px;
}
.vn-chip {
    display: inline-flex;
    align-items: center;
    gap: 8px;
    padding: 7px 10px;
    background: #1c1c22;
    border: 1px solid #2a2a30;
    border-radius: 7px;
    color: #e8e8ee;
    font-size: 12px;
    font-family: ui-monospace, "SF Mono", Menlo, monospace;
    cursor: grab;
    user-select: none;
    transition: background 0.12s ease, border-color 0.12s ease, transform 0.08s ease;
}
.vn-chip:hover {
    background: #232329;
    border-color: #3a3a44;
}
.vn-chip:active { cursor: grabbing; transform: scale(0.97); }
.vn-chip.vn-dragging { opacity: 0.4; }
.vn-chip-icon {
    display: inline-flex;
    align-items: center;
    justify-content: center;
    width: 18px;
    height: 18px;
    border-radius: 5px;
    font-size: 11px;
    font-weight: 700;
    flex-shrink: 0;
}
.vn-type-numeric { background: rgba(99,102,241,0.15); color: #a5b4fc; }
.vn-type-categorical { background: rgba(16,185,129,0.15); color: #6ee7b7; }
.vn-type-temporal { background: rgba(245,158,11,0.15); color: #fcd34d; }
.vn-type-boolean { background: rgba(236,72,153,0.15); color: #f9a8d4; }
.vn-type-other { background: #2a2a30; color: #9a9aa8; }
"""


def make_palette_css() -> InlineStyleSheet:
    return InlineStyleSheet(css=_PALETTE_CSS)


_BUILDER_CSS = """
:host {
    display: block;
    background: #16161a;
    border: 1px solid #2a2a30;
    border-radius: 10px;
    padding: 12px 14px;
    margin: 6px 8px;
    box-shadow: 0 4px 16px rgba(0,0,0,0.3);
}
.vn-builder-title {
    font-size: 10px;
    text-transform: uppercase;
    letter-spacing: 1.4px;
    color: #6a6a78;
    font-weight: 600;
    margin-bottom: 10px;
    font-family: -apple-system, system-ui, sans-serif;
}
.vn-pills {
    display: flex;
    flex-wrap: wrap;
    gap: 4px;
    margin-bottom: 12px;
}
.vn-pill {
    padding: 5px 10px;
    background: #1c1c22;
    border: 1px solid #2a2a30;
    border-radius: 999px;
    color: #c8c8d0;
    font-size: 12px;
    font-weight: 500;
    cursor: pointer;
    user-select: none;
    transition: all 0.12s ease;
    font-family: -apple-system, system-ui, sans-serif;
    display: inline-flex;
    align-items: center;
    gap: 5px;
}
.vn-pill:hover { background: #232329; border-color: #3a3a44; }
.vn-pill.active {
    background: linear-gradient(180deg, #6366f1 0%, #4f46e5 100%);
    border-color: #4f46e5;
    color: white;
    box-shadow: 0 0 0 2px rgba(99,102,241,0.22);
}
.vn-slots {
    display: flex;
    flex-wrap: wrap;
    gap: 8px;
    margin-bottom: 10px;
}
.vn-slot {
    flex: 1 1 180px;
    min-width: 160px;
    padding: 9px 11px 10px 11px;
    background: #14141a;
    border: 1.5px dashed #2a2a30;
    border-radius: 8px;
    transition: all 0.15s ease;
    position: relative;
    font-family: -apple-system, system-ui, sans-serif;
}
.vn-slot-label {
    font-size: 9px;
    text-transform: uppercase;
    letter-spacing: 0.9px;
    color: #6a6a78;
    font-weight: 600;
    margin-bottom: 6px;
}
.vn-slot-placeholder {
    font-size: 12px;
    color: #6a6a78;
    font-style: italic;
}
.vn-slot.vn-slot-active {
    border-color: #6366f1;
    background: rgba(99,102,241,0.07);
}
.vn-slot.vn-slot-incompat {
    border-color: #ef4444;
    background: rgba(239,68,68,0.06);
}
.vn-slot.vn-slot-filled {
    border-style: solid;
    border-color: #3a3a44;
    background: #1c1c22;
}
.vn-slot-value {
    display: inline-flex;
    align-items: center;
    gap: 6px;
    padding: 4px 6px 4px 9px;
    background: linear-gradient(180deg, #2a2a30 0%, #232329 100%);
    border-radius: 6px;
    font-family: ui-monospace, "SF Mono", Menlo, monospace;
    font-size: 12px;
    color: #e8e8ee;
    border: 1px solid #3a3a44;
}
.vn-slot-clear {
    display: inline-flex;
    align-items: center;
    justify-content: center;
    width: 16px;
    height: 16px;
    border-radius: 4px;
    color: #6a6a78;
    cursor: pointer;
    font-size: 14px;
    line-height: 1;
}
.vn-slot-clear:hover { background: #3a3a44; color: white; }
.vn-extras {
    display: flex;
    gap: 10px;
    align-items: flex-end;
    margin-bottom: 10px;
    flex-wrap: wrap;
}
.vn-extras:empty { margin-bottom: 0; }
.vn-extra {
    display: flex;
    flex-direction: column;
    gap: 5px;
}
.vn-extra-label {
    font-size: 9px;
    text-transform: uppercase;
    letter-spacing: 0.9px;
    color: #9a9aa8;
    font-weight: 600;
    font-family: -apple-system, system-ui, sans-serif;
}
.vn-extra-input {
    background: #14141a;
    color: #e8e8ee;
    border: 1px solid #2a2a30;
    border-radius: 5px;
    font-family: -apple-system, system-ui, sans-serif;
    font-size: 12px;
    padding: 5px 8px;
    width: 80px;
}
.vn-extra-input:focus {
    outline: none;
    border-color: #6366f1;
    box-shadow: 0 0 0 2px rgba(99,102,241,0.2);
}
.vn-builder-actions {
    display: flex;
    gap: 8px;
    align-items: center;
}
.vn-generate {
    padding: 7px 16px;
    background: linear-gradient(180deg, #6366f1 0%, #4f46e5 100%);
    border: 1px solid #4f46e5;
    border-radius: 6px;
    color: white;
    font-size: 12px;
    font-weight: 500;
    cursor: pointer;
    font-family: -apple-system, system-ui, sans-serif;
    box-shadow: 0 2px 8px rgba(99,102,241,0.25);
    transition: all 0.12s ease;
}
.vn-generate:hover:not(:disabled) {
    background: linear-gradient(180deg, #6d70f3 0%, #5953e8 100%);
}
.vn-generate:disabled { opacity: 0.4; cursor: not-allowed; }
.vn-builder-hint {
    font-size: 11px;
    color: #6a6a78;
    font-family: -apple-system, system-ui, sans-serif;
}
"""


def make_builder_css() -> InlineStyleSheet:
    return InlineStyleSheet(css=_BUILDER_CSS)


_TOAST_CSS = """
:host {
    display: block;
    margin: 0 18px 8px 18px;
}
.vn-toast {
    background: rgba(239,68,68,0.08);
    border: 1px solid rgba(239,68,68,0.4);
    border-left: 3px solid #ef4444;
    border-radius: 8px;
    padding: 10px 14px;
    color: #fca5a5;
    font-family: ui-monospace, "SF Mono", Menlo, monospace;
    font-size: 12px;
    display: flex;
    align-items: center;
    gap: 10px;
}
.vn-toast::before {
    content: "!";
    width: 18px; height: 18px;
    border-radius: 50%;
    background: #ef4444;
    color: white;
    display: inline-flex;
    align-items: center;
    justify-content: center;
    font-weight: 700;
    flex-shrink: 0;
}
.vn-toast b { color: #fecaca; font-weight: 600; }
"""


def make_toast_css() -> InlineStyleSheet:
    return InlineStyleSheet(css=_TOAST_CSS)


_EMPTY_VIZ_CSS = """
:host { display: block; }
.vn-empty {
    display: flex; flex-direction: column; align-items: center; justify-content: center;
    min-height: 360px; color: #6a6a78; font-size: 14px; text-align: center;
    font-family: -apple-system, system-ui, sans-serif;
}
.vn-empty-icon { font-size: 48px; margin-bottom: 14px; opacity: 0.4; }
.vn-empty b { color: #c8c8d0; font-weight: 500; }
"""


def make_empty_viz_css() -> InlineStyleSheet:
    return InlineStyleSheet(css=_EMPTY_VIZ_CSS)


# ────────────────────────────────────────────────────────────────────────
# Drag-and-drop wiring JS — runs once on document ready.
# Bokeh widgets live in shadow DOMs; standard `document.querySelector`
# does NOT see inside them. `deepQ` recursively descends through all
# `shadowRoot`s to find the drop zone and the (hidden) FileInput.
# ────────────────────────────────────────────────────────────────────────

DROPZONE_JS = """
(function () {
  function deepQ(selector, root) {
    root = root || document;
    const direct = root.querySelector(selector);
    if (direct) return direct;
    const all = root.querySelectorAll('*');
    for (let i = 0; i < all.length; i++) {
      if (all[i].shadowRoot) {
        const r = deepQ(selector, all[i].shadowRoot);
        if (r) return r;
      }
    }
    return null;
  }
  function deepQAll(selector, root, out) {
    root = root || document;
    out = out || [];
    out.push.apply(out, root.querySelectorAll(selector));
    const all = root.querySelectorAll('*');
    for (let i = 0; i < all.length; i++) {
      if (all[i].shadowRoot) deepQAll(selector, all[i].shadowRoot, out);
    }
    return out;
  }
  function wire() {
    const dz = deepQ('#vn-drop-zone');
    const allInputs = deepQAll('input[type=file]');
    if (!dz || !allInputs.length) return false;
    if (dz.dataset.vnWired === '1') return true;
    dz.dataset.vnWired = '1';
    const fi = allInputs[0];

    dz.addEventListener('click', function (e) {
      if (e.target.closest('input, button')) return;
      fi.click();
    });
    ['dragenter', 'dragover'].forEach(function (ev) {
      dz.addEventListener(ev, function (e) {
        e.preventDefault(); e.stopPropagation();
        dz.classList.add('vn-drag-active');
      });
    });
    ['dragleave', 'dragend'].forEach(function (ev) {
      dz.addEventListener(ev, function (e) {
        e.preventDefault(); e.stopPropagation();
        dz.classList.remove('vn-drag-active');
      });
    });
    dz.addEventListener('drop', function (e) {
      e.preventDefault(); e.stopPropagation();
      dz.classList.remove('vn-drag-active');
      if (e.dataTransfer.files && e.dataTransfer.files.length > 0) {
        const dt = new DataTransfer();
        dt.items.add(e.dataTransfer.files[0]);
        fi.files = dt.files;
        fi.dispatchEvent(new Event('change', { bubbles: true }));
      }
    });
    // Prevent the browser from opening the file when dropped outside the zone.
    ['dragover', 'drop'].forEach(function (ev) {
      window.addEventListener(ev, function (e) {
        if (!dz.contains(e.target)) e.preventDefault();
      });
    });
    return true;
  }
  let tries = 0;
  const tick = function () {
    if (wire() || tries++ > 80) return;
    setTimeout(tick, 100);
  };
  tick();
  // Re-wire after layout swap (post-upload → reset).
  const obs = new MutationObserver(function () { wire(); });
  obs.observe(document.body, { childList: true, subtree: true });
})();
"""
