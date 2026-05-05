"""Top menu bar — fully custom Div-based dropdowns.

We don't use Bokeh's `Dropdown` widget because its menu is rendered
with the framework's bundled CSS (white background, light text) that
our `:host` stylesheet can't reliably override across Bokeh versions.

Instead, the entire bar is one `Div` with our own HTML + CSS, and a
hidden `TextInput` carries the chosen op id back to the server. JS
shows/hides the menus, dispatches selection, and closes on outside
click.
"""

from __future__ import annotations

from typing import Callable

from bokeh.events import DocumentReady
from bokeh.layouts import column
from bokeh.models import CustomJS, Div, InlineStyleSheet, TextInput

from visual_notebook.domain.operations import operations_by_menu

MENU_ORDER = ["Data", "Filter", "Group", "Visualize", "View"]

_MENUBAR_CSS = """
:host {
    display: block;
    background: #16161a;
    border-bottom: 1px solid #2a2a30;
    padding: 10px 18px;
    position: relative;
    z-index: 100;
}
.vn-menubar {
    display: flex;
    gap: 4px;
    flex-wrap: wrap;
    font-family: -apple-system, system-ui, "Segoe UI", Roboto, sans-serif;
}
.vn-menu-trigger {
    position: relative;
    display: inline-flex;
    align-items: center;
    gap: 8px;
    padding: 8px 14px;
    background: #1c1c22;
    border: 1px solid #2a2a30;
    border-radius: 7px;
    color: #e8e8ee;
    font-size: 13px;
    font-weight: 500;
    cursor: pointer;
    user-select: none;
    transition: background 0.12s ease, border-color 0.12s ease;
}
.vn-menu-trigger:hover {
    background: #232329;
    border-color: #3a3a44;
}
.vn-menu-trigger.open {
    background: #232329;
    border-color: #6366f1;
    box-shadow: 0 0 0 3px rgba(99,102,241,0.18);
}
.vn-menu-arrow {
    font-size: 9px;
    color: #9a9aa8;
    transition: transform 0.15s ease;
    margin-top: 1px;
}
.vn-menu-trigger.open .vn-menu-arrow {
    transform: rotate(180deg);
    color: #a5b4fc;
}
.vn-menu-pop {
    display: none;
    position: absolute;
    top: calc(100% + 6px);
    left: 0;
    min-width: 240px;
    background: #1c1c22;
    border: 1px solid #4a4a55;
    border-radius: 10px;
    padding: 6px;
    box-shadow:
        0 0 0 1px rgba(99,102,241,0.15),
        0 16px 48px rgba(0,0,0,0.7),
        0 4px 16px rgba(0,0,0,0.5);
    z-index: 9999;
    animation: vn-menu-fade 0.12s ease;
}
@keyframes vn-menu-fade {
    from { opacity: 0; transform: translateY(-4px); }
    to   { opacity: 1; transform: translateY(0); }
}
.vn-menu-trigger.open .vn-menu-pop { display: block; }
.vn-menu-item {
    padding: 9px 14px;
    color: #e8e8ee;
    font-size: 13px;
    border-radius: 6px;
    cursor: pointer;
    user-select: none;
    transition: background 0.08s ease, color 0.08s ease;
}
.vn-menu-item:hover {
    background: linear-gradient(180deg, #6366f1 0%, #4f46e5 100%);
    color: white;
}
.vn-menu-item.disabled {
    color: #6a6a78;
    cursor: not-allowed;
}
.vn-menu-empty {
    padding: 9px 14px;
    color: #6a6a78;
    font-size: 12px;
    font-style: italic;
}
"""

_MENUBAR_JS = r"""
console.log('[VN] menubar JS loaded');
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

  let outsideHandlerInstalled = false;

  function wireMenubar() {
    try {
      const root = deepQ('#vn-menubar');
      if (!root) return false;
      if (root.dataset.vnWired === '1') return true;
      root.dataset.vnWired = '1';

      function closeAll() {
        root.querySelectorAll('.vn-menu-trigger.open').forEach(function (t) {
          t.classList.remove('open');
        });
      }

      const triggers = root.querySelectorAll('.vn-menu-trigger');
      console.log('[VN] menubar wiring ' + triggers.length + ' trigger(s)');
      triggers.forEach(function (trigger) {
        trigger.addEventListener('click', function (e) {
          console.log('[VN] menu trigger clicked:', trigger.dataset.menu);
          e.stopPropagation();
          const wasOpen = trigger.classList.contains('open');
          closeAll();
          if (!wasOpen) trigger.classList.add('open');
        });
        // Clicks on the popup background should NOT bubble to the
        // trigger (which would toggle the menu closed unexpectedly).
        const pop = trigger.querySelector('.vn-menu-pop');
        if (pop) {
          pop.addEventListener('click', function (e) { e.stopPropagation(); });
        }
        trigger.querySelectorAll('.vn-menu-item').forEach(function (item) {
          if (item.classList.contains('disabled')) return;
          item.addEventListener('click', function (e) {
            e.stopPropagation();
            const opId = item.dataset.opId;
            console.log('[VN] menu item clicked:', opId);
            if (!opId) return;
            closeAll();
            // `_ts` makes every dispatch unique so Bokeh fires `value`
            // change even when the same op is invoked twice in a row.
            const v = opId + '|' + Date.now();
            opSelect.value = v;
            console.log('[VN] opSelect.value set to:', v);
          });
        });
      });
      if (!outsideHandlerInstalled) {
        outsideHandlerInstalled = true;
        document.addEventListener('click', function (e) {
          const path = e.composedPath ? e.composedPath() : [];
          const inside = path.some(function (n) {
            return n && n.id === 'vn-menubar';
          });
          if (!inside) closeAll();
        }, true);
      }
      console.log('[VN] menubar wired successfully');
      return true;
    } catch (err) {
      console.error('[VN] menubar wire error:', err);
      return false;
    }
  }

  // Try immediately, then poll forever (no max). The `vnWired` flag
  // makes subsequent calls a no-op once the bar is set up.
  wireMenubar();
  setInterval(wireMenubar, 750);
})();
"""


def _make_menubar_css() -> InlineStyleSheet:
    return InlineStyleSheet(css=_MENUBAR_CSS)


def build_menu_bar(on_select: Callable[[str], None], doc):
    """Build the custom menu bar.

    `on_select(op_id)` is invoked with the chosen operation id. `doc` is
    needed to register the JS that wires the dropdowns and outside-click.
    """
    grouped = operations_by_menu()
    triggers_html = []
    for menu_name in MENU_ORDER:
        ops = grouped.get(menu_name, [])
        if ops:
            items = "".join(
                f'<div class="vn-menu-item" data-op-id="{op.id}">{op.label}</div>'
                for op in ops
            )
        else:
            items = '<div class="vn-menu-empty">No operations</div>'
        triggers_html.append(
            f'<div class="vn-menu-trigger" data-menu="{menu_name}">'
            f'<span>{menu_name}</span>'
            f'<span class="vn-menu-arrow">▾</span>'
            f'<div class="vn-menu-pop">{items}</div>'
            f'</div>'
        )

    bar_div = Div(
        text=f'<div id="vn-menubar" class="vn-menubar">{"".join(triggers_html)}</div>',
        sizing_mode="stretch_width",
        stylesheets=[_make_menubar_css()],
    )

    op_select = TextInput(value="", visible=False)

    def _on_op_select(_attr, _old, new) -> None:
        if not new:
            return
        op_id = new.split("|", 1)[0]
        print(f"[VN] menubar dispatch: {op_id}")
        try:
            on_select(op_id)
        except Exception as exc:  # noqa: BLE001
            print(f"[VN] menubar on_select error: {type(exc).__name__}: {exc}")
        finally:
            op_select.value = ""

    op_select.on_change("value", _on_op_select)

    doc.js_on_event(
        DocumentReady,
        CustomJS(args={"opSelect": op_select}, code=_MENUBAR_JS),
    )

    return column(bar_div, op_select, sizing_mode="stretch_width")
