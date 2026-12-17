"""Pull everything the dashboard needs. Free sources only, no API keys.

    python3 market/fetch.py

Writes into market/data/:
    <id>.csv        raw daily history per series (durable, inspectable)
    panel.json      daily panel + futures strips + calendar, read by the page
    status.json     what worked, what failed, when

SSL note: this Mac's Python ships without a CA bundle, so HTTPS to FRED fails
with CERTIFICATE_VERIFY_FAILED unless certifi's bundle is passed explicitly.
That is done below — do not remove it.
"""
import json, csv, io, ssl, sys, time, urllib.request, urllib.parse, datetime as dt, warnings
from pathlib import Path
import certifi, numpy as np, pandas as pd

warnings.filterwarnings("ignore")
sys.path.insert(0, str(Path(__file__).resolve().parent))
from series import (SERIES, DERIVED, RETIRED, source_of, FF_MONTHS, BRENT_MONTHS,  # noqa: E402
                    ADB_BASE, ADB_ECONOMIES, ADB_NAMES, ADB_INDICATORS,
                    CFTC_URL, CFTC_CONTRACTS,
                    TV_CAL, TV_COUNTRIES, TV_NAMES, TV_UA, CAL_BACK,
                    MA_KEYS, CYCLICALS, DEFENSIVES, MIN_PTS)
import store  # noqa: E402
import macro  # noqa: E402

HERE = Path(__file__).resolve().parent
DATA = HERE / "data"; DATA.mkdir(exist_ok=True)
CTX = ssl.create_default_context(cafile=certifi.where())
UA = {"User-Agent": "Mozilla/5.0"}
START = "2015-01-01"


def get(url, headers=None, tries=4):
    """GET with backoff. FRED and the calendar feed both return 429 when a
    refresh fires dozens of requests at once — retrying politely is the fix,
    not giving up and shipping a half-empty panel."""
    import time
    delay = 1.5
    for attempt in range(tries):
        try:
            req = urllib.request.Request(url, headers=headers or {})
            return urllib.request.urlopen(req, timeout=60, context=CTX).read()
        except urllib.error.HTTPError as e:
            if e.code in (429, 503) and attempt < tries - 1:
                time.sleep(delay); delay *= 2; continue
            raise
        except Exception:
            if attempt < tries - 1:
                time.sleep(delay); delay *= 2; continue
            raise


def fred(sid):
    raw = get(f"https://fred.stlouisfed.org/graph/fredgraph.csv?id={sid}&cosd=1900-01-01").decode()
    idx, val = [], []
    for r in list(csv.reader(io.StringIO(raw)))[1:]:
        if len(r) > 1 and r[1] not in (".", ""):
            idx.append(r[0]); val.append(float(r[1]))
    return pd.Series(val, index=pd.to_datetime(idx)).sort_index()


def yahoo(tickers, start=START):
    import yfinance as yf
    d = yf.download(tickers, start=start, progress=False, auto_adjust=True, threads=True)
    return d["Close"] if "Close" in d else d


def main():
    ok, failed = {}, []
    ytk = [s[2] for s in SERIES if s[1] == "yf"]
    ff_tk = [f"ZQ{m}.CBT" for m, _ in FF_MONTHS]
    bz_tk = [f"BZ{m}.NYM" for m, _ in BRENT_MONTHS]
    # THE MASTER EXCEL FILE (store.py) holds every Yahoo series since 2015, so
    # a normal run asks Yahoo for the last 10 days only, and once a week for
    # everything. A ticker the master does not hold yet is always pulled in full.
    M = store.Master()
    full = M.full_due()
    ystart = START if full else store.since()
    every = ytk + ff_tk + bz_tk
    fresh = every if full else [t for t in every if not M.has(t)]
    known = [t for t in every if t not in fresh]
    print(f"Master: {'none yet' if not M.exists else f'{len(M.data)} dates x {len(M.data.columns)} series'}; "
          f"{'full re-download' if full else f'update since {ystart}'}")
    print(f"Yahoo: {len(ytk)} series + {len(ff_tk)} FF + {len(bz_tk)} Brent …")
    frames = []
    for tks, st in ((known, ystart), (fresh, START)):
        if not tks:
            continue
        try:
            frames.append(yahoo(tks, start=st))
        except Exception as e:
            print("  yahoo batch failed:", e)
    yc = pd.concat([f if isinstance(f, pd.DataFrame) else f.to_frame() for f in frames],
                   axis=1) if frames else pd.DataFrame()
    if len(yc.columns) == 1 and len(every) == 1:
        yc.columns = every

    for group, src, sid, label, unit, inv in SERIES:
        if src in ("mof", "ecb", "buba", "boe"):
            continue          # filled in below, straight from the issuer / ECB
        try:
            s = fred(sid) if src == "fred" else yc[sid].dropna()
            if src == "yf" and sid in known:
                if not len(s):
                    raise ValueError("no new points")   # dropped from the batch: retry alone
                s = store.prefer_new(M.col(sid), s)
            if len(s) < MIN_PTS.get(sid, 50):
                raise ValueError(f"{len(s)} pts")
            s.to_csv(DATA / f"{sid.replace('/','-').replace('^','_')}.csv", header=["value"])
            ok[sid] = s
        except Exception as e:
            # RETRY A YAHOO MISS ON ITS OWN BEFORE GIVING UP. The batch download
            # asks for ~70 tickers at once and Yahoo drops a handful at random
            # under load; on 2026-09-17 that silently emptied six charts across
            # three separate runs. A single-ticker retry recovers almost all of
            # them, and the CSV cache is the last resort so a chart never goes
            # blank for a transient network failure.
            recovered = False
            if src == "yf":
                try:
                    import yfinance as yf
                    h = yf.Ticker(sid).history(start=ystart if sid in known else START,
                                               auto_adjust=True)
                    s2 = h["Close"].dropna()
                    s2.index = s2.index.tz_localize(None)
                    if sid in known:
                        s2 = store.prefer_new(M.col(sid), s2)
                    if len(s2) >= MIN_PTS.get(sid, 50):
                        ok[sid] = s2
                        recovered = True
                        print(f"  retry OK {sid:<14}{label}")
                except Exception:
                    pass
            if not recovered:
                cache = DATA / f"{sid.replace('/','-').replace('^','_')}.csv"
                if cache.exists():
                    try:
                        c = pd.read_csv(cache, index_col=0, parse_dates=True)["value"].dropna()
                        if len(c) >= MIN_PTS.get(sid, 50):
                            ok[sid] = c
                            recovered = True
                            print(f"  cached   {sid:<14}{label} (source failed this run)")
                    except Exception:
                        pass
            if not recovered:
                failed.append((sid, label, f"{type(e).__name__}"))
                print(f"  FAIL {sid:<16}{label}")
    # ---- issuer-direct overrides. FRED re-publishes these with a lag; the
    # issuers themselves are next-day. Done AFTER the FRED loop so the issuer
    # value wins wherever both exist, and FRED's deeper history is still there
    # for the years the issuer feed does not cover.
    import sources
    try:
        ust = sources.treasury_par_yields(start_year=2015)
        for sid, rows in ust.items():
            ser = pd.Series({pd.Timestamp(d): v for d, v in rows}).sort_index()
            ok[sid] = ser.combine_first(ok[sid]) if sid in ok else ser
        newest = max(r[-1][0] for r in ust.values())
        print(f"  US Treasury (issuer): {len(ust)} tenors to {newest}")
    except Exception as e:
        print(f"  US Treasury failed, keeping FRED: {type(e).__name__}")

    try:
        tips = sources.treasury_par_yields(start_year=2015, real=True)
        for sid, rows in tips.items():
            ser = pd.Series({pd.Timestamp(d): v for d, v in rows}).sort_index()
            ok[sid] = ser.combine_first(ok[sid]) if sid in ok else ser
        newest = max(r[-1][0] for r in tips.values())
        print(f"  US TIPS (issuer): {len(tips)} tenors to {newest}")
    except Exception as e:
        print(f"  US TIPS failed, keeping FRED: {type(e).__name__}")

    try:
        jgb = sources.jgb_yields()
        for sid, rows in jgb.items():
            if len(rows) < 20:
                print(f"  JGB {sid}: only {len(rows)} points, skipped")
                continue
            ok[sid] = pd.Series({pd.Timestamp(d): v for d, v in rows}).sort_index()
        newest = max(r[-1][0] for r in jgb.values())
        print(f"  Japan MOF: {len(jgb)} tenors to {newest}")
    except Exception as e:
        print(f"  Japan MOF failed: {type(e).__name__}")

    # ---- Germany and UK 2-year yields, from the Bundesbank and the BoE
    try:
        de = sources.bund_yield(2)
        if len(de) < 50:
            raise ValueError(f"{len(de)} pts")
        ok["DE2Y"] = pd.Series({pd.Timestamp(d): v for d, v in de}).sort_index()
        print(f"  Bundesbank 2y: to {de[-1][0]}")
    except Exception as e:
        failed.append(("DE2Y", "Germany 2y", type(e).__name__))
        print(f"  Bundesbank 2y failed: {type(e).__name__}")
    try:
        # The BoE archive is ~39 MB, so it is read only when the master has no
        # UK history, on the weekly full pull, or when the master stops before
        # this month (the current-month file would leave a hole).
        old = M.col("GB2Y")
        month1 = pd.Timestamp(dt.date.today().replace(day=1))
        hist = full or old is None or not len(old) or old.index[-1] < month1 - pd.Timedelta(days=5)
        gb = sources.gilt_spot(2, history=hist)
        new = pd.Series({pd.Timestamp(d): v for d, v in gb}).sort_index()
        ok["GB2Y"] = new if hist else store.prefer_new(old, new)
        print(f"  BoE gilt 2y: to {gb[-1][0]}{' (with archive)' if hist else ''}")
    except Exception as e:
        failed.append(("GB2Y", "UK 2y", type(e).__name__))
        print(f"  BoE gilt 2y failed: {type(e).__name__}")

    # ---- FX the dashboard takes from the ECB reference rate instead of Yahoo
    ecb_ids = {s[2]: s[2].split("-")[0] for s in SERIES if s[1] == "ecb"}
    if ecb_ids:
        try:
            ecb_hist = sources.ecb_fx(start=START)
            for sid, ccy in ecb_ids.items():
                rows = ecb_hist.get(ccy, [])
                if len(rows) >= 50:
                    ok[sid] = pd.Series({pd.Timestamp(d): v for d, v in rows}).sort_index()
                else:
                    failed.append((sid, ccy, "ECB empty"))
            print(f"  ECB reference: {', '.join(ecb_ids.values())} to "
                  f"{max((r[-1][0] for r in ecb_hist.values()), default='?')}")
        except Exception as e:
            print(f"  ECB reference failed: {type(e).__name__}")

    print(f"  pulled {len(ok)}/{len(SERIES)}")

    # ---- lock this run into the master, check it, save it. A blocked check
    # stops the run: the master and the live dashboard keep their last good copy.
    labels = dict(M.labels)
    labels.update({s[2]: s[3] for s in SERIES})
    labels.update({f"ZQ{m}.CBT": f"Fed funds futures, {n}" for m, n in FF_MONTHS})
    labels.update({f"BZ{m}.NYM": f"Brent futures, {n}" for m, n in BRENT_MONTHS})
    units = {s[2]: s[4] for s in SERIES}
    srcs = {s[2]: source_of(s[2], s[1])[1] for s in SERIES}
    srcs.update({t: "Yahoo Finance" for t in ff_tk + bz_tk})
    contracts = {t: yc[t].dropna() for t in ff_tk + bz_tk if t in yc.columns}
    # Everything the master holds goes back into the panel, so a series whose
    # source failed this run still draws from its locked-in history.
    retired = [c for c in RETIRED if c in M.data.columns]
    if retired:
        print(f"  retiring from the master: {', '.join(sorted(retired))}")
    ok, contracts, frame, revs = store.lock_in(M, ok, contracts, labels, RETIRED)
    block, warn = store.validate(M, frame, ytk, RETIRED)
    check = store.save(M, frame, labels, units, srcs, full, block, warn, revs,
                       notes="; ".join(x for x in (
                           f"{len(failed)} series failed at source" if failed else "",
                           f"retired {', '.join(sorted(retired))}" if retired else "") if x))
    print(f"  master: {check['Result']}; {check['Dates']} dates, +{check['New dates']} new, "
          f"+{check['New values']} values, {check['Series revised']} series revised, "
          f"{check['Warnings']} warnings")
    for w in warn[:15]:
        print(f"    warn: {w}")
    if block:
        sys.exit("MASTER NOT SAVED — " + "; ".join(block))
    yc = pd.DataFrame(contracts)

    # The TRUE last published observation per series, captured BEFORE the panel
    # is resampled and forward-filled. Without this the panel cannot tell you
    # whether its final value was published or copied: FRED's Treasury curve
    # stops at Thursday and the fill paints an identical Friday on top of it,
    # which reads as a live print. Consumed by audit_data.py and the "as of"
    # stamp; nothing downstream depends on it being present.
    last_real = {}
    for sid, s_ in ok.items():
        s2 = s_.dropna()
        if len(s2):
            last_real[sid] = str(s2.index[-1])[:10]

    # ---- daily panel. ffill 5 business days so a line is not broken by a market
    # holiday in one country; monthly series get 45 days so CPI holds until the
    # next print rather than vanishing.
    panel = pd.DataFrame(ok).sort_index()
    panel = panel[panel.index >= START]
    # ROLL WEEKEND OBSERVATIONS FORWARD TO THE NEXT BUSINESS DAY. Yahoo returns a bar for the
    # Sunday-evening electronic reopen (CME trade date Monday), and
    # resample("B") bins Friday through Sunday into the bin LABELLED FRIDAY, so
    # .last() takes the Sunday print and Friday's actual close is lost.
    # Measured 2026-09-14 on the 06:32 run: Brent's Friday close of 104.61 was
    # replaced by 107.87 off a 2,674-lot Sunday bar, and the same happened to
    # WTI, gold, copper, every FX pair and bitcoin. It would recur every Monday.
    # The reopen is real information but it is not a close; morning_collect.py
    # shows it separately as a live quote.
    # Dropping them outright was the first fix and it deleted data: FRED dates a
    # monthly series to the 1st, and any month whose 1st falls on a weekend
    # vanished. Measured 2026-09-17 — August CPI is dated Saturday 1 August, so
    # the panel carried July's index in the August slot and CPI year-on-year read
    # 2.95% against a true 3.40%. Rolling forward keeps the observation and still
    # protects Friday: the real Monday row sorts after the rolled weekend row, so
    # the groupby below keeps Monday's close, and Friday's is never touched.
    roll = pd.DatetimeIndex([d if d.weekday() < 5 else d + pd.offsets.BDay(1)
                             for d in panel.index])
    panel.index = roll
    panel = panel.groupby(level=0).last()
    panel = panel.resample("B").last()
    # FRED reports most balance-sheet lines in $mn but ON RRP in $bn. Mixed on one
    # chart the RRP line read as a flat zero. Everything here becomes $bn.
    for c in store.MN_SERIES:
        if c in panel.columns:
            panel[c] = panel[c] / 1000.0

    slow = {"CPIAUCSL", "CPILFESL", "PCEPILFE", "WSHOTSL", "WSHOMCB", "WALCL",
            "WCICL", "WTREGEN", "WRBWFRBL", "GDP"}
    # EIA spot assessments are published 2-4 business days in arrears. Carrying
    # them forward drew a flat line that read as a live price but was stale, and
    # made the spot-vs-future comparison meaningless. Bridge holidays only.
    # Series published in arrears get one day of bridging at most, so a holiday
    # does not break the line but a genuine publication gap stays visible as a
    # gap. The EIA block that used to live here was removed from the registry
    # entirely on 2026-09-09; this stays as the policy for anything lagged.
    lagged = {"DCOILBRENTEU", "DCOILWTICO", "DHHNGSP", "DGASNYH", "DHOILNYH",
              "DGASUSGULF", "DJFUELUSGULF"}
    for c in panel.columns:
        panel[c] = panel[c].ffill(limit=130 if c in slow else (1 if c in lagged else 5))
    # ECB fixings publish ~23:00 SGT, so for most of the day the newest row has
    # no fix yet. Carrying yesterday's into it would draw a flat last step and a
    # 0.0% one-day move that read as live: bridge holidays, never the tail.
    for c in (s[2] for s in SERIES if s[1] == "ecb"):
        if c in panel.columns and c in ok:
            panel.loc[panel.index > ok[c].dropna().index.max(), c] = float("nan")
    panel = panel[panel.index <= pd.Timestamp.today().normalize()]


    # Which raw series each computed one is built from, so attribution can walk
    # back to a publisher.
    derived_legs = {k: (a, b) for _, k, _, _, a, b, _ in DERIVED}
    derived_legs["RESERVES-GDP"] = ("WRBWFRBL", "GDP")
    derived_legs["FWD10Y10Y"] = ("DGS20", "DGS10")
    derived_legs["BRENT-M1M2"] = ("BZ=F", "BZ=F")

    def _resolve_source(sid, src):
        if src != "derived":
            return source_of(sid, src)
        legs = derived_legs.get(sid)
        if not legs:
            return source_of(sid, src)
        names, urls = [], []
        for leg in legs:
            lsrc = meta.get(leg, {}).get("src", "derived")
            _, name, url = source_of(leg, lsrc)
            if name not in names:
                names.append(name); urls.append(url)
        return "derived", " and ".join(names), (urls[0] if len(urls) == 1 else "")

    # ---- derived
    def _derived_last(*legs):
        got = [last_real[l] for l in legs if l in last_real]
        return min(got) if got else None

    for group, key, label, unit, a, b, mode in DERIVED:
        if a in panel.columns and b in panel.columns:
            last_real[key] = _derived_last(a, b)
            if mode == "bp":    panel[key] = (panel[a] - panel[b]) * 100
            elif mode == "pct": panel[key] = (panel[a] - panel[b]) / panel[b] * 100
            elif mode == "crack": panel[key] = panel[a] * 42 - panel[b]
            elif mode == "ratio":
                # Rebased to 100 at the series start so the LEVEL is readable:
                # a raw price ratio of two ETFs is an arbitrary number that says
                # nothing, while a rebased one reads directly as relative
                # performance since the base date.
                r = panel[a] / panel[b]
                panel[key] = r / r.dropna().iloc[0] * 100
            elif mode == "yoy":
                # Year on year computed on the MONTHLY observations, then spread
                # back over the daily index. Doing it on the forward-filled daily
                # series lands on the wrong month — measured 2026-09-17, a
                # date-offset reindex gave 2.64% where the correct August-on-August
                # comparison is 2.95%. A monthly resample removes the ambiguity.
                m = panel[a].resample("ME").last()
                panel[key] = (m.pct_change(12) * 100).reindex(
                    panel.index, method="ffill")
            else:               panel[key] = panel[a] - panel[b]
    # Reserves as a share of nominal GDP. GDP is quarterly $bn, reserves are
    # weekly $mn, hence the /1000. This is the standard "are reserves ample"
    # denominator — a level of reserves means nothing without the economy's size.
    if {"WRBWFRBL", "GDP"} <= set(panel.columns):
        panel["RESERVES-GDP"] = panel["WRBWFRBL"] / panel["GDP"] * 100

    # 10y10y forward from the 10s and 20s: 2*y20 - y10
    if {"DGS10", "DGS20"} <= set(panel.columns):
        panel["FWD10Y10Y"] = 2 * panel["DGS20"] - panel["DGS10"]

    meta = {s[2]: {"group": s[0], "label": s[3], "unit": s[4], "invert": s[5], "src": s[1]}
            for s in SERIES}
    for group, key, label, unit, a, b, mode in DERIVED:
        if key in panel.columns:
            meta[key] = {"group": group, "label": label, "unit": unit, "invert": False, "src": "derived"}
    if "RESERVES-GDP" in panel.columns:
        last_real["RESERVES-GDP"] = _derived_last("WRBWFRBL", "GDP")
        meta["RESERVES-GDP"] = {"group": "Corridor", "label": "Bank reserves / nominal GDP",
                                "unit": "%", "invert": False, "src": "derived"}
    if "FWD10Y10Y" in panel.columns:
        last_real["FWD10Y10Y"] = _derived_last("DGS20", "DGS10")
        meta["FWD10Y10Y"] = {"group": "Curve", "label": "10y10y forward", "unit": "%",
                             "invert": False, "src": "derived"}

    # More forwards, the same way as 10y10y: the rate for t years starting in s
    # years is ((s+t)*y[s+t] - s*y[s]) / t, from Treasury par yields. That treats
    # par yields as zero-coupon yields, which is within a few bp for these tenors.
    # The traded benchmarks are SOFR swap forwards; those prices are not free.
    for key, label, (a, ta), (b, tb) in (
            ("FWD1Y1Y", "1y1y forward", ("DGS1", 1), ("DGS2", 2)),
            ("FWD2Y1Y", "2y1y forward", ("DGS2", 2), ("DGS3", 3)),
            ("FWD5Y5Y", "5y5y forward", ("DGS5", 5), ("DGS10", 10)),
            ("FWD20Y10Y", "20y10y forward", ("DGS20", 20), ("DGS30", 30))):
        if {a, b} <= set(panel.columns):
            panel[key] = (tb * panel[b] - ta * panel[a]) / (tb - ta)
            last_real[key] = _derived_last(a, b)
            derived_legs[key] = (a, b)
            meta[key] = {"group": "Curve", "label": label, "unit": "%",
                         "invert": False, "src": "derived"}

    # Butterflies, in bp: 2 x belly minus both wings. Positive means the belly
    # yields more than the wings (belly cheap); a rising fly is the belly
    # cheapening against the wings.
    for key, label, (w1, belly, w2) in (("FLY-2-5-10", "2s5s10s fly", ("DGS2", "DGS5", "DGS10")),
                                        ("FLY-2-10-30", "2s10s30s fly", ("DGS2", "DGS10", "DGS30")),
                                        ("FLY-5-10-30", "5s10s30s fly", ("DGS5", "DGS10", "DGS30"))):
        if {w1, belly, w2} <= set(panel.columns):
            panel[key] = (2 * panel[belly] - panel[w1] - panel[w2]) * 100
            derived_legs[key] = (w1, belly, w2)
            last_real[key] = _derived_last(w1, belly, w2)
            meta[key] = {"group": "Curve", "label": label, "unit": "bp",
                         "invert": False, "src": "derived"}

    # 3-2-1 crack vs Brent, $/bbl: (2 x RBOB + 1 x heating oil, each x42 gal)
    # / 3 minus Brent. The same Brent basis as the two single-product cracks.
    if {"RB=F", "HO=F", "BZ=F"} <= set(panel.columns):
        panel["CRACK-321"] = (2 * panel["RB=F"] * 42 + panel["HO=F"] * 42) / 3 - panel["BZ=F"]
        derived_legs["CRACK-321"] = ("RB=F", "HO=F", "BZ=F")
        last_real["CRACK-321"] = _derived_last("RB=F", "HO=F", "BZ=F")
        meta["CRACK-321"] = {"group": "Products", "label": "3-2-1 crack (vs Brent)",
                             "unit": "$/bbl", "invert": False, "src": "derived"}

    # 50- and 200-day moving averages, computed on each series' own trading days
    # (ok[], before the panel's holiday forward-fill, which would count a
    # closed-market day as a session), then placed on the panel's calendar and
    # bridged over holidays like any daily line. The page finds the crosses.
    for k in MA_KEYS:
        if k not in ok or k not in panel.columns:
            continue
        s = ok[k].dropna()
        s.index = pd.DatetimeIndex(s.index).tz_localize(None) if getattr(s.index, "tz", None) else s.index
        for n in (50, 200):
            key = f"{k}-MA{n}"
            panel[key] = s.rolling(n).mean().reindex(panel.index).ffill(limit=5)
            derived_legs[key] = (k, k)
            last_real[key] = last_real.get(k)
            meta[key] = {"group": meta[k]["group"], "label": f"{n}-day average",
                         "unit": meta[k]["unit"], "invert": False, "src": "derived"}

    # Hikes (or cuts) priced by the end of next year: the December fed funds
    # contract's implied rate minus today's EFFR, in bp. Uses the LAST December
    # in the strip. The Fed's 2027 calendar (checked 2026-12-17) has no December
    # meeting, so the December contract is the rate after the year's final
    # decision held all month; re-check that when the strip rolls to 2028.
    zs = [c for c, _ in FF_MONTHS if c[0] == "Z" and f"ZQ{c}.CBT" in yc.columns]
    if zs and "EFFR" in panel.columns:
        zc = zs[-1]
        z = (100 - yc[f"ZQ{zc}.CBT"].dropna())
        z.index = pd.DatetimeIndex(z.index).tz_localize(None) if getattr(z.index, "tz", None) else z.index
        z = z[z.index.dayofweek < 5]
        panel["FF-YEAREND"] = ((z.reindex(panel.index) - panel["EFFR"]) * 100).round(1)
        derived_legs["FF-YEAREND"] = ("EFFR",)
        last_real["FF-YEAREND"] = str(z.index[-1])[:10] if len(z) else None
        meta["FF-YEAREND"] = {"group": "Fed path", "unit": "bp", "invert": False, "src": "derived",
                              "label": f"Priced by end-20{zc[1:]} (Dec-{zc[1:]} minus EFFR)",
                              "contract": zc}

    # Cyclicals vs defensives: each side the geometric mean of its sector ETFs,
    # rebased to their common first day, one divided by the other.
    legs = CYCLICALS + DEFENSIVES
    if set(legs) <= set(panel.columns):
        r = panel[legs].dropna()
        if len(r):
            side = lambda cols: np.exp(np.log(r[cols] / r[cols].iloc[0]).mean(axis=1))
            panel["CYC-DEF"] = (side(CYCLICALS) / side(DEFENSIVES) * 100).reindex(panel.index)
            derived_legs["CYC-DEF"] = tuple(legs)
            last_real["CYC-DEF"] = _derived_last(*legs)
            meta["CYC-DEF"] = {"group": "Equity leadership", "label": "Cyclicals ÷ Defensives",
                               "unit": "idx", "invert": False, "src": "derived"}

    # Credit spreads in basis points for the charts. The % originals stay as they
    # are: the overnight note reads BAMLH0A0HYM2 in %.
    for k, label in (("BAMLC0A0CM", "US IG"), ("BAMLC0A4CBBB", "BBB"),
                     ("BAMLH0A1HYBB", "BB"), ("BAMLH0A0HYM2", "US HY"),
                     ("BAMLH0A3HYC", "CCC & lower")):
        if k in panel.columns:
            panel[k + "-BP"] = panel[k] * 100
            derived_legs[k + "-BP"] = (k, k)
            last_real[k + "-BP"] = last_real.get(k)
            meta[k + "-BP"] = {"group": "Credit", "label": label, "unit": "bp",
                               "invert": False, "src": "derived"}

    # 30-year mortgage rate minus the 10-year Treasury, in bp. Freddie Mac's rate
    # is a weekly survey (Thursdays), so the spread sits only on release days and
    # is never forward-filled: the page draws it as weekly dots joined by a line.
    try:
        mort = fred("MORTGAGE30US")
        mort = mort[mort.index >= START]
        mort.index = pd.DatetimeIndex([d if d.weekday() < 5 else d + pd.offsets.BDay(1)
                                       for d in mort.index])
        if "DGS10" in panel.columns and len(mort):
            spread = (mort - panel["DGS10"].reindex(mort.index)) * 100
            panel["MORT-10Y"] = spread.dropna().reindex(panel.index)
            meta["MORTGAGE30US"] = {"src": "fred"}        # so the source resolves
            derived_legs["MORT-10Y"] = ("MORTGAGE30US", "DGS10")
            last_real["MORT-10Y"] = str(mort.index[-1])[:10]
            meta["MORT-10Y"] = {"group": "Credit", "label": "30y mortgage minus 10y Treasury",
                                "unit": "bp", "invert": False, "src": "derived",
                                "sparse": True, "freq": "WD"}
    except Exception as e:
        print(f"  FAIL MORTGAGE30US  mortgage spread ({type(e).__name__})")

    panel = panel.dropna(axis=1, how="all")

    # ---- Fed funds futures strip -> implied average EFFR per contract month
    strip = []
    for code, name in FF_MONTHS:
        t = f"ZQ{code}.CBT"
        if t in yc.columns:
            s = yc[t].dropna()
            if len(s):
                strip.append({"code": code, "month": name,
                              "price": round(float(s.iloc[-1]), 4),
                              "implied": round(100 - float(s.iloc[-1]), 4),
                              "hist": [[d.strftime("%Y-%m-%d"), round(100 - float(v), 4)]
                                       for d, v in s.tail(260).items()]})
    # ---- The same December contract every 15 minutes over the last week, so the
    # page can show the within-day swings a daily close hides. Yahoo's bars,
    # in steps of half a basis point; up to 3 hours old on the published site.
    ffintra = {}
    zs = [c for c, _ in FF_MONTHS if c[0] == "Z"]
    if zs:
        try:
            import yfinance as yf
            h = yf.Ticker(f"ZQ{zs[-1]}.CBT").history(period="7d", interval="15m")["Close"].dropna()
            if len(h) >= 20:
                ffintra = {"code": zs[-1],
                           "bars": [[t.tz_convert("UTC").strftime("%Y-%m-%dT%H:%MZ"), round(100 - float(v), 4)]
                                    for t, v in h.items()]}
                print(f"  FF intraday Z{zs[-1][1:]}: {len(h)} bars to {h.index[-1]}")
        except Exception as e:
            print(f"  FF intraday failed: {type(e).__name__}")

    # ---- Brent futures curve
    curve = []
    for code, name in BRENT_MONTHS:
        t = f"BZ{code}.NYM"
        if t in yc.columns:
            s = yc[t].dropna()
            if len(s):
                curve.append({"code": code, "month": name, "price": round(float(s.iloc[-1]), 3)})
    # The spread uses the first two contracts that still trade, taken from the
    # curve just built. It used to take the first two entries of BRENT_MONTHS,
    # and once November expired that column was empty, so the chart promised a
    # line and drew none (found 2026-10-15). The label names the two months,
    # because a fixed pair is a calendar spread, not a rolling front spread.
    if len(curve) >= 2:
        m1 = f"BZ{curve[0]['code']}.NYM"; m2 = f"BZ{curve[1]['code']}.NYM"
        panel["BRENT-M1M2"] = (yc[m1] - yc[m2]).reindex(panel.index).ffill(limit=5)
        last_real["BRENT-M1M2"] = last_real.get("BZ=F")
        meta["BRENT-M1M2"] = {"group": "Crude",
                              "label": f"Brent {curve[0]['month']} minus {curve[1]['month']}",
                              "unit": "$/bbl", "invert": False, "src": "derived"}


    # A SERIES THAT WAS HERE YESTERDAY AND IS GONE TODAY IS A FETCH FAILURE,
    # NOT A REMOVAL. A transient Yahoo failure once dropped HO=F entirely,
    # emptying the Product prices chart and breaking the distillate crack, while
    # the run still reported "pulled 106/100" and exited 0.
    # THIS MUST RUN AFTER THE DERIVED SERIES ARE BUILT. Placed before them it
    # reported all 11 as lost on every single run, which is how a useful warning
    # becomes noise you learn to scroll past.
    prev_panel = DATA / "panel.json"
    if prev_panel.exists():
        try:
            old_cols = set(json.loads(prev_panel.read_text())["series"])
            lost = sorted(old_cols - set(panel.columns))
            if lost:
                print(f"  !! SERIES LOST SINCE THE LAST PULL ({len(lost)}): "
                      f"{', '.join(lost)}")
                print("     These were present before and are absent now. Re-run "
                      "fetch.py; if they stay missing, the source has changed.")
        except Exception as e:
            print(f"  (could not compare against the previous panel: {type(e).__name__})")
    # ---- economic calendar (current week only; the next-week feed is gone)
    # ---- economic calendar: TradingView, forward-looking and Asia-capable
    def tv(frm, to):
        q = (f"{TV_CAL}?from={frm}T00:00:00.000Z&to={to}T00:00:00.000Z"
             f"&countries={','.join(TV_COUNTRIES)}")
        raw = get(q, {"User-Agent": TV_UA, "Origin": "https://www.tradingview.com"})
        return json.loads(raw).get("result", [])

    today = dt.date.today()
    cal, cal_cache = [], DATA / "calendar_cache.json"
    # The window opens 7 days BEFORE today, not at today. A release that printed
    # earlier this week has an actual, and a calendar that drops it the moment it
    # happens shows a forecast with nothing to check it against — which is what
    # "the calendar still shows items that have happened without the values"
    # looked like. The page splits the window at now; fetch just has to carry it.
    try:
        cal = tv((today - dt.timedelta(days=CAL_BACK)).isoformat(),
                 (today + dt.timedelta(days=28)).isoformat())
        cal.sort(key=lambda e: e.get("date", ""))
        cal_cache.write_text(json.dumps(cal))
        done = sum(1 for e in cal if e.get("actual") is not None)
        print(f"  calendar: {len(cal)} events over {CAL_BACK}+28 days "
              f"({done} already printed with actuals)")
    except Exception as e:
        if cal_cache.exists():
            cal = json.loads(cal_cache.read_text())
            print(f"  calendar {type(e).__name__} — cached copy ({len(cal)} events)")
        else:
            print("  calendar failed:", type(e).__name__)

    # ---- history for those events, from the same endpoint so the series behind
    # an event is always the event itself. The API caps a response at 2000 rows,
    # hence the two-month windows.
    evhist, hist_cache = {}, DATA / "evhist_cache.json"
    try:
        buckets = {}
        cur = today - dt.timedelta(days=730)
        while cur < today:
            nxt = min(today, cur + dt.timedelta(days=60))
            for e in tv(cur.isoformat(), nxt.isoformat()):
                if e.get("actual") is None:
                    continue
                key = f"{e['country']}|{e['title']}"
                buckets.setdefault(key, []).append(
                    [e["date"][:10], float(e["actual"]),
                     None if e.get("forecast") is None else float(e["forecast"])])
            cur = nxt
            time.sleep(0.4)
        for k, v in buckets.items():
            if len(v) >= 4:
                # Sort on the DATE only. A bare v.sort() compares whole rows, so two
                # prints sharing a date and an actual fall through to comparing
                # forecasts — and None vs float raises TypeError, which silently sent
                # the whole event history to its cached copy.
                v.sort(key=lambda r: r[0])
                evhist[k] = {"unit": "", "pts": v[-36:]}
        # carry the unit label through from the forward calendar where we have it
        for e in cal:
            try:
                k = f"{e['country']}|{e['title']}"
                if k in evhist and e.get("unit"):
                    evhist[k]["unit"] = str(e["unit"])
            except Exception:
                continue
        hist_cache.write_text(json.dumps(evhist))
        print(f"  event history: {len(evhist)} series with 4+ prints")
    except Exception as e:
        if hist_cache.exists():
            evhist = json.loads(hist_cache.read_text())
            print(f"  event history {type(e).__name__} — cached ({len(evhist)})")
        else:
            print("  event history failed:", type(e).__name__)

    # ---- AsianBondsOnline: the Asia rates data FRED does not carry
    adb = {}
    years = ",".join(str(y) for y in range(2015, dt.date.today().year + 1))
    for code, name, unit in ADB_INDICATORS:
        try:
            url = (f"{ADB_BASE}?code={code}&economies={','.join(ADB_ECONOMIES)}&years={years}")
            txt = get(url, UA).decode("utf-8", "ignore")
            rows = [l.split(",") for l in txt.splitlines()
                    if l[:2] in ADB_ECONOMIES and l.count(",") >= 2]
            byec = {}
            for r in rows:
                try:
                    byec.setdefault(r[0], []).append([r[1], round(float(r[2]), 3)])
                except ValueError:
                    pass
            for e in byec:
                byec[e].sort()
            adb[code] = {"name": name, "unit": unit,
                         "economies": {ADB_NAMES.get(e, e): v for e, v in byec.items()}}
            print(f"  ADB {code}: {len(byec)} economies, "
                  f"{sum(len(v) for v in byec.values())} points")
        except Exception as e:
            print(f"  ADB {code} failed: {type(e).__name__}")

    # ---- Government debt, % of GDP, from the IMF World Economic Outlook.
    # Annual, so it lives outside the daily panel; a failed pull keeps the
    # last good copy.
    debt_cache = DATA / "imf_debt.json"
    try:
        debt = sources.imf_debt()
        debt_cache.write_text(json.dumps(debt))
        print(f"  IMF debt: {len(debt['countries'])} economies, edition {debt['edition']}")
    except Exception as e:
        debt = json.loads(debt_cache.read_text()) if debt_cache.exists() else {}
        print(f"  IMF debt failed ({type(e).__name__}){', kept last copy' if debt else ''}")

    # ---- CFTC positioning (weekly, Tuesday snapshot released Friday)
    cftc = {}
    for contract, label in CFTC_CONTRACTS:
        try:
            q = (f"{CFTC_URL}?contract_market_name={urllib.parse.quote(contract)}"
                 f"&$order=report_date_as_yyyy_mm_dd%20DESC&$limit=520"
                 f"&$select=report_date_as_yyyy_mm_dd,lev_money_positions_long,"
                 f"lev_money_positions_short,asset_mgr_positions_long,asset_mgr_positions_short")
            recs = json.loads(get(q, UA))
            pts = []
            for r in recs:
                try:
                    lev = int(r["lev_money_positions_long"]) - int(r["lev_money_positions_short"])
                    am = int(r["asset_mgr_positions_long"]) - int(r["asset_mgr_positions_short"])
                    pts.append([r["report_date_as_yyyy_mm_dd"][:10], lev, am])
                except (KeyError, ValueError, TypeError):
                    pass
            pts.sort()
            cftc[label] = pts
            print(f"  CFTC {label}: {len(pts)} weeks")
        except Exception as e:
            print(f"  CFTC {label} failed: {type(e).__name__}")

    # ---- monthly and weekly releases (macro.py): one value on the row of the
    # month or week it describes, never forward-filled
    print("Macro releases …")
    mser, mmeta = macro.build(fred, get)
    for key, s_ in mser.items():
        panel[key] = macro.place(panel.index, s_)
        meta[key] = mmeta[key]
        s2 = s_.dropna()
        last_real[key] = str(s2.index[-1])[:10] if len(s2) else None

    out = {
        "dates": [d.strftime("%Y-%m-%d") for d in panel.index],
        "series": {c: [None if pd.isna(v) else round(float(v), 4) for v in panel[c]]
                   for c in panel.columns},
        # A derived series is exactly as fresh as the oldest leg it is built
        # from; without this it has no publication date and the staleness
        # checker falls back to "the value repeated", which flags a spread
        # between two 2dp yields that legitimately printed the same twice.
        # Every series carries its publisher and a link, so the page can print
        # attribution under each chart instead of the reader having to ask.
        # Derived series resolve to their LEGS: a chart made only of spreads
        # would otherwise say "Computed here" and name no publisher at all,
        # which is exactly the question the source line exists to answer.
        "meta": {c: dict(meta[c], last_real=last_real.get(c),
                         **({} if "source" in meta[c] else
                            dict(zip(("srckey", "source", "source_url"),
                                     _resolve_source(c, meta[c].get("src", "derived"))))))
                 for c in panel.columns if c in meta},
        "ffstrip": strip, "ffintra": ffintra, "brentcurve": curve, "calendar": cal, "evhist": evhist,
        # how far back the calendar window reaches, so the page can say so
        # instead of repeating the number as a literal
        "cal_back": CAL_BACK,
        "adb": adb, "cftc": cftc, "debt": debt,
        "refreshed": dt.datetime.now().strftime("%Y-%m-%d %H:%M"),
        # `refreshed` is LOCAL wall-clock, for a human to read. Anything that
        # compares the pull moment against an event timestamp needs an absolute
        # one: parsing local time as UTC puts the split 8 hours out in Singapore,
        # which mis-sorts every release near the boundary.
        "refreshed_utc": dt.datetime.now(dt.timezone.utc)
                           .strftime("%Y-%m-%dT%H:%M:%SZ"),
    }
    (DATA / "panel.json").write_text(json.dumps(out, separators=(",", ":")))
    (DATA / "status.json").write_text(json.dumps(
        {"refreshed": out["refreshed"], "pulled": len(ok), "attempted": len(SERIES),
         "failed": [{"id": f[0], "label": f[1]} for f in failed],
         "ffstrip": len(strip), "brentcurve": len(curve),
         "calendar_events": len(cal), "event_history": len(evhist),
         "adb": {k: len(v["economies"]) for k, v in adb.items()},
         "cftc": {k: len(v) for k, v in cftc.items()}}, indent=1))

    mb = (DATA / "panel.json").stat().st_size / 1e6
    print(f"panel: {panel.shape[0]} days x {panel.shape[1]} series ({mb:.2f} MB)")
    print(f"range: {out['dates'][0]} -> {out['dates'][-1]}")
    print(f"FF strip: {len(strip)}  Brent curve: {len(curve)}  "
          f"calendar: {len(cal)}  event history: {len(evhist)}")
    if failed: print("FAILED:", ", ".join(f[0] for f in failed))


if __name__ == "__main__":
    main()
