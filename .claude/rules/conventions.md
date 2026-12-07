---
description: How the dashboard and the note's collector are built — the four-file page, chart readability, data and source quirks, the interpreter trap. Matters for any code edit here.
paths:
  - "**/*.py"
  - "**/*.sh"
  - "*.html"
---

# Conventions

## The interpreter

Only `/Library/Frameworks/Python.framework/Versions/3.12/bin/python3` has every
dependency. The first `python3` on the path is conda's 3.13, which has `certifi`
but not `yfinance`; Apple's `/usr/bin/python3` (3.9) has neither (checked
2026-10-15). Always run scripts through the wrapper, which finds the right
Python and sets the certificate bundle:

    ./run.sh fetch.py

## The page is four files that must stay in sync

    dash_head.py   <title>, fonts, CSS
    dash_body.py   markup: the containers charts render into
    dash_js.py     chart engine. OPENS the <script> tag and the IIFE.
    dash_js2.py    chart specs and wiring. CLOSES the IIFE and the </script>.

`dash_js.py` and `dash_js2.py` are one JavaScript file split for editing; neither
is valid alone. `build_dashboard.py` checks the script tags balance but cannot
catch an unbalanced brace.

A chart spec in `dash_js2.py` names series ids from `series.py`. A removed series
leaves its chart silently empty; `check_panel.py` catches it.

## Every chart must be readable

Check all four before publishing:

1. **Mixed magnitudes on one axis.** Over ~50x apart needs `rebase:true` or
   `axis2:[...]`, or the smaller line renders flat.
2. **Axis decimals.** Decimals come from the axis span, not the value, or a
   series between 0.004 and 0.023 labels every gridline `0`.
3. **No forced zero baseline on a level.** Levels get a zoomed axis; only changes
   and rates start at zero.
4. **Stale data.** A forward-filled lagged series draws a flat line that reads as
   live.

`check_charts.py` runs the page and counts what each chart drew.

## Data

- **FX is inverted for display** so every line reads "up = stronger against the
  dollar". Per-cross level charts pass `raw:true` to show the real quote.
- **Forward-fill depends on the series.** Daily market data bridges 5 days;
  monthly and quarterly releases 130; EIA spot assessments are not filled, since
  they publish 2-4 days late and a fill reads as live.
- **Balance-sheet series are normalised to $bn** in `fetch.py`; FRED mixes $mn
  and $bn.
- **Sector exposure uses ETFs, not single stocks.** One name's move is not a
  rotation.

## Sources and their traps

| Source | Trap |
|---|---|
| FRED | keyless CSV, but rate-limits parallel requests; `get()` backs off |
| Yahoo | continuous futures can carry 40-day rollover gaps; check gap runs, not row counts |
| ADB | needs `economies=` and `years=` (both plural) or returns headers only |
| CFTC | Socrata API, keyless; Tuesday snapshot released Friday |
| TradingView | calendar caps a response at 2000 rows; fetch history in ≤2-month windows |
| Reuters, Bloomberg | refuse script access (401 and 403) |
| FT, WSJ | scripts get headlines from the feeds, never article bodies |

Scripts carry no browser session and must never use cookies. Aaron's logged-in
sites are read only by the note's write job, in his own Chrome.

## The overnight collector (`morning_collect.py`)

- Window by weekday: 16:00 SGT the previous day to now; on Monday, from 16:00
  SGT Friday, so Friday's European and US sessions are covered.
- Telegram is read through the public preview at `t.me/s/<channel>`: no bot,
  token or login. One page is about 20 posts; `?before=<id>` pages back until
  the window is covered.
- Each post is parsed as one block (id, time, text together). Pairing separate
  lists of texts and times misdates posts after any image-only post.
- The squawk is the note's radar only, so the pack carries no Telegram links.
- `data/tg_archive/` holds September squawk saved by a retired script. Nothing
  writes to it now.

## Emulating a public tool

Match its output shape and reconcile against it numerically. The fed funds
probabilities chain conditional probabilities across meetings, as CME does; the
page states the derivation and names the contract price as the number to check.
