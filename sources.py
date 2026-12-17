"""Primary daily sources that beat FRED on timeliness.

FRED is a re-publisher. For the series below it carries the same numbers as the
official issuer but several days later, which on a Monday morning means the
dashboard shows last Thursday. Each fetcher here goes to the issuer instead.

Every endpoint was pulled and inspected on 2026-09-09; the freshness claims are
measured, not quoted. `./run.sh audit_data.py --lag` re-measures freshness (the
old verify_sources.py is in git history) — a vendor changing its schedule is
exactly the failure this project keeps hitting.

    treasury_par_yields()   US CMT curve, 1Mo-30Yr, from Treasury itself
    jgb_yields()            Japan JGB curve, 1Y-40Y, from MOF
    ecb_fx()                ECB euro reference rates, from the ECB's own file
"""
import csv, io, json, ssl, urllib.request, datetime as dt
import certifi

CTX = ssl.create_default_context(cafile=certifi.where())
UA = {"User-Agent": ("Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
                     "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/128.0 Safari/537.36")}


def _get(url, tries=3, timeout=60):
    import time
    delay = 2.0
    for a in range(tries):
        try:
            req = urllib.request.Request(url, headers=UA)
            return urllib.request.urlopen(req, timeout=timeout, context=CTX).read()
        except Exception:
            if a == tries - 1:
                raise
            time.sleep(delay); delay *= 1.8


# ---------------------------------------------------------------- US Treasury
# The issuer of the CMT curve. FRED's DGS* series ARE these numbers, but on
# 2026-09-09 Treasury had 09-08 while FRED's newest was 09-04. Same values where
# they overlap (2y 4.34 on 09-03 from both), five days apart in freshness.
TREASURY_CSV = ("https://home.treasury.gov/resource-center/data-chart-center/"
                "interest-rates/daily-treasury-rates.csv/{year}/all"
                "?type={kind}&field_tdr_date_value={year}&page&_format=csv")

# The same endpoint serves the TIPS curve under a different type. FRED's DFII*
# series were measured 5 days behind on 2026-09-09 while this had the 8th.
REAL_COLS = {"5 YR": "DFII5", "7 YR": "DFII7", "10 YR": "DFII10",
             "20 YR": "DFII20", "30 YR": "DFII30"}

# Treasury's column headings -> the FRED ids the rest of the project already
# uses, so nothing downstream has to learn new names.
TREASURY_COLS = {
    "1 Mo": "DGS1MO", "2 Mo": "DGS2MO", "3 Mo": "DGS3MO", "6 Mo": "DGS6MO",
    "1 Yr": "DGS1", "2 Yr": "DGS2", "3 Yr": "DGS3", "5 Yr": "DGS5",
    "7 Yr": "DGS7", "10 Yr": "DGS10", "20 Yr": "DGS20", "30 Yr": "DGS30",
}


def _cache_path(name):
    d = __import__("pathlib").Path(__file__).resolve().parent / "data"
    d.mkdir(exist_ok=True)
    return d / name


def treasury_par_yields(start_year=2015, end_year=None, real=False, cache=True):
    """{series_id: [(date, yield_pct)]} for the US par curve.

    One request per calendar year. Treasury publishes at about 15:30 ET, so the
    current day appears the same evening and there is never more than one
    business day of lag. `real=True` returns the TIPS curve instead.
    """
    end_year = end_year or dt.date.today().year
    cols = REAL_COLS if real else TREASURY_COLS
    kind = "daily_treasury_real_yield_curve" if real else "daily_treasury_yield_curve"
    out = {v: [] for v in cols.values()}

    # One request per year, and closed years never change. Re-pulling a decade on
    # every refresh was 24 requests and minutes of wall clock, which is most of
    # why the Refresh button felt broken. Cache the closed years, always re-pull
    # the current one.
    cf = _cache_path(f"treasury_{'real' if real else 'nominal'}_cache.json")
    cached = {}
    if cache and cf.exists():
        try:
            raw = json.loads(cf.read_text())
            cached = {sid: [(dt.date.fromisoformat(d), v) for d, v in rows]
                      for sid, rows in raw.items()}
        except Exception:
            cached = {}
    have_years = {d.year for rows in cached.values() for d, _ in rows}
    for sid, rows in cached.items():
        if sid in out:
            out[sid].extend(r for r in rows if r[0].year != end_year)

    for year in range(start_year, end_year + 1):
        if cache and year in have_years and year != end_year:
            continue
        try:
            raw = _get(TREASURY_CSV.format(year=year, kind=kind)).decode("utf-8", "ignore")
        except Exception as e:
            print(f"  treasury {year} failed: {type(e).__name__}")
            continue
        rows = list(csv.reader(io.StringIO(raw)))
        if len(rows) < 2:
            continue
        head = {h.strip(): i for i, h in enumerate(rows[0])}
        for r in rows[1:]:
            if not r or not r[0].strip():
                continue
            try:
                d = dt.datetime.strptime(r[0].strip(), "%m/%d/%Y").date()
            except ValueError:
                continue
            for col, sid in cols.items():
                i = head.get(col)
                if i is None or i >= len(r):
                    continue
                v = r[i].strip()
                if not v or v in ("N/A", "-"):
                    continue
                try:
                    out[sid].append((d, float(v)))
                except ValueError:
                    pass
    for sid in out:
        seen, rows = set(), []
        for d, v in sorted(out[sid]):
            if d not in seen:
                seen.add(d); rows.append((d, v))
        out[sid] = rows
    result = {k: v for k, v in out.items() if v}
    if cache and result:
        try:
            cf.write_text(json.dumps(
                {sid: [[d.isoformat(), v] for d, v in rows] for sid, rows in result.items()},
                separators=(",", ":")))
        except Exception as e:
            print(f"  treasury cache write failed: {type(e).__name__}")
    return result


# ---------------------------------------------------------------------- Japan
# MOF publishes the JGB curve daily. This is a genuine capability the project
# did not have: real Asia yield LEVELS, free. The current-year file carries the
# running year; historical years have their own files.
JGB_CUR = "https://www.mof.go.jp/english/policy/jgbs/reference/interest_rate/jgbcme.csv"
JGB_YEAR = ("https://www.mof.go.jp/english/policy/jgbs/reference/interest_rate/"
            "historical/jgbcme_all.csv")
JGB_TENORS = ["1Y", "2Y", "5Y", "10Y", "20Y", "30Y", "40Y"]


def _parse_jgb(raw):
    rows = [l for l in raw.splitlines() if l.strip()]
    head_i = next((i for i, l in enumerate(rows) if l.split(",")[0].strip() == "Date"), None)
    if head_i is None:
        return {}
    head = [h.strip() for h in rows[head_i].split(",")]
    idx = {t: head.index(t) for t in JGB_TENORS if t in head}
    out = {f"JGB{t}": [] for t in idx}
    for line in rows[head_i + 1:]:
        parts = [p.strip() for p in line.split(",")]
        try:
            d = dt.datetime.strptime(parts[0], "%Y/%m/%d").date()
        except (ValueError, IndexError):
            continue
        for t, i in idx.items():
            if i < len(parts) and parts[i] not in ("", "-"):
                try:
                    out[f"JGB{t}"].append((d, float(parts[i])))
                except ValueError:
                    pass
    return out


def jgb_yields(history=True):
    """{JGB10Y: [(date, yield_pct)], ...} — Japan's par curve from the issuer."""
    merged = {}
    if history:
        try:
            merged = _parse_jgb(_get(JGB_YEAR, timeout=90).decode("utf-8", "ignore"))
        except Exception as e:
            print(f"  JGB history failed: {type(e).__name__} — current year only")
    try:
        cur = _parse_jgb(_get(JGB_CUR).decode("utf-8", "ignore"))
        for k, v in cur.items():
            merged.setdefault(k, []).extend(v)
    except Exception as e:
        print(f"  JGB current failed: {type(e).__name__}")
    for k in merged:
        seen, rows = set(), []
        for d, v in sorted(merged[k]):
            if d not in seen:
                seen.add(d); rows.append((d, v))
        merged[k] = rows
    return {k: v for k, v in merged.items() if v}


# ------------------------------------------------------------------------ ECB
# Every Asian currency on the page comes from the ECB's euro reference rates,
# read from the ECB's own full-history file (keyless, ~650 KB, since 1999).
# Per the ECB (checked 2026-12-08): rates come from a concertation between
# European central banks at about 14:10 CET and are published at about 16:00
# CET on every TARGET working day; "for information purposes only". One fixed
# moment for every currency, unlike Yahoo's daily FX bars, whose "close"
# matched no fixed time of day (measured 2026-12-08). Quoted per euro; per
# dollar is X/EUR divided by USD/EUR from the same fixing. No TWD, no CNH.
ECB_HIST = "https://www.ecb.europa.eu/stats/eurofxref/eurofxref-hist.zip"


def ecb_fx(start=None):
    """{ccy: [(date, units per USD)]} from the ECB's history file, from `start`.
    EUR is included (euros per dollar)."""
    import zipfile
    try:
        z = zipfile.ZipFile(io.BytesIO(_get(ECB_HIST)))
        text = z.read(z.namelist()[0]).decode("utf-8")
    except Exception as e:
        print(f"  ECB FX failed: {type(e).__name__}")
        return {}
    first = dt.date.fromisoformat(str(start)) if start else dt.date.min
    out = {}
    for row in csv.DictReader(io.StringIO(text)):
        d = dt.date.fromisoformat(row["Date"])
        try:
            usd = float(row["USD"])                 # dollars per euro
        except (KeyError, ValueError):
            continue
        if d < first:
            continue
        out.setdefault("EUR", []).append((d, 1 / usd))
        for c, v in row.items():
            if not c or c in ("Date", "USD"):
                continue
            try:
                v = float(v) / usd
            except (TypeError, ValueError):
                continue                            # "N/A": not quoted that day
            out.setdefault(c.strip(), []).append((d, v))
    for c in out:
        out[c].sort()
    return out


# ---------------------------------------------------------------- Germany 2y
# Bund yield from the Bundesbank's own daily yield curve (Svensson-fitted
# yield at exactly 2.0 years' residual maturity on listed Federal securities).
# Keyless, full history in one small CSV. Checked 2026-12-17: the 16 Dec value
# was there on the morning of the 17th (SGT), so next-day like Treasury.
BUBA = ("https://api.statistiken.bundesbank.de/rest/data/BBSIS/"
        "D.I.ZST.ZI.EUR.S1311.B.A604.R{t:02d}XX.R.A.A._Z._Z.A?format=csv&lang=en"
        "&startPeriod={start}")


def bund_yield(tenor=2, start="2015-01-01"):
    """[(date, yield %)] for the German Federal curve at `tenor` years."""
    out = []
    for line in _get(BUBA.format(t=tenor, start=start)).decode("utf-8-sig").splitlines():
        p = line.split(",")
        if len(p) < 2 or len(p[0]) != 10 or p[0][4] != "-":
            continue
        try:
            out.append((dt.date.fromisoformat(p[0]), float(p[1])))
        except ValueError:
            continue                                # "." = no value that day
    return out


# ---------------------------------------------------------------- UK gilt 2y
# The Bank of England's fitted nominal spot (zero-coupon) curve, read at 2.0
# years. Two files: the current month (~0.3 MB, refreshed each business day,
# checked 2026-12-17 holding 15 Dec) and an archive since 1979 (~39 MB) that
# only needs pulling when the master holds no history or has a gap before
# this month. The BoE has no keyless daily 2y series in its database (IADB
# carries 5y and 10y zero-coupon only), so the curve files are the route.
BOE_LATEST = ("https://www.bankofengland.co.uk/-/media/boe/files/statistics/"
              "yield-curves/latest-yield-curve-data.zip")
BOE_ARCHIVE = ("https://www.bankofengland.co.uk/-/media/boe/files/statistics/"
               "yield-curves/glcnominalddata.zip")


def _boe_sheet(xlsx_bytes, tenor):
    import pandas as pd
    d = pd.read_excel(io.BytesIO(xlsx_bytes), sheet_name="4. spot curve", header=None)
    col = [i for i, v in d.iloc[3].items() if v == tenor][0]
    rows = d.iloc[5:, [0, col]].dropna()
    return [(pd.Timestamp(r[0]).date(), float(r[1])) for r in rows.itertuples(index=False)]


def gilt_spot(tenor=2, history=False, start="2015-01-01"):
    """[(date, yield %)] on the BoE nominal spot curve at `tenor` years.
    history=True also reads the archive (2005 onwards)."""
    import zipfile
    first = dt.date.fromisoformat(start)
    rows = {}
    if history:
        z = zipfile.ZipFile(io.BytesIO(_get(BOE_ARCHIVE, timeout=180)))
        for n in z.namelist():
            yrs = n.rsplit("_", 1)[-1]
            if yrs[:4].isdigit() and int(yrs[:4]) < 2005:
                continue
            rows.update(_boe_sheet(z.read(n), tenor))
    z = zipfile.ZipFile(io.BytesIO(_get(BOE_LATEST)))
    rows.update(_boe_sheet(z.read("GLC Nominal daily data current month.xlsx"), tenor))
    return sorted((d, v) for d, v in rows.items() if d >= first)


# ---------------------------------------------------------------- IMF debt
# General government gross debt, % of GDP, from the IMF World Economic Outlook
# through the IMF's keyless SDMX API (checked 2026-12-17: October 2026 edition,
# history to 2025 and projections to 2031). One definition for every country,
# which national sources do not give. Years after a country's latest actual are
# IMF estimates or projections; the page draws them dashed.
IMF_WEO = ("https://api.imf.org/external/sdmx/2.1/data/IMF.RES,WEO/"
           "{c}.GGXWDG_NGDP.A?startPeriod={start}")
DEBT_COUNTRIES = [("USA", "United States"), ("JPN", "Japan"), ("GBR", "United Kingdom"),
                  ("G163", "Euro area"), ("DEU", "Germany"), ("FRA", "France"),
                  ("ITA", "Italy"), ("ESP", "Spain"), ("GRC", "Greece"), ("CHN", "China")]


def imf_debt(start=2000):
    """{"edition": date, "countries": {name: {"values": [[year, %], ...],
    "actual_to": year}}}"""
    import re
    codes = "+".join(c for c, _ in DEBT_COUNTRIES)
    xml = _get(IMF_WEO.format(c=codes, start=start), timeout=90).decode("utf-8")
    names = dict(DEBT_COUNTRIES)
    actual = {re.search(r'COUNTRY="(\w+)"', g).group(1): int(re.search(r'LATEST_ACTUAL_ANNUAL_DATA="(\d{4})"', g).group(1))
              for g in re.findall(r"<Group [^>]*COUNTRY=[^>]*>", xml)
              if "LATEST_ACTUAL_ANNUAL_DATA" in g}
    out = {}
    for attrs, body in re.findall(r"<Series ([^>]*)>(.*?)</Series>", xml, re.S):
        c = re.search(r'COUNTRY="(\w+)"', attrs).group(1)
        vals = []
        for o in re.findall(r"<Obs [^>]*>", body):
            y = re.search(r'TIME_PERIOD="(\d{4})"', o)
            v = re.search(r'OBS_VALUE="([-\d.eE]+)"', o)
            if y and v:
                vals.append([int(y.group(1)), round(float(v.group(1)), 1)])
        if c in names and len(vals) >= 10:
            out[names[c]] = {"values": sorted(vals), "actual_to": actual.get(c)}
    if len(out) < 5:
        raise ValueError(f"only {len(out)} economies")
    ed = re.search(r'PUBLICATION_DATE="(\d{4}-\d{2}-\d{2})', xml)
    order = [n for _, n in DEBT_COUNTRIES if n in out]
    return {"edition": ed.group(1) if ed else None,
            "countries": {n: out[n] for n in order}}
