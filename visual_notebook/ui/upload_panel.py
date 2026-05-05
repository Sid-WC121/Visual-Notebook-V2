"""Upload panel — drag-and-drop drop zone + click-to-browse.

How the bridge works
--------------------
Bokeh widgets each live in their own Shadow DOM, which makes forwarding
DOM events between widgets fragile. We sidestep that by:

  1. Embedding a **raw** `<input type="file">` directly inside the drop
     zone `Div`. It lives in the same shadow root as the markup, so
     class-based CSS and JS event wiring just work.
  2. Reading the dropped/picked file in the browser via `FileReader`
     and base64-encoding it.
  3. Setting a hidden `TextInput.value = "filename|base64"`. Bokeh
     propagates the property change to the server through its normal
     WebSocket protocol, where `_on_payload` decodes and hands it to
     the controller.

This avoids `.click()` on hidden cross-shadow inputs (unreliable across
browsers) and avoids server-side base64 decoding of the Bokeh FileInput
binary protocol (which has its own quirks).
"""

from __future__ import annotations

import base64

from bokeh.events import DocumentReady
from bokeh.layouts import column
from bokeh.models import CustomJS, Div, TextInput

from visual_notebook.ui.theme import make_dropzone_css

# JS that wires drop-zone events. Receives `payload` (TextInput) via args.
_UPLOAD_JS = """
console.log('[VN] upload JS loaded');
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

  function readAndUpload(file, errEl) {
    if (errEl) errEl.textContent = '';
    const reader = new FileReader();
    reader.onerror = function () {
      if (errEl) errEl.textContent = 'Could not read ' + file.name;
    };
    reader.onload = function () {
      const result = reader.result || '';
      const idx = result.indexOf(',');
      if (idx < 0) {
        if (errEl) errEl.textContent = 'Empty file content';
        return;
      }
      const b64 = result.slice(idx + 1);
      payload.value = file.name + '|' + b64;
    };
    reader.readAsDataURL(file);
  }

  function wire() {
    const dz = deepQ('#vn-drop-zone');
    if (!dz) return false;
    const fi = dz.querySelector('#vn-file-raw');
    if (!fi) return false;
    if (dz.dataset.vnWired === '1') return true;
    dz.dataset.vnWired = '1';
    const errEl = dz.querySelector('#vn-drop-error');

    dz.addEventListener('click', function (e) {
      if (e.target === fi || e.target.tagName === 'INPUT') return;
      fi.click();
    });
    fi.addEventListener('change', function () {
      if (fi.files && fi.files[0]) readAndUpload(fi.files[0], errEl);
      fi.value = '';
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
      if (e.dataTransfer.files && e.dataTransfer.files[0]) {
        readAndUpload(e.dataTransfer.files[0], errEl);
      }
    });
    return true;
  }

  // Stop the browser opening the file when dropped outside the zone.
  ['dragover', 'drop'].forEach(function (ev) {
    window.addEventListener(ev, function (e) {
      const path = e.composedPath ? e.composedPath() : [];
      const onZone = path.some(function (n) {
        return n && n.id === 'vn-drop-zone';
      });
      if (!onZone) e.preventDefault();
    });
  });

  let tries = 0;
  const tick = function () {
    if (wire() || tries++ > 100) return;
    setTimeout(tick, 100);
  };
  tick();
  // Re-wire on layout swap (post-upload → reset).
  const obs = new MutationObserver(function () { wire(); });
  obs.observe(document.body, { childList: true, subtree: true });
})();
"""


def build_upload_panel(controller, doc):
    """Build the upload section. `doc` is the Bokeh document — needed to
    register the DocumentReady JS that wires up the drop zone."""

    payload = TextInput(value="", visible=False)

    drop_div = Div(
        text="""
<div class="vn-zone" id="vn-drop-zone">
  <input id="vn-file-raw" type="file" accept=".csv,.tsv,.parquet" style="display:none">
  <div class="vn-icon">⬆</div>
  <div class="vn-title">Drop a file here</div>
  <div class="vn-subtitle">or click anywhere in this area to browse</div>
  <div class="vn-formats">
    <span>.csv</span><span>.tsv</span><span>.parquet</span>
  </div>
  <div class="vn-error" id="vn-drop-error"></div>
  <div class="vn-tip">All processing runs locally — no data leaves your machine.</div>
</div>
""",
        sizing_mode="stretch_width",
        stylesheets=[make_dropzone_css()],
    )

    error_msg = Div(text="", sizing_mode="stretch_width")

    def _on_payload(_attr, _old, new) -> None:
        if not new or "|" not in new:
            return
        filename, _, b64 = new.partition("|")
        try:
            content = base64.b64decode(b64)
        except Exception as exc:  # noqa: BLE001
            error_msg.text = (
                "<div style='color:#ef4444;text-align:center;padding:14px 0;"
                "font-family:ui-monospace,monospace;font-size:13px'>"
                f"Decode failed: {exc}</div>"
            )
            return
        controller.load_dataset(filename, content)
        if controller.last_error:
            error_msg.text = (
                "<div style='color:#ef4444;text-align:center;padding:14px 0;"
                "font-family:ui-monospace,monospace;font-size:13px'>"
                f"Could not parse <b>{filename}</b><br>{controller.last_error}</div>"
            )
        else:
            error_msg.text = ""
        # Reset so the same file can be re-selected.
        payload.value = ""

    payload.on_change("value", _on_payload)

    doc.js_on_event(
        DocumentReady,
        CustomJS(args={"payload": payload}, code=_UPLOAD_JS),
    )

    return column(drop_div, error_msg, payload, sizing_mode="stretch_width")
