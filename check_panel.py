"""Staleness audit for data/panel.json — which dashboard series are drawing a
forward-filled flat line that reads as a live price.

    ./run.sh check_panel.py            everything that looks stale
    ./run.sh check_panel.py --all      every series, fresh ones included

Rule 4 of the readability rules is the one static chart checks keep missing: a
series can be present, dense and gap-free and still be wrong, because the last
real observation is a week old and every value since is a copy of it.

This found FRED's FX (DEX*) frozen for six sessions while the yen moved 2.7%,
so the dashboard drew USD/JPY flat at 159.97 while it actually traded 155.66.

"Stale" here means trailing identical values on a series that should move daily.
Policy rates and monthly releases legitimately repeat, so they are reported
separately rather than failed.
"""
import json, sys, datetime as dt
from pathlib import Path

HERE = Path(__file__).resolve().parent
P = json.loads((HERE / "data" / "panel.json").read_text())
dates, S, M = P["dates"], P["series"], P["meta"]
SHOW_ALL = "--all" in sys.argv

# Groups whose members are policy rates or slow releases: repeats are real.
SLOW = {"Corridor", "Balance sheet", "Inflation", "Activity", "Labour"}
# Series that are slow but sit in a fast GROUP. GASREGW is FRED's weekly retail
# gasoline price filed under Products alongside daily futures, so it repeats for
# four sessions between prints and was failing the run every morning.
SLOW_SERIES = {"GASREGW", "MORT-10Y"}   # MORT-10Y: Freddie Mac weekly survey
# A daily market series repeating this many sessions is drawing a flat line.
LIMIT = 3

rows = []
for sid, vals in S.items():
    meta = M.get(sid, {})
    pairs = [(d, v) for d, v in zip(dates, vals) if v is not None]
    if sid in SLOW_SERIES:
        meta = dict(meta, group="Inflation")
    if len(pairs) < 5:
        rows.append((sid, meta, None, None, len(pairs), "sparse"))
        continue
    last_d, last_v = pairs[-1]
    n = 0
    for d, v in reversed(pairs):
        if v == last_v:
            n += 1
        else:
            break
    # Prefer the publication date fetch.py recorded. The repeat heuristic below
    # is only a fallback: a yield quoted to 2dp legitimately prints the same
    # value two days running, and calling that "stale" is a false alarm.
    changed = meta.get("last_real") or (pairs[-n][0] if n < len(pairs) else pairs[0][0])
    age = (dt.date.fromisoformat(dates[-1]) - dt.date.fromisoformat(changed)).days
    slow = meta.get("group") in SLOW
    real_lag = (dt.date.fromisoformat(dates[-1]) - dt.date.fromisoformat(changed)).days
    if meta.get("last_real"):
        state = "STALE" if real_lag > 2 and not slow else "ok"
    elif n > LIMIT and not slow:
        state = "STALE"
    elif n > LIMIT:
        state = "flat (expected)"
    else:
        state = "ok"
    rows.append((sid, meta, n, changed, age, state))

# ---- every key a chart asks for must exist in the panel.
# Removing series from the registry without updating the chart specs left six
# charts pointing at ids that no longer existed, including one whose four legs
# had ALL been removed. A chart with a missing key renders empty and silently.
def check_chart_keys():
    import re
    js = (HERE / "dash_js2.py").read_text()
    have = set(S) | {"CFTC-" + k + s for k in
                     ("USD", "EUR", "JPY", "GBP", "AUD", "CNH") for s in ("-LEV", "-AM")}
    missing = []
    for sec, body in re.findall(r"put\('([^']+)',\{(.*?)\}\);", js, re.S):
        t = re.search(r"title:'([^']*)'", body)
        k = re.search(r"keys:\[([^\]]*)\]", body)
        if not k:
            continue
        keys = [x.strip().strip("'") for x in k.group(1).split(",") if x.strip()]
        if keys == ["k"]:            # a template built at runtime, not literal keys
            continue                 # its real keys are caught by check_pair_lists()
        gone = [x for x in keys if x not in have]
        if gone:
            missing.append((t.group(1) if t else sec, gone, len(gone) == len(keys)))
    return missing


# ---- keys supplied to a chart through a [['KEY','Label'],...] list.
# check_chart_keys() skips `keys:[k]` as a runtime template, which is correct —
# but it meant the ten-pair Asia FX card and the eight USD/Asia level charts were
# never validated at all. When FX moved from FRED to Yahoo, eight of ten pairs
# went dead and the card silently drew two lines for four days. Aaron found it by
# eye. Anything shaped like a series id in one of these lists is checked here.
def check_pair_lists():
    import re
    js = (HERE / "dash_js2.py").read_text()
    # CFTC legs are synthesised per contract, exactly as in check_chart_keys()
    have = set(S) | {"CFTC-" + k + suf for k in
                     ("USD", "EUR", "JPY", "GBP", "AUD", "CNH") for suf in ("-LEV", "-AM")}
    # a series id, not a label: upper/digits with = . - ^ and no spaces
    idish = re.compile(r"^[A-Z0-9][A-Z0-9=.^-]{1,13}$")
    gone = {}
    for key, label in re.findall(r"\['([^']{1,16})','([^']{0,24})'\]", js):
        if not idish.match(key) or key in have:
            continue
        # a two-letter country code or a bare word is a label pair, not a series
        if len(key) <= 3 and "=" not in key:
            continue
        gone.setdefault(key, label)
    return gone


# A weekend date in the panel means the business-day resample let a Saturday or
# Sunday observation through, which is how a thin Sunday-evening reopen once
# overwrote Friday's close for every Yahoo series.
def check_weekend_dates():
    import datetime as _dt
    bad = [d for d in dates
           if _dt.date.fromisoformat(d).weekday() >= 5]
    return bad


weekend_dates = check_weekend_dates()
chart_missing = check_chart_keys()
pair_missing = check_pair_lists()

bad = [r for r in rows if r[5] in ("STALE", "sparse")]
rows.sort(key=lambda r: -(r[2] or 0))

print(f"panel: {len(S)} series, last date {dates[-1]}\n")
hdr = f"{'series':16s} {'src':6s} {'group':16s} {'repeats':>7s}  {'last change':11s} {'state'}"
print(hdr); print("-" * len(hdr))
for sid, meta, n, changed, age, state in rows:
    if not SHOW_ALL and state not in ("STALE", "sparse"):
        continue
    print(f"{sid:16s} {meta.get('src','?'):6s} {str(meta.get('group'))[:16]:16s} "
          f"{str(n):>7s}  {str(changed):11s} {state}")

print()
if weekend_dates:
    print(f"WEEKEND DATES IN THE PANEL ({len(weekend_dates)})")
    print(f"  {', '.join(weekend_dates[:8])}")
    print("  A Saturday or Sunday row means a weekend observation survived the")
    print("  business-day resample. Friday's close is probably overwritten.")
    print()

if pair_missing:
    print("KEYS IN A [['KEY','Label'],...] CHART LIST THAT ARE NOT IN THE PANEL")
    print("  (these render as nothing and are filtered out silently)")
    for k, lab in sorted(pair_missing.items()):
        print(f"  {k:14s} labelled {lab!r}")
    print()

if chart_missing:
    print("CHART KEYS MISSING FROM THE PANEL")
    for title, gone, total in chart_missing:
        tag = "  ENTIRE CHART IS EMPTY" if total else ""
        print(f"  {title[:46]:46s} {', '.join(gone)}{tag}")
    print()

stale = [r for r in bad if r[5] == "STALE"]
if chart_missing:
    print(f"{len(chart_missing)} chart(s) reference series that are not in the panel.")
    sys.exit(1)
if stale:
    by_src = {}
    for r in stale:
        by_src.setdefault(r[1].get("src", "?"), []).append(r[0])
    for src, ids in sorted(by_src.items()):
        print(f"  {len(ids)} STALE from {src}: {', '.join(sorted(ids)[:8])}"
              + (" ..." if len(ids) > 8 else ""))
    print(f"\n{len(stale)} series are drawing a forward-filled flat line.")
    sys.exit(1)
print("no stale series")
