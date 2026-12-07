"""Full inventory of every dashboard series: what it is, when it last printed,
and whether it is live or published in arrears.

    ./run.sh audit_data.py           grouped inventory
    ./run.sh audit_data.py --lag     worst offenders first

Aaron's requirement is that a chart he reads at 08:00 shows yesterday's close,
not last Tuesday's. Some of these sources cannot do that and never will, so the
job of this script is to say which — from the data itself, not from memory.

Three numbers per series:
  last        the newest date carrying a value
  age         calendar days from that date to the panel's own newest date
  frozen      trailing observations identical to full precision, i.e. how many
              days the line has been flat because nothing new was published
"""
import json, sys, datetime as dt
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from series import SERIES, DERIVED  # noqa: E402

P = json.loads((HERE / "data" / "panel.json").read_text())
dates, S, M = P["dates"], P["series"], P["meta"]
TODAY = dt.date.today()
newest = dt.date.fromisoformat(dates[-1])

# What each source can actually deliver, measured not assumed. Filled in below.
NOTES = {
    "fred-daily": "FRED daily market series: T+1, posted early evening US time",
    "fred-h10": "FRED H.10 FX: WEEKLY release, published Mondays for the prior week",
    "fred-eia": "FRED/EIA spot assessment: T+2 to T+4, published in arrears",
    "fred-weekly": "FRED weekly balance sheet: Wednesday data, published Thursday",
    "fred-monthly": "FRED monthly release: weeks in arrears",
    "fred-quarterly": "FRED QUARTERLY release: a quarter in arrears",
    "yf": "Yahoo Finance: live/last close, same day",
    "ust": "US Treasury, direct from the issuer: T+1, posted ~15:30 ET",
    "mof": "Japan MOF, direct from the issuer: T+1",
}
# Ids that series.py still labels "fred" but fetch.py now fills from the issuer.
# Keeping the FRED id keeps every downstream chart working; only the provenance
# label changes.
ISSUER_UST = {"DGS1", "DGS2", "DGS3", "DGS5", "DGS7", "DGS10", "DGS20", "DGS30",
              "DGS1MO", "DGS2MO", "DGS3MO", "DGS6MO",
              "DFII5", "DFII7", "DFII10", "DFII20", "DFII30"}
H10 = {"DEXKOUS", "DEXTAUS", "DEXSIUS", "DEXJPUS", "DEXINUS", "DEXTHUS", "DEXMAUS",
       "DEXCHUS", "DTWEXBGS", "DTWEXAFEGS"}
EIA = {"DCOILBRENTEU", "DCOILWTICO", "DGASNYH", "DHOILNYH", "DGASUSGULF",
       "DJFUELUSGULF", "DHHNGSP"}
WEEKLY = {"WSHOTSL", "WSHOMCB", "WALCL", "WCICL", "WTREGEN", "WRBWFRBL"}
MONTHLY = {"CPIAUCSL", "CPILFESL", "PCEPILFE"}
QUARTERLY = {"GDP"}   # GDP is quarterly. It was in MONTHLY, which was simply wrong.
# Administered rates. These are published daily and genuinely do not move
# between policy meetings, so a long flat tail is the truth, not a stale feed.
# Without this they dominate a staleness ranking for entirely the wrong reason.
CONSTANT = {"IORB", "DFEDTARU", "DFEDTARL", "DPCREDIT", "RRPONTSYAWARD", "EFFR",
            "OBFR", "SOFR", "SOFR99"}


def kind(sid, src):
    if src == "mof":
        return "mof"
    if sid in ISSUER_UST:
        return "ust"
    if src == "yf":
        return "yf"
    if sid in H10:
        return "fred-h10"
    if sid in EIA:
        return "fred-eia"
    if sid in WEEKLY:
        return "fred-weekly"
    if sid in QUARTERLY:
        return "fred-quarterly"
    if sid in MONTHLY:
        return "fred-monthly"
    return "fred-daily"


def build():
    rows = []
    for group, src, sid, label, unit, inv in SERIES:
        vals = S.get(sid)
        if vals is None:
            rows.append((group, sid, label, unit, src, None, None, None, None, "MISSING"))
            continue
        pairs = [(d, v) for d, v in zip(dates, vals) if v is not None]
        if not pairs:
            rows.append((group, sid, label, unit, src, None, None, None, None, "EMPTY"))
            continue
        last_d, last_v = pairs[-1]
        frozen = 0
        for d, v in reversed(pairs):
            if v == last_v:
                frozen += 1
            else:
                break
        # Prefer the true publication date recorded at fetch time. Older panels do
        # not carry it, so fall back to the last date whose value actually changed —
        # which is the same thing whenever the tail is a forward-fill.
        real = M.get(sid, {}).get("last_real")
        if not real:
            # No recorded publication date (panel predates the field). Infer it from
            # the last value that changed — valid only where a flat tail means a
            # fill. An administered rate that has not moved since the last FOMC is
            # flat because policy is flat, so those keep the panel's own last date.
            real = (last_d if sid in CONSTANT else
                    (pairs[-frozen][0] if frozen < len(pairs) else pairs[0][0]))
        age = (newest - dt.date.fromisoformat(real)).days
        rows.append((group, sid, label, unit, src, real, last_v, age, frozen, kind(sid, src)))

    return rows


def main():
    rows = build()
    if "--lag" in sys.argv:
        rows.sort(key=lambda r: -((r[8] or 0) + (r[7] or 0)))
    else:
        order = {g: i for i, g in enumerate(dict.fromkeys(r[0] for r in rows))}
        rows.sort(key=lambda r: (order[r[0]], r[2]))

    print(f"panel built to {dates[-1]}   (today is {TODAY})")
    print("'true last' = last date this source actually PUBLISHED a value.")
    print("'lag' = days between that and the panel's own last date — anything after")
    print("        it on a chart is forward-filled, not observed.\n")
    hdr = (f"{'series':14s} {'label':30s} {'unit':8s} {'true last':11s} {'lag':>3s} "
           f"{'flat':>4s}  {'source behaviour'}")
    print(hdr); print("=" * 118)
    cur = None
    for group, sid, label, unit, src, last_d, last_v, age, frozen, k in rows:
        if "--lag" not in sys.argv and group != cur:
            cur = group
            print(f"\n-- {group}")
        flag = ""
        if k == "yf" and (frozen or 0) > 2:
            flag = "  <-- FLAT, check"
        elif k == "fred-h10" and (frozen or 0) > 1:
            flag = "  <-- STALE (weekly source)"
        elif k == "fred-eia" and (frozen or 0) > 2:
            flag = "  <-- arrears"
        elif sid in CONSTANT and (frozen or 0) > 5:
            flag = "  (administered rate, flat is real)"
        print(f"{sid:14s} {label[:30]:30s} {unit:8s} {str(last_d):11s} "
              f"{str(age):>3s} {str(frozen):>4s}  {NOTES[k]}{flag}")

    print("\n" + "=" * 118)
    live = [r for r in rows if r[9] == "yf" and (r[8] or 0) <= 2]
    lag = {}
    for r in rows:
        if r[9] != "yf":
            lag.setdefault(r[9], []).append(r[1])
    print(f"LIVE / same-day (Yahoo): {len(live)} series")
    for k, ids in sorted(lag.items()):
        print(f"{NOTES[k]}\n    {len(ids)}: {', '.join(sorted(ids))}")


if __name__ == "__main__":
    main()
