"""Column palette — sidebar of draggable chips, grouped by data type.

Each chip exposes the column name and its `ColumnType` via
`data-vn-column` and `data-vn-type` attributes; the chart-builder JS
reads these from `dataTransfer` on drop to enforce slot type matching.

Chip wiring lives here (not in `chart_builder_panel`) because chips are
re-rendered every time the palette's `text` changes, and only this Div
can hook its own change event. The `js_on_change("text")` callback
re-runs the chip wiring after Bokeh patches the palette innerHTML —
plus a 1 s interval backstops both first-time load and any DOM update
the change event misses.
"""

from __future__ import annotations

from html import escape

from bokeh.events import DocumentReady
from bokeh.models import CustomJS, Div

from visual_notebook.data.schema import infer_schema
from visual_notebook.data.types import ColumnType
from visual_notebook.ui.theme import make_palette_css

_TYPE_GROUPS = [
    (ColumnType.NUMERIC,     "Numeric",     "numeric",     "#"),
    (ColumnType.TEMPORAL,    "Temporal",    "temporal",    "⌚"),
    (ColumnType.CATEGORICAL, "Categorical", "categorical", "A"),
    (ColumnType.BOOLEAN,     "Boolean",     "boolean",     "✓"),
    (ColumnType.OTHER,       "Other",       "other",       "?"),
]

# JS run once on DocumentReady. Defines `window.vnWireChips` so the
# palette's `js_on_change("text")` can re-trigger after every refresh.
_PALETTE_JS = r"""
console.log('[VN] palette JS loaded');
(function () {
  function deepQAll(selector, root, out) {
    root = root || document;
    out = out || [];
    out.push.apply(out, root.querySelectorAll(selector));
    root.querySelectorAll('*').forEach(function (el) {
      if (el.shadowRoot) deepQAll(selector, el.shadowRoot, out);
    });
    return out;
  }

  function wireChips() {
    const chips = deepQAll('.vn-chip');
    let newly = 0;
    chips.forEach(function (chip) {
      if (chip.dataset.vnDrag === '1') return;
      chip.dataset.vnDrag = '1';
      newly++;
      chip.addEventListener('dragstart', function (e) {
        const payload = JSON.stringify({
          column: chip.dataset.vnColumn,
          type: chip.dataset.vnType,
        });
        e.dataTransfer.effectAllowed = 'copy';
        try { e.dataTransfer.setData('application/vn-column', payload); } catch (_) {}
        e.dataTransfer.setData('text/plain', payload);
        chip.classList.add('vn-dragging');
        console.log('[VN] chip dragstart:', chip.dataset.vnColumn,
                    '(' + chip.dataset.vnType + ')');
      });
      chip.addEventListener('dragend', function () {
        chip.classList.remove('vn-dragging');
      });
    });
    if (newly > 0) console.log('[VN] wired ' + newly + ' chip(s); total in DOM: ' + chips.length);
  }

  window.vnWireChips = wireChips;
  wireChips();
  // Periodic backstop in case js_on_change misses a render (e.g. on
  // initial mount where the palette text is set before this JS runs).
  setInterval(wireChips, 1000);
})();
"""


def build_column_palette(controller, doc):
    """Sidebar Div listing draggable column chips."""
    palette = Div(
        text="",
        sizing_mode="stretch_height",
        width=240,
        stylesheets=[make_palette_css()],
    )

    def _render() -> None:
        if controller.history is None:
            palette.text = (
                "<div class='vn-palette-title'>Columns</div>"
                "<div class='vn-palette-empty'>Load a dataset to see columns.</div>"
            )
            return

        schema = infer_schema(controller.history.current.lf)
        grouped: dict[ColumnType, list[str]] = {ct: [] for ct, *_ in _TYPE_GROUPS}
        for name, ctype in schema.items():
            grouped.setdefault(ctype, []).append(name)

        sections = []
        for ctype, label, css_kind, icon in _TYPE_GROUPS:
            cols = grouped.get(ctype, [])
            if not cols:
                continue
            chips = "".join(
                f'<div class="vn-chip" draggable="true" '
                f'data-vn-column="{escape(name, quote=True)}" '
                f'data-vn-type="{css_kind}">'
                f'<span class="vn-chip-icon vn-type-{css_kind}">{icon}</span>'
                f'{escape(name)}</div>'
                for name in cols
            )
            sections.append(
                f'<div class="vn-palette-section">'
                f'<div class="vn-palette-section-title">{label}</div>'
                f'<div class="vn-chips">{chips}</div>'
                f'</div>'
            )

        palette.text = (
            "<div class='vn-palette-title'>Columns</div>"
            + ("".join(sections) or "<div class='vn-palette-empty'>No columns.</div>")
        )

    _render()
    controller.subscribe(_render)

    doc.js_on_event(DocumentReady, CustomJS(code=_PALETTE_JS))
    # After every Bokeh-side text update, the new chips need their
    # dragstart listeners. setTimeout(0) defers until the DOM has the
    # patched innerHTML.
    palette.js_on_change(
        "text",
        CustomJS(
            code="if (window.vnWireChips) setTimeout(window.vnWireChips, 0);"
        ),
    )

    return palette
