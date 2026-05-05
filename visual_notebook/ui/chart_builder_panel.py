"""Chart builder — explicit chart-type pills + per-slot drop targets.

The user picks a chart type (Histogram, Scatter, …) and then drags
column chips from the palette onto labelled slots. Each slot enforces
the column type it accepts; incompatible drops show a red border.
When all required slots are filled, "Generate" dispatches to the same
`controller.execute(viz_op_id, params)` API the menu-driven flow uses.

Server bridge
-------------
A hidden `TextInput.value` carries a JSON payload from JS to Python on
"Generate" click. Server-side `_on_spec` decodes and executes.

Why not auto-render on slot fill?
A dataset with many rows + scatter is expensive; an explicit Generate
button keeps things responsive and makes the action discoverable.
"""

from __future__ import annotations

import json

from bokeh.events import DocumentReady
from bokeh.layouts import column
from bokeh.models import CustomJS, Div, TextInput

from visual_notebook.ui.theme import make_builder_css

# Chart specs — drives both the rendered HTML and the JS state machine.
# `accepts` matches the `data-vn-type` set by `column_palette`.
CHART_TYPES = [
    {
        "id": "viz_histogram",
        "label": "Histogram",
        "icon": "▥",
        "slots": [
            {"name": "column", "label": "Numeric column", "accepts": "numeric"},
        ],
        "extras": [
            {"name": "bins", "label": "Bins", "kind": "int", "default": 30},
        ],
    },
    {
        "id": "viz_scatter",
        "label": "Scatter",
        "icon": "⋯",
        "slots": [
            {"name": "x", "label": "X (numeric)", "accepts": "numeric"},
            {"name": "y", "label": "Y (numeric)", "accepts": "numeric"},
        ],
        "extras": [],
    },
    {
        "id": "viz_bar_topn",
        "label": "Bar top-N",
        "icon": "▮",
        "slots": [
            {"name": "column", "label": "Categorical column", "accepts": "categorical"},
        ],
        "extras": [
            {"name": "n", "label": "N", "kind": "int", "default": 10},
        ],
    },
    {
        "id": "viz_timeline",
        "label": "Timeline",
        "icon": "↗",
        "slots": [
            {"name": "x", "label": "X (date/time)", "accepts": "temporal"},
            {"name": "y", "label": "Y (numeric)", "accepts": "numeric"},
        ],
        "extras": [],
    },
    {
        "id": "viz_heatmap",
        "label": "Heatmap",
        "icon": "▦",
        "slots": [
            {"name": "x", "label": "X (categorical)", "accepts": "categorical"},
            {"name": "y", "label": "Y (categorical)", "accepts": "categorical"},
        ],
        "extras": [],
    },
    {
        "id": "viz_map",
        "label": "Map",
        "icon": "◯",
        "slots": [
            {"name": "lat", "label": "Latitude", "accepts": "numeric"},
            {"name": "lon", "label": "Longitude", "accepts": "numeric"},
        ],
        "extras": [],
    },
]

# JS that wires the chart builder. Receives `spec` (TextInput) and
# `chart_types` (the JSON-serialised CHART_TYPES list) via args.
_BUILDER_JS = r"""
console.log('[VN] chart_builder JS loaded');
window.addEventListener('error', function (e) {
  console.error('[VN] uncaught JS error:', e.message,
                'at', e.filename + ':' + e.lineno);
});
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

  // Find the chart-builder root (it lives inside its own shadow DOM).
  function getRoot() { return deepQ('#vn-builder'); }

  let active = chart_types[0];
  let selected = {};   // {slotName: {column, type}}
  let extras = {};     // {extraName: value}

  function renderSlots(root) {
    const slotsEl = root.querySelector('#vn-slots');
    const extrasEl = root.querySelector('#vn-extras');
    selected = {};
    extras = {};
    // Slots
    slotsEl.innerHTML = active.slots.map(function (s) {
      return (
        '<div class="vn-slot" data-slot="' + s.name + '" data-accepts="' + s.accepts + '">' +
        '<div class="vn-slot-label">' + s.label + '</div>' +
        '<div class="vn-slot-content">' +
        '<div class="vn-slot-placeholder">Drop a column here</div>' +
        '</div>' +
        '</div>'
      );
    }).join('');
    // Extras
    if (active.extras && active.extras.length) {
      extrasEl.innerHTML = active.extras.map(function (e) {
        extras[e.name] = e.default;
        return (
          '<div class="vn-extra">' +
          '<div class="vn-extra-label">' + e.label + '</div>' +
          '<input class="vn-extra-input" type="number" data-extra="' + e.name +
          '" value="' + e.default + '" />' +
          '</div>'
        );
      }).join('');
    } else {
      extrasEl.innerHTML = '';
    }
    wireSlots(root);
    wireExtras(root);
    updateGenerate(root);
  }

  function wirePills(root) {
    root.querySelectorAll('.vn-pill').forEach(function (pill) {
      pill.addEventListener('click', function () {
        const id = pill.dataset.chartId;
        const t = chart_types.find(function (c) { return c.id === id; });
        if (!t) return;
        active = t;
        root.querySelectorAll('.vn-pill').forEach(function (p) {
          p.classList.toggle('active', p === pill);
        });
        renderSlots(root);
      });
    });
  }

  function wireSlots(root) {
    root.querySelectorAll('.vn-slot').forEach(function (slot) {
      // Always allow drop on dragover. `dataTransfer.types` is unreliable
      // across shadow-DOM boundaries on some browsers, so don't gate on it.
      slot.addEventListener('dragover', function (e) {
        e.preventDefault();
        e.stopPropagation();
        slot.classList.add('vn-slot-active');
      });
      slot.addEventListener('dragenter', function (e) {
        e.preventDefault();
      });
      slot.addEventListener('dragleave', function () {
        slot.classList.remove('vn-slot-active', 'vn-slot-incompat');
      });
      slot.addEventListener('drop', function (e) {
        e.preventDefault();
        e.stopPropagation();
        slot.classList.remove('vn-slot-active', 'vn-slot-incompat');
        let raw = e.dataTransfer.getData('application/vn-column');
        if (!raw) raw = e.dataTransfer.getData('text/plain');
        console.log('[VN] drop on slot=' + slot.dataset.slot + ' raw=' + raw);
        if (!raw) return;
        let payload;
        try { payload = JSON.parse(raw); }
        catch (err) { payload = { column: raw, type: 'other' }; }
        const accepts = slot.dataset.accepts;
        if (accepts && payload.type !== accepts) {
          console.warn('[VN] type mismatch: slot wants ' + accepts +
                       ', got ' + payload.type);
          slot.classList.add('vn-slot-incompat');
          setTimeout(function () { slot.classList.remove('vn-slot-incompat'); }, 1200);
          return;
        }
        selected[slot.dataset.slot] = payload;
        const content = slot.querySelector('.vn-slot-content');
        content.innerHTML =
          '<div class="vn-slot-value">' +
          payload.column +
          '<span class="vn-slot-clear" title="Clear">×</span>' +
          '</div>';
        slot.classList.add('vn-slot-filled');
        const clearBtn = content.querySelector('.vn-slot-clear');
        clearBtn.addEventListener('click', function (ev) {
          ev.stopPropagation();
          delete selected[slot.dataset.slot];
          content.innerHTML = '<div class="vn-slot-placeholder">Drop a column here</div>';
          slot.classList.remove('vn-slot-filled');
          updateGenerate(root);
        });
        updateGenerate(root);
      });
    });
  }

  function wireExtras(root) {
    root.querySelectorAll('.vn-extra-input').forEach(function (inp) {
      inp.addEventListener('input', function () {
        extras[inp.dataset.extra] = parseFloat(inp.value);
      });
    });
  }

  function updateGenerate(root) {
    const btn = root.querySelector('#vn-generate');
    const allFilled = active.slots.every(function (s) { return selected[s.name]; });
    btn.disabled = !allFilled;
  }

  function wireGenerate(root) {
    const btn = root.querySelector('#vn-generate');
    btn.addEventListener('click', function () {
      if (btn.disabled) {
        console.log('[VN] Generate clicked but disabled');
        return;
      }
      const params = {};
      active.slots.forEach(function (s) {
        params[s.name] = selected[s.name].column;
      });
      Object.keys(extras).forEach(function (k) {
        params[k] = extras[k];
      });
      // `_ts` makes every payload unique, otherwise Bokeh would not fire
      // a change event when the same chart is re-generated.
      const payload = JSON.stringify({
        op_id: active.id,
        params: params,
        _ts: Date.now(),
      });
      console.log('[VN] dispatching chart spec:', payload);
      spec.value = payload;
    });
  }

  function wireBuilder() {
    try {
      const root = getRoot();
      if (!root) return false;
      if (root.dataset.vnWired === '1') return true;
      root.dataset.vnWired = '1';
      wirePills(root);
      renderSlots(root);
      wireGenerate(root);
      console.log('[VN] chart builder wired');
      return true;
    } catch (err) {
      console.error('[VN] chart_builder wire error:', err);
      return false;
    }
  }

  // Try immediately, then poll forever. Once `vnWired` is set, the
  // function short-circuits and the interval is effectively idle.
  wireBuilder();
  setInterval(wireBuilder, 750);
})();
"""


def _initial_html() -> str:
    """Render the initial pills + empty slot/extras containers + actions."""
    pills = "".join(
        f'<div class="vn-pill{" active" if i == 0 else ""}" '
        f'data-chart-id="{ct["id"]}">'
        f'<span>{ct["icon"]}</span>{ct["label"]}'
        f'</div>'
        for i, ct in enumerate(CHART_TYPES)
    )
    return f"""
<div id="vn-builder">
  <div class="vn-builder-title">Build a chart by dragging columns</div>
  <div class="vn-pills">{pills}</div>
  <div class="vn-slots" id="vn-slots"></div>
  <div class="vn-extras" id="vn-extras"></div>
  <div class="vn-builder-actions">
    <button id="vn-generate" class="vn-generate" disabled>Generate</button>
    <span class="vn-builder-hint">Drag a column from the sidebar onto a slot.</span>
  </div>
</div>
"""


def build_chart_builder_panel(controller, doc):
    """Build the chart-builder panel + register its drag-and-drop JS."""
    spec_input = TextInput(value="", visible=False)

    def _on_spec(_attr, _old, new) -> None:
        if not new:
            return
        try:
            data = json.loads(new)
            print(f"[VN] chart_builder dispatch: {data['op_id']} {data['params']}")
            controller.execute(data["op_id"], data["params"])
            if controller.last_error:
                print(f"[VN] chart render error: {controller.last_error}")
        except Exception as exc:  # noqa: BLE001 - want full visibility in logs
            print(f"[VN] chart_builder error: {type(exc).__name__}: {exc}")
        finally:
            spec_input.value = ""

    spec_input.on_change("value", _on_spec)

    builder_div = Div(
        text=_initial_html(),
        sizing_mode="stretch_width",
        stylesheets=[make_builder_css()],
    )

    doc.js_on_event(
        DocumentReady,
        CustomJS(
            args={"spec": spec_input, "chart_types": CHART_TYPES},
            code=_BUILDER_JS,
        ),
    )

    return column(builder_div, spec_input, sizing_mode="stretch_width")
