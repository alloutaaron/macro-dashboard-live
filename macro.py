"""Monthly and weekly releases: inflation and the labour market.

These are kept at their own frequency. The daily panel carries CPI forward for
up to 130 days, which draws a flat line that reads as a live print. Instead,
fetch.py puts each value into the panel ONLY on the row of the month (or week)
it describes, and the page joins those points with a dot on each, breaking the
line where a release is missing (October 2025: no CPI or household survey,
because of the government shutdown).

Sources, all free and keyless:
  FRED republishes BLS, BEA, DOL and regional-Fed series (checked current on
  2026-12-14: CPI to Nov 2026, PCE and PPI to Oct, claims to the week of 5 Dec).
  BEA's own underlying-detail workbook for the PCE breadth measure.
"""
import datetime as dt
import io
import json

import pandas as pd

FRED_PAGE = "https://fred.stlouisfed.org/series/"
BEA_XLSX = "https://apps.bea.gov/national/Release/XLS/Underlying/Section2All_xls.xlsx"
BEA_PAGE = "https://apps.bea.gov/iTable/?reqid=19&step=2&isuri=1&categories=underlying"
LIVE_PANEL = "https://alloutaaron.github.io/macro-dashboard-live/panel.json"

# (key, FRED id, label, unit, transform, freq, publisher)
#   yoy  % change on twelve months, computed on the monthly observations
#   lvl  as published          chg  change on the month
#   k    persons -> thousands   mn  thousands -> millions   mnp  persons -> millions
MACRO = [
 # ---- inflation
 ("CPI_YY",      "CPIAUCSL",   "CPI",                          "%", "yoy", "M", "BLS"),
 ("CORECPI_YY",  "CPILFESL",   "Core CPI",                     "%", "yoy", "M", "BLS"),
 ("PCE_YY",      "PCEPI",      "PCE",                          "%", "yoy", "M", "BEA"),
 ("COREPCE_YY",  "PCEPILFE",   "Core PCE",                     "%", "yoy", "M", "BEA"),
 # BEA publishes supercore PCE itself: services excluding energy and housing.
 ("SUPERPCE_YY", "IA001260M",  "Supercore PCE",                "%", "yoy", "M", "BEA"),
 ("PPI_YY",      "PPIFIS",     "PPI final demand",             "%", "yoy", "M", "BLS"),
 ("COREPPI_YY",  "PPIFES",     "Core PPI (ex food, energy)",   "%", "yoy", "M", "BLS"),
 # PPICOR has the same title as PPIFES but is NOT seasonally adjusted.
 ("COREPPIX_YY", "WPSFD49116", "Core PPI (ex food, energy, trade)", "%", "yoy", "M", "BLS"),
 ("MEDCPI",      "MEDCPIM159SFRBCLE",    "Median CPI",         "%", "lvl", "M", "Cleveland Fed"),
 ("TRIMPCE",     "PCETRIM12M159SFRBDAL", "Trimmed-mean PCE",   "%", "lvl", "M", "Dallas Fed"),
 ("STICKYCPI",   "CORESTICKM159SFRBATL", "Sticky core CPI",    "%", "lvl", "M", "Atlanta Fed"),
 ("AHE_YY",      "CES0500000003",        "Average hourly earnings", "%", "yoy", "M", "BLS"),
 ("WAGETRACK",   "FRBATLWGT3MMAUMHWGO",  "Atlanta Fed wage tracker", "%", "lvl", "M", "Atlanta Fed"),
 ("EXPINF1Y",    "EXPINF1YR",            "1y expected inflation (model)", "%", "lvl", "M", "Cleveland Fed"),
 # ---- labour market
 ("ICSA_K",      "ICSA",     "Initial claims",                 "k",  "k",   "W", "Dept of Labor"),
 ("IC4WSA_K",    "IC4WSA",   "Initial claims, 4-week average", "k",  "k",   "W", "Dept of Labor"),
 ("CCSA_MN",     "CCSA",     "Continuing claims",              "mn", "mnp", "W", "Dept of Labor"),
 ("NFP_CHG",     "PAYEMS",   "Nonfarm payrolls, change on month", "k", "chg", "M", "BLS"),
 ("UNRATE_M",    "UNRATE",   "Unemployment rate (U-3)",        "%", "lvl", "M", "BLS"),
 ("U6_M",        "U6RATE",   "U-6 underemployment",            "%", "lvl", "M", "BLS"),
 ("EPOP2554",    "LNS12300060", "Employed share of 25-54s",    "%", "lvl", "M", "BLS"),
 ("JOLTS_OPEN",  "JTSJOR",   "Job openings rate",              "%", "lvl", "M", "BLS JOLTS"),
 ("JOLTS_QUIT",  "JTSQUR",   "Quits rate",                     "%", "lvl", "M", "BLS JOLTS"),
 ("JOLTS_HIRE",  "JTSHIR",   "Hires rate",                     "%", "lvl", "M", "BLS JOLTS"),
 ("SAHM",        "SAHMREALTIME", "Sahm rule indicator",        "pp", "lvl", "M", "St. Louis Fed"),
]

JOB_PCT = {"UNRATE_M", "U6_M", "EPOP2554", "JOLTS_OPEN", "JOLTS_QUIT", "JOLTS_HIRE"}

# Supercore CPI is not a published BLS series. It is built here as core services
# (CUSR0000SASLE) less rent of primary residence (CUSR0000SEHA) and owners'
# equivalent rent (CUSR0000SEHC): the market's "core services ex housing", which
# keeps hotels in, as BEA's supercore PCE does. Each month's change is the
# components' changes weighted by their relative importance, which BLS publishes
# for each December and which drifts with relative prices through the next year.
# Checked 2026-12-14 against published month-on-month supercore: Oct 2026 0.40%
# (published 0.40%), Nov 2026 0.45% (published 0.44-0.45%). Excluding all of
# shelter instead gave 0.23% for November, which is why shelter is not used.
# CPI-U, U.S. city average, December of the year, percent of all items:
# (services less energy services, rent of primary residence, OER of residences),
# from BLS's relative importance tables (bls.gov/cpi/tables/relative-importance/,
# 2010-19 from its archive zip), read 2026-12-14. EACH JANUARY OR FEBRUARY add
# the new December's three numbers, or the new year falls back to the latest
# weights (printed as a warning).
SUPER_PARTS = ("CUSR0000SASLE", "CUSR0000SEHA", "CUSR0000SEHC")
CPI_RI = {
 2013: (57.353, 6.977, 23.900), 2014: (58.305, 7.159, 24.339),
 2015: (59.556, 7.733, 24.227), 2016: (60.162, 7.875, 24.583),
 2017: (59.254, 7.823, 23.747), 2018: (59.809, 7.943, 24.054),
 2019: (59.387, 7.792, 24.071), 2020: (59.526, 7.862, 24.263),
 2021: (57.583, 7.398, 24.251), 2022: (58.187, 7.528, 25.424),
 2023: (60.899, 7.671, 26.769), 2024: (60.705, 7.499, 26.282),
 2025: (60.744, 7.840, 26.204),
}


def _monthly(s):
    s = s.copy()
    s.index = s.index.to_period("M").to_timestamp()
    s = s[~s.index.duplicated(keep="last")]
    return s.asfreq("MS")          # a missing month becomes a gap, never a neighbour


def _transform(s, how, freq):
    if freq == "M":
        s = _monthly(s)
    if how == "yoy":
        return s.pct_change(12, fill_method=None) * 100
    if how == "chg":
        return s.diff()
    if how == "k":
        return s / 1000.0
    if how == "mn":
        return s / 1000.0
    if how == "mnp":
        return s / 1e6
    return s


def supercore_cpi(parts):
    """Chained index of core services less rent and OER, then % change on the year.

    parts: [core services, rent, OER] raw index series, in SUPER_PARTS order.
    """
    ps = [_monthly(x) for x in parts]
    have = [d for d in ps[0].index if d >= pd.Timestamp(2013, 12, 1)
            and all(pd.notna(x.get(d)) for x in ps)]
    idx = {have[0]: 100.0}
    warned = set()
    for prev, cur in zip(have, have[1:]):
        yr = cur.year - 1
        if yr not in CPI_RI:
            yr = max(CPI_RI)
            if cur.year not in warned:
                print(f"  WARN supercore CPI: no BLS weights for Dec {cur.year - 1}; "
                      f"using Dec {yr} (add them to CPI_RI in macro.py)")
                warned.add(cur.year)
        base = pd.Timestamp(cur.year - 1, 12, 1)
        drift = base in idx and base <= prev
        w = [ri * (x[prev] / x[base] if drift else 1.0) for ri, x in zip(CPI_RI[yr], ps)]
        g = [x[cur] / x[prev] - 1 for x in ps]
        core = (w[0] * g[0] - w[1] * g[1] - w[2] * g[2]) / (w[0] - w[1] - w[2])
        idx[cur] = idx[prev] * (1 + core)
    s = pd.Series(idx).sort_index().asfreq("MS")
    return s.pct_change(12, fill_method=None) * 100


def pce_breadth(get):
    """Share of the detailed PCE items whose prices rose more than 3%.

    Kevin Warsh's measure (Jackson Hole, 28 Aug 2026): of ~200 PCE components,
    the share up more than 3% over 12 months (54% then, 32% on average in the two
    decades before the pandemic, ~77% at the peak) and over 6 months annualized.
    The speech does not give its item list or say whether items are weighted.
    This reconstruction counts each bottom-level line of BEA table 2.4.4U
    equally (household goods and services; nonprofit output and addenda left
    out; ~220 items). Checked 2026-12-14: 2000-19 average 32%, 2022 peak 74%,
    Oct 2026 51% against his 52% for the same month.
    """
    import openpyxl
    wb = openpyxl.load_workbook(io.BytesIO(get(BEA_XLSX)), read_only=True)
    rows = list(wb["U20404-M"].iter_rows(values_only=True))
    h = next(i for i, r in enumerate(rows) if r and r[0] == "Line")
    months = [c for c in rows[h][3:]]
    body = []
    for r in rows[h + 1:]:
        if not r or r[0] is None or not str(r[0]).strip().isdigit():
            continue
        lab = r[1] or ""
        body.append((lab.strip(), len(lab) - len(lab.lstrip(" ")), r[3:]))
    # Household goods and services: from "Goods" down to the nonprofit block.
    a = next(i for i, b in enumerate(body) if b[0] == "Goods")
    z = next(i for i, b in enumerate(body) if b[0].startswith("Final consumption expenditures of nonprofit"))
    tree = body[a:z]
    items = {}
    for i, (lab, ind, vals) in enumerate(tree):
        nxt = tree[i + 1][1] if i + 1 < len(tree) else -1
        if nxt <= ind and not lab.startswith("Less:"):
            items[f"{i}:{lab}"] = [v if isinstance(v, (int, float)) else None for v in vals]
    if not 180 <= len(items) <= 260:
        raise ValueError(f"BEA table 2.4.4U gave {len(items)} items; layout changed?")
    ix = pd.to_datetime([f"{m[:4]}-{m[5:]}-01" for m in months if m])
    p = pd.DataFrame({k: v[:len(ix)] for k, v in items.items()}, index=ix).astype(float)

    def share(chg):
        up = (chg > 0.03).astype(float).where(chg.notna())
        n = up.notna().sum(axis=1)
        return (up.sum(axis=1) / n * 100).where(n >= 150)
    s12 = share(p / p.shift(12) - 1)
    s6 = share((p / p.shift(6)) ** 2 - 1)
    return s12, s6, len(items)


def build(fred, get):
    """{key: pd.Series at native frequency}, {key: meta}. Never raises.

    A key that fails this run is taken from the published panel, so one bad
    download does not blank a chart (check_charts.py would then block the
    whole deploy). Such keys are printed and flagged `fallback` in meta.
    """
    out, meta, failed = {}, {}, []

    # One FRED call takes ~10 s (measured 2026-12-14); 29 in a row took 4 min.
    from concurrent.futures import ThreadPoolExecutor
    ids = [m[1] for m in MACRO] + list(SUPER_PARTS)

    def _one(sid):
        try:
            return sid, fred(sid)
        except Exception as e:
            return sid, e
    with ThreadPoolExecutor(max_workers=6) as ex:
        got = dict(ex.map(_one, ids))
    raw_fred = fred

    def fred(sid):
        r = got[sid] if sid in got else raw_fred(sid)
        if isinstance(r, Exception):
            raise r
        return r

    def note(key, label, unit, freq, group, source, url):
        meta[key] = {"group": group, "label": label, "unit": unit, "invert": False,
                     "src": "macro", "sparse": 1, "freq": freq,
                     "srckey": "fred" if "FRED" in source else "derived",
                     "source": source, "source_url": url}

    for key, sid, label, unit, how, freq, pub in MACRO:
        group = "Jobs" if unit in ("k", "mn", "pp") or key in JOB_PCT else "Inflation"
        note(key, label, unit, freq, group, f"{pub} via FRED", FRED_PAGE + sid)
        try:
            out[key] = _transform(fred(sid), how, freq).dropna()
        except Exception as e:
            failed.append(key); print(f"  macro {key} ({sid}) failed: {type(e).__name__}")

    note("SUPERCPI_YY", "Supercore CPI (core services ex rent, OER)", "%", "M", "Inflation",
         "BLS via FRED, weighted here by BLS relative importance",
         FRED_PAGE + "CUSR0000SASLE")
    try:
        out["SUPERCPI_YY"] = supercore_cpi([fred(x) for x in SUPER_PARTS]).dropna()
    except Exception as e:
        failed.append("SUPERCPI_YY"); print(f"  macro supercore CPI failed: {type(e).__name__}")

    for k, lab in (("BREADTH12", "Items up >3% on 12 months"),
                   ("BREADTH6", "Items up >3% on 6 months, annualized")):
        note(k, lab, "%", "M", "Inflation",
             "BEA table 2.4.4U, counted here", BEA_PAGE)
    try:
        s12, s6, n = pce_breadth(get)
        out["BREADTH12"], out["BREADTH6"] = s12.dropna(), s6.dropna()
        meta["BREADTH12"]["items"] = n
        print(f"  PCE breadth: {n} items, latest {s12.dropna().index[-1]:%Y-%m} "
              f"{s12.dropna().iloc[-1]:.0f}%")
    except Exception as e:
        failed += ["BREADTH12", "BREADTH6"]
        print(f"  PCE breadth failed: {type(e).__name__}: {e}")

    if failed:
        try:
            prev = json.loads(get(LIVE_PANEL))
            for k in failed:
                v = prev["series"].get(k)
                if not v:
                    continue
                pts = {pd.Timestamp(d): x for d, x in zip(prev["dates"], v) if x is not None}
                out[k] = pd.Series(pts).sort_index()
                meta[k]["fallback"] = 1
                print(f"  macro {k}: kept the published values")
        except Exception as e:
            print(f"  macro fallback failed: {type(e).__name__}")
    return out, meta


def place(index, s):
    """A native-frequency series on the daily panel's rows, without filling.

    A date on a weekend moves to the next business day (FRED dates a month to
    its 1st and a claims week to its Saturday), as the rest of the panel does.
    """
    s = s.dropna()
    s.index = pd.DatetimeIndex([d if d.weekday() < 5 else d + pd.offsets.BDay(1)
                                for d in s.index])
    s = s[~s.index.duplicated(keep="last")]
    s = s[(s.index >= index[0]) & (s.index <= index[-1])]
    return s.reindex(index)
