# CLAUDE.md — Macro Dashboard Site

The macro dashboard (about 133 daily series since 2015: rates, FX, commodities,
equities), rebuilt and published by GitHub on a timer so it stays current with
Aaron's Mac off. Public at https://alloutaaron.github.io/macro-dashboard-live/.

## How it runs

`.github/workflows/refresh.yml` runs every 3 hours on a GitHub macOS machine:
`fetch.py` -> `build_dashboard.py` -> `check_charts.py` (must pass, or nothing
deploys) -> GitHub Pages. `check_panel.py` reports stale series but never blocks.
`data/` is carried between runs with the Actions cache, so a source that fails
falls back to its last good copy.

Run it now: Actions tab -> refresh -> Run workflow, or
`gh workflow run refresh.yml`.

## Locally

Always `./run.sh <script>`, never bare `python3` (only the framework 3.12 Python
has yfinance and certifi). `./run.sh serve.py` serves it with a working Refresh
button at http://localhost:8765.

## Rules

- The code came from `../Macro Dashboard` on 2026-12-07; its git history stays
  there. The overnight note and the Overnight Tape feed still live in that
  project.
- Every chart must be readable, and states its source from metadata
  (`series.py` -> `fetch.py` -> `dash_js.py`), never hand-written.
- Removing a series means updating the charts that draw it.
- This repo is public: no credentials, personal data or cookies, ever.
