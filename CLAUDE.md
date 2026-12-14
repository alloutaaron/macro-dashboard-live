# CLAUDE.md — Macro Dashboard Site

The macro dashboard (about 133 daily series since 2015: rates, FX, commodities,
equities), rebuilt and published by GitHub on a timer so it stays current with
Aaron's Mac off. Public at https://alloutaaron.github.io/macro-dashboard-live/.

## How it runs

`.github/workflows/refresh.yml` runs every 3 hours on a GitHub **Linux**
machine (macOS machines queued 15 min and were cancelled, 2026-12-07):
master Excel down from the Release -> `fetch.py` -> master back up ->
`build_dashboard.py` -> `check_charts.py` (runs the page in Node; must pass, or
nothing deploys) -> GitHub Pages. `check_panel.py` reports but never blocks.

**Monthly and weekly releases** (the Inflation and jobs section) come from
`macro.py`: each value sits only on the row of the month or week it describes,
never forward-filled, and the page joins them with a dot per release
(`sparse` in the meta). Keep any new monthly series there, not in `SERIES`.

`panel.json` is published beside the page; the overnight note and the Overnight
Tape download it (`../Macro Dashboard/get_panel.py`), so a series id they read
must not be renamed without updating them. One run is timed for 06:17 SGT, an
hour before the note.

**The master Excel file** (`store.py`, `data/macro-data.xlsx`) holds every raw
series since 2015 and only grows. It lives in the repo's `data` Release, not in
git: https://github.com/alloutaaron/macro-dashboard-live/releases/download/data/macro-data.xlsx
- Each run asks Yahoo for the last 10 days only; once every 7 days (or with
  the Run workflow "full" box ticked) it re-downloads everything and logs what
  changed in the Revisions sheet.
- A source's newer value replaces an older one; a value a source drops is kept.
- Checks before saving: a lost value, lost column, shrinking row count or future
  date **blocks** the save and fails the run (the dashboard keeps its last good
  version). Implausible jumps and series that stop arriving are warnings, in the
  Checks sheet.
- `sync_excel.py`, run hourly on Aaron's Mac by launchd
  (`com.aaron.macro-data.sync`, installed by `./install_sync.sh`), copies it to
  `~/Documents/Claude - Co Work/Macro Data/macro-data.xlsx`. Read-only.

Run it now: Actions tab -> refresh -> Run workflow, or
`gh workflow run refresh.yml` (add `-f full=true` for a full re-download).

## Things that need a yearly or occasional hand

- **FOMC dates** are typed into `FOMC_ALL` in `dash_js2.py` from
  federalreserve.gov; extend it when the Fed publishes the next year (through
  Nov 2027 as of 2026-12-08). Rate decisions only: a "Monetary Policy Strategy
  Meeting" (Oct 2027) is not one, and CME omits it. The table uses CME's
  published method plus two rules inferred from CME's own table (comment in
  `dash_js2.py`); check it against CME's FedWatch "Probabilities" view.
  Futures contract months roll on their own (`_months` in `series.py`).
- **Supercore CPI weights**: `CPI_RI` in `macro.py` needs each new
  December's relative importance (core services, rent, OER), which BLS
  publishes in January or February. BLS refuses scripts (403); read it in a
  browser. Missing, the new year reuses the latest weights and the run warns.
- **PCE breadth** (Warsh's share of items up >3%) reads BEA's underlying
  workbook; if table 2.4.4U's layout changes, `macro.py` raises and the run
  keeps the published values rather than blanking the chart.
- **ADB** stopped serving the US series and the yield-volatility download
  (found 2026-12-07); one rejected country fails the whole request.
- **Asian FX** all comes from the ECB's euro reference rates (its own
  history file), one fixing at ~14:10 CET; no TWD. Yahoo FX ids are in
  `series.RETIRED`, which is how a column is removed from the master on
  purpose. Yahoo's IDR=X printed false 3-4% moves in Nov 2026.

## Locally

Always `./run.sh <script>`, never bare `python3` (only the framework 3.12 Python
has yfinance and certifi). A local `fetch.py` run reads and writes the master in
`data/` but never uploads it; only the GitHub job updates the Release.
To look at the page, serve the folder (the file is too big for the browser
pane to open directly): the `dashboard-site-preview` entry in
`../Macro Dashboard/.claude/launch.json`.

## Rules

- The code came from `../Macro Dashboard` on 2026-12-07; its git history stays
  there. The overnight note and the Overnight Tape feed still live in that
  project.
- Every chart must be readable, and states its source from metadata
  (`series.py` -> `fetch.py` -> `dash_js.py`), never hand-written.
- Chart look: gridlines come from `niceTicks` (round steps, 3-6 lines), never
  even fractions of the range; each line's latest value is a tag at the right
  edge; colours come from `CC` in `dash_js.py`, checked with the dataviz palette
  validator (re-run it before changing a colour); a chart's explanation sits
  behind its "i". Chart text is sized to the card, so check a phone width too.
- Removing a series means updating the charts that draw it.
- This repo is public: no credentials, personal data or cookies, ever.
