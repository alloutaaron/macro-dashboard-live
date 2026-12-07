"""Render data/panel.json into a self-contained dashboard.html.

No chart library: every path is computed in the page from the embedded panel,
which keeps the file small and inside the Artifact CSP.

The page source lives in four pieces so it stays editable:
    dash_head.py  <title>, fonts, CSS
    dash_body.py  markup
    dash_js.py    the chart engine (opens the <script> and the IIFE)
    dash_js2.py   chart specs, calendar, FedWatch, wiring (closes both)
"""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from dash_head import HEAD   # noqa: E402
from dash_body import BODY   # noqa: E402
from dash_js import JS       # noqa: E402
from dash_js2 import JS2     # noqa: E402

payload = (HERE / "data" / "panel.json").read_text()
out = HEAD + BODY + JS.replace("__DATA__", payload) + JS2
(HERE / "dashboard.html").write_text(out)

# cheap structural checks — a broken tag here is invisible until the page loads
assert out.count("<script") == out.count("</script>"), "unbalanced script tags"
assert "__DATA__" not in out, "payload not substituted"
print(f"dashboard.html: {len(out)/1e6:.2f} MB, "
      f"{out.count('<script')} script blocks")
