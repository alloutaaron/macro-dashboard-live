"""Registry of every tracked series: where it comes from and how to read it.

`invert` matters for FX. FRED and Yahoo quote most Asian crosses as LOCAL PER
USD, so the printed number FALLS when the currency strengthens. Inverting makes
every FX line read the same way: up means the currency gained on the dollar.

Sources, all free and keyless:
  fred  https://fred.stlouisfed.org/graph/fredgraph.csv?id=<id>
  yf    Yahoo Finance via yfinance
"""

# Where every number on the page comes from, with a link. The dashboard renders
# this under each chart, so a reader never has to guess which feed a line is on.
#
# `src` in SERIES below is the FETCH route. It is not always the publisher: the
# Treasury curve keeps its FRED-style ids (DGS2, DFII10) because a hundred charts
# reference them, but the values come from Treasury directly. ISSUER_UST below
# records that, and source_of() resolves the two.
SOURCES = {
 "ust":   ("U.S. Treasury",
           "https://home.treasury.gov/resource-center/data-chart-center/interest-rates/",
           "Daily par yield curve (CMT) and real yield curve, published ~15:30 ET."),
 "mof":   ("Japan Ministry of Finance",
           "https://www.mof.go.jp/english/policy/jgbs/reference/interest_rate/",
           "JGB interest rates, daily, 1Y to 40Y."),
 "fred":  ("FRED, St. Louis Fed",
           "https://fred.stlouisfed.org/series/",
           "Re-publishes the Fed's H.4.1 and H.15 releases."),
 "yf":    ("Yahoo Finance",
           "https://finance.yahoo.com/quote/",
           "Exchange closes and continuous quotes."),
 "ecb":   ("European Central Bank, euro reference rates",
           "https://www.ecb.europa.eu/stats/policy_and_exchange_rates/euro_reference_exchange_rates/html/index.en.html",
           "Daily snapshot at ~14:10 Frankfurt (21:10 SGT), published ~16:00 CET; converted to per USD."),
 "buba":  ("Deutsche Bundesbank",
           "https://www.bundesbank.de/en/statistics/money-and-capital-markets/interest-rates-and-yields/term-structure-of-interest-rates-615042",
           "Daily yield curve on listed Federal securities (Svensson fit), next-day."),
 "boe":   ("Bank of England",
           "https://www.bankofengland.co.uk/statistics/yield-curves",
           "Fitted nominal gilt spot curve, daily, published the next business day or two."),
 "imf":   ("IMF World Economic Outlook",
           "https://www.imf.org/en/Publications/WEO",
           "General government gross debt, % of GDP, annual; twice-yearly editions with projections."),
 "adb":   ("AsianBondsOnline (Asian Development Bank)",
           "https://asianbondsonline.adb.org/",
           "Asia local-currency benchmark yield spreads, previous trading day's bid."),
 "cftc":  ("CFTC Commitments of Traders",
           "https://publicreporting.cftc.gov/",
           "Weekly: Tuesday positions, released Friday."),
 "tv":    ("TradingView economic calendar",
           "https://www.tradingview.com/economic-calendar/",
           "Forward-looking calendar with forecast, previous and actual."),
 "derived": ("Computed here",
           "", "A spread or ratio built from the series named in the chart."),
}

# Ids that keep a FRED name but are pulled from Treasury itself.
ISSUER_UST = {"DGS1", "DGS2", "DGS3", "DGS5", "DGS7", "DGS10", "DGS20", "DGS30",
              "DGS1MO", "DGS2MO", "DGS3MO", "DGS6MO",
              "DFII5", "DFII7", "DFII10", "DFII20", "DFII30"}


def source_of(sid, src):
    """(key, name, url) for one series id."""
    if src == "mof":
        key = "mof"
    elif sid in ISSUER_UST:
        key = "ust"
    elif src in SOURCES:
        key = src
    else:
        key = "derived"
    name, base, _ = SOURCES[key]
    if key == "fred":
        return key, name, base + sid
    if key == "yf":
        return key, name, base + sid
    return key, name, base


# (group, source, id, label, unit, invert)
SERIES = [
 # ---------- Fed corridor and policy
 # 5y5y forward inflation — what the market expects inflation to average over
 # five years starting five years out. The cleanest read on whether a long-end
 # selloff is an inflation story or something else. Verified 2026-09-17 at 2.31.
 ("Inflation","fred","T5YIFR","5y5y forward inflation","%",False),
 # US average retail gasoline, weekly. The pump price is where a crude shock
 # becomes political. Verified 2026-09-17 at $4.319.
 ("Products","fred","GASREGW","US pump gasoline (regular)","$/gal",False),
 ("Corridor","fred","EFFR","EFFR","%",False),
 ("Corridor","fred","SOFR","SOFR","%",False),
 ("Corridor","fred","IORB","IORB","%",False),
 # IOER is IORB under its old name: it ends 28 Jul 2021, IORB starts the next
 # day at the same level. Joined, they give SOFR minus IORB from SOFR's first
 # print (3 Apr 2018) for the seasonal chart. Discontinued, so check_panel.py
 # reports it STALE; that is expected.
 ("Corridor","fred","IOER","IOER (IORB before 29 Jul 2021)","%",False),
 ("Corridor","fred","RRPONTSYAWARD","ON RRP award rate","%",False),
 ("Corridor","fred","DPCREDIT","Discount window / SRF","%",False),
 ("Corridor","fred","DFEDTARU","Target range upper","%",False),
 ("Corridor","fred","DFEDTARL","Target range lower","%",False),
 ("Corridor","fred","OBFR","Overnight bank funding","%",False),
 ("Corridor","fred","SOFR99","SOFR 99th pctile","%",False),

 # ---------- Fed balance sheet
 ("Balance sheet","fred","WSHOTSL","Treasury securities held","$mn",False),
 ("Balance sheet","fred","WSHOMCB","MBS held","$mn",False),
 ("Balance sheet","fred","WALCL","Total assets","$mn",False),
 # WCICL, not WCURCIR. FRED carries both a week-AVERAGE and a Wednesday-LEVEL
 # version of each H.4.1 line, and the average one was what we had. Checked
 # against Bloomberg FARWCUR over 260 weeks on 2026-09-09: WCURCIR was off by a
 # systematic -1.04bn, WCICL matched to a mean of -0.003bn (corr 0.999997).
 ("Balance sheet","fred","WCICL","Currency in circulation","$mn",False),
 ("Balance sheet","fred","WTREGEN","Treasury General Account","$mn",False),
 # Same story, and it mattered far more here: reserve balances swing hard around
 # quarter-ends, so a week average and a Wednesday level can differ by 300bn+.
 # WRBWFRBL matched Bloomberg FARWBFRB EXACTLY over 260 weeks — mean diff 0.000,
 # max 0.00, corr 1.000000.
 ("Balance sheet","fred","WRBWFRBL","Bank reserves","$mn",False),
 ("Balance sheet","fred","RRPONTSYD","ON RRP outstanding","$bn",False),

 # ---------- Treasury curve
 ("Curve","fred","DGS1","UST 1y","%",False),
 ("Curve","fred","DGS2","UST 2y","%",False),
 ("Curve","fred","DGS5","UST 5y","%",False),
 ("Curve","fred","DGS7","UST 7y","%",False),
 ("Curve","fred","DGS10","UST 10y","%",False),
 ("Curve","fred","DGS20","UST 20y","%",False),
 ("Curve","fred","DGS30","UST 30y","%",False),
 ("Curve","fred","DGS3MO","UST 3m","%",False),
 ("Curve","fred","T10Y2Y","2s10s","%",False),

 # ---------- Japan government curve, straight from MOF's daily CSV.
 # Real Asia yield LEVELS, free and next-day. ADB gives only the 2s10s spread;
 # this gives the curve it is drawn from, and cross-checks ADB's Japan number.
 ("Japan curve","mof","JGB2Y","JGB 2y","%",False),
 ("Japan curve","mof","JGB5Y","JGB 5y","%",False),
 ("Japan curve","mof","JGB10Y","JGB 10y","%",False),
 ("Japan curve","mof","JGB20Y","JGB 20y","%",False),
 ("Japan curve","mof","JGB30Y","JGB 30y","%",False),

 # ---------- Yield decomposition
 # Sourced from Treasury's own real-yield curve, not FRED's DFII* republication
 # (measured 5 days behind on 2026-09-09 against the issuer's 1 day).
 ("Decomposition","fred","DFII5","TIPS real 5y","%",False),
 ("Decomposition","fred","DFII7","TIPS real 7y","%",False),
 ("Decomposition","fred","DFII10","TIPS real 10y","%",False),
 ("Decomposition","fred","DFII20","TIPS real 20y","%",False),
 ("Decomposition","fred","DFII30","TIPS real 30y","%",False),
 ("Decomposition","fred","T10YIE","10y breakeven","%",False),
 # T5YIFR and THREEFYTP10 removed 2026-09-09: measured 5 and 10 days stale
 # respectively, both beyond the one-day rule.

 # ---------- Dollar
 # DTWEXBGS and DTWEXAFEGS removed 2026-09-09: same weekly H.10 release as the
 # DEX* block, so they were up to 10 days stale. DXY is same-day and covers the
 # same question.
 ("Dollar","yf","DX-Y.NYB","DXY","idx",False),

 # ---------- Asia FX  (inverted: up = currency stronger)
 # All from the ECB's euro reference rates (see sources.ecb_fx): one publisher,
 # one fixing at ~14:10 CET (21:10 SGT in winter), published ~16:00 CET each
 # working day, so the latest point is the previous fix until ~23:00 SGT.
 # Replaced Yahoo on 2026-12-08: Yahoo's daily FX "close" matched no fixed time
 # of day, and its IDR=X printed false 3-4% moves (30 since 2015, 4 in Nov-Dec
 # 2026). FRED's H.10 (DEX*) is a weekly release, 10 days stale when measured.
 # TWD dropped (the ECB does not publish it; Aaron does not need it).
 # AUD: the Asia-Pacific commodity currency, shown on the page as AUD/USD.
 ("Asia FX","ecb","JPY-ECB","JPY","per USD",True),
 ("Asia FX","ecb","KRW-ECB","KRW","per USD",True),
 ("Asia FX","ecb","SGD-ECB","SGD","per USD",True),
 ("Asia FX","ecb","CNY-ECB","CNY onshore","per USD",True),
 # HKD trades in a 7.75-7.85 band against the dollar; where it sits in the
 # band is a read on Hong Kong dollar liquidity.
 ("Asia FX","ecb","HKD-ECB","HKD","per USD",True),
 ("Asia FX","ecb","INR-ECB","INR","per USD",True),
 ("Asia FX","ecb","IDR-ECB","IDR","per USD",True),
 ("Asia FX","ecb","THB-ECB","THB","per USD",True),
 ("Asia FX","ecb","MYR-ECB","MYR","per USD",True),
 ("Asia FX","ecb","PHP-ECB","PHP","per USD",True),
 ("Asia FX","ecb","AUD-ECB","AUD","per USD",True),
 # CME USD/CNH future via Yahoo: the one non-ECB FX line (the ECB has no CNH).
 ("Asia FX","yf","CNH=F","CNH offshore","per USD",True),

 # ---------- Currencies against 2-year rate differentials (added 2026-12-17)
 # The 2-year yield is the market's read of where the central bank takes rates
 # over the next two years, which is what moves a currency; Robin Brooks plots
 # it this way. Each leg comes from its issuer: Germany stands in for the euro
 # (the Bund is the euro area's benchmark), UK from the BoE's fitted spot curve.
 # EUR and GBP are stored per USD like the Asia block and drawn as EUR/USD and
 # GBP/USD (raw:false inverts them on the page).
 ("FX vs rates","buba","DE2Y","Germany 2y","%",False),
 ("FX vs rates","boe","GB2Y","UK 2y","%",False),
 ("FX vs rates","ecb","EUR-ECB","EUR/USD","per USD",True),
 ("FX vs rates","ecb","GBP-ECB","GBP/USD","per USD",True),

 # ---------- Crude
 # The EIA spot assessments (DCOILBRENTEU, DCOILWTICO) were removed 2026-09-09:
 # published T+2 to T+4, so they can never satisfy a one-day freshness rule, and
 # a lagged assessment plotted beside a live future invites reading a stale
 # basis as a real one. The futures are same-day.
 ("Crude","yf","BZ=F","Brent front future","$/bbl",False),
 ("Crude","yf","CL=F","WTI front future","$/bbl",False),

 # ---------- Refined products (the crack legs)
 # EIA product assessments removed 2026-09-09 for the same reason as crude spot.
 # The crack spreads are built from the futures legs, which are same-day.
 ("Products","yf","RB=F","RBOB gasoline future","$/gal",False),
 ("Products","yf","HO=F","Heating oil future","$/gal",False),

 # ---------- Gas
 ("Gas","yf","NG=F","Nat gas (Henry Hub)","$/mmbtu",False),

 # ---------- Base metals
 ("Base metals","yf","HG=F","Copper","$/lb",False),
 ("Base metals","yf","ALI=F","Aluminium","$/t",False),
 # CME zinc (ZNC=F) removed: it is thinly traded, so settles repeat for days and
 # the line renders as a staircase. LME publishes the liquid zinc price but
 # licenses it, so there is no free feed. DBB is the liquid basket stand-in.
 ("Base metals","yf","DBB","Base metals basket (DBB)","$",False),

 # ---------- Bulks
 ("Bulks","yf","TIO=F","Iron ore 62% Fe (SGX TSI)","$/t",False),
 ("Bulks","yf","HRC=F","US hot-rolled coil steel","$/t",False),

 # ---------- Precious and risk assets
 ("Precious & risk","yf","GC=F","Gold","$/oz",False),
 ("Precious & risk","yf","SI=F","Silver","$/oz",False),
 ("Precious & risk","yf","PL=F","Platinum","$/oz",False),
 ("Precious & risk","yf","PA=F","Palladium","$/oz",False),
 ("Precious & risk","yf","BTC-USD","Bitcoin","$",False),
 ("Precious & risk","yf","^GSPC","S&P 500","idx",False),
 ("Precious & risk","yf","^VIX","VIX","idx",False),

 # Volatility beyond equities. MOVE is implied vol on Treasury options and in
 # a rates-led cycle it moves before equity vol does; VVIX is vol-of-vol, which
 # tells you whether a VIX spike is real or a levered-ETF unwind.
 # Verified free on Yahoo 2026-09-17: MOVE 80.73, VVIX 95.41.
 ("Precious & risk","yf","^MOVE","MOVE (bond volatility)","idx",False),
 ("Precious & risk","yf","^VVIX","VVIX (vol of vol)","idx",False),
 # Equal-weight S&P. The gap to the cap-weighted index IS the "broadening out"
 # trade, and it is invisible from ^GSPC alone. Verified 2026-09-17 at 212.28.
 ("Precious & risk","yf","RSP","S&P 500 equal weight","$",False),

 # ---------- the full sector strip. XLE, XLI and XLU sit elsewhere already.
 ("Sectors","yf","XLF","Financials","$",False),
 ("Sectors","yf","XLK","Technology","$",False),
 ("Sectors","yf","XLV","Health care","$",False),
 ("Sectors","yf","XLY","Consumer discretionary","$",False),
 ("Sectors","yf","XLB","Materials","$",False),
 ("Sectors","yf","XLP","Consumer staples","$",False),
 ("Sectors","yf","XLRE","Real estate","$",False),
 ("Sectors","yf","XLC","Communication services","$",False),

 # ---------- US equity indices, each on its own chart with its 50- and 200-day
 # averages (fetch.py), plus one rebased comparison. ^GSPC sits in Precious & risk.
 # Checked on Yahoo 2026-12-16: ^NDX from 1985, ^DJI from 1992.
 ("US equities","yf","^NDX","Nasdaq 100","idx",False),
 ("US equities","yf","^DJI","Dow Jones Industrial","idx",False),

 # ---------- What is leading the market. ETFs, compared as ratios in DERIVED.
 # MAGS is Roundhill's Magnificent Seven ETF (from Apr 2023); XMAG is Defiance's
 # Large Cap ex-Mag 7 (the 500 largest US stocks minus the seven, from Oct 2024),
 # the closest free match to "S&P 493". Names checked on Yahoo 2026-12-16.
 ("Equity leadership","yf","MAGS","Magnificent 7 (MAGS)","$",False),
 ("Equity leadership","yf","XMAG","S&P ex-Mag 7 (XMAG)","$",False),
 ("Equity leadership","yf","XOP","Oil & gas producers (XOP)","$",False),
 ("Equity leadership","yf","^BKX","KBW Bank Index","idx",False),
 ("Equity leadership","yf","KRE","Regional banks (KRE)","$",False),

 # ---------- Single names. An exception to "ETFs, not single stocks": these are
 # watched as names (Aaron, 2026-12-16), not as a sector rotation. ANT listed
 # 19 Nov 2026, so it is exempt from the 50-point minimum (MIN_PTS below).
 ("Single names","yf","ANT","Anthropic (ANT)","$",False),
 ("Single names","yf","NVDA","Nvidia","$",False),
 ("Single names","yf","ORCL","Oracle","$",False),

 # ---------- Asia equities
 ("Asia equities","yf","^KS11","KOSPI","idx",False),
 ("Asia equities","yf","^TWII","TAIEX","idx",False),
 ("Asia equities","yf","^N225","Nikkei 225","idx",False),
 ("Asia equities","yf","^STI","Straits Times","idx",False),
 ("Asia equities","yf","^HSI","Hang Seng","idx",False),
 ("Asia equities","yf","^NSEI","Nifty 50","idx",False),
 ("Asia equities","yf","^JKSE","Jakarta Composite","idx",False),
 ("Asia equities","yf","ASHR","CSI 300 (ETF)","$",False),

 # ---------- AI complex. ETFs, not single names: one stock's idiosyncratic
 # move is not a sector rotation, and Micron at +900% flattened everything else.
 ("AI complex","yf","SMH","Semis cap-weighted (SMH)","$",False),
 ("AI complex","yf","XSD","Semis equal-weight (XSD)","$",False),
 ("AI complex","yf","SOXX","Semis (SOXX)","$",False),
 ("AI complex","yf","AIQ","AI & big data (AIQ)","$",False),
 ("AI complex","yf","THNQ","AI pure-play (THNQ)","$",False),
 ("AI complex","yf","IGV","Software / SaaS (IGV)","$",False),
 ("AI complex","yf","WCLD","Cloud software (WCLD)","$",False),
 ("AI complex","yf","SKYY","Cloud computing (SKYY)","$",False),
 ("AI complex","yf","DTCR","Datacentre & digital infra (DTCR)","$",False),
 ("AI complex","yf","SRVR","Datacentre REITs (SRVR)","$",False),
 ("AI complex","yf","GRID","Grid & electrification (GRID)","$",False),
 ("AI complex","yf","XLU","Utilities (XLU)","$",False),
 ("AI complex","yf","VPU","Utilities (VPU)","$",False),
 ("AI complex","yf","NLR","Nuclear & uranium (NLR)","$",False),
 ("AI complex","yf","URA","Uranium miners (URA)","$",False),
 ("AI complex","yf","XLE","Energy (XLE)","$",False),
 ("AI complex","yf","PAVE","US infrastructure (PAVE)","$",False),
 ("AI complex","yf","QQQ","Nasdaq 100","$",False),
 ("AI complex","yf","IWM","Russell 2000","$",False),
 ("AI complex","yf","XLI","Industrials","$",False),

 # ---------- Inflation
 ("Inflation","fred","CPIAUCSL","US CPI","idx",False),
 ("Inflation","fred","CPILFESL","US core CPI","idx",False),
 ("Inflation","fred","PCEPILFE","US core PCE","idx",False),

 # ---------- Credit
 ("Balance sheet","fred","GDP","Nominal GDP","$bn",False),
 ("Credit","fred","BAMLH0A0HYM2","US HY OAS","%",False),
 # The rest of the ICE BofA spread ladder. ICE lets FRED publish only a rolling
 # three years (all start 2023-12-18 as of 2026-12-16); the master keeps what it
 # has seen, so history grows from here. Kept in % like HY OAS, which the
 # overnight note reads; fetch.py adds -BP copies in basis points for the charts.
 ("Credit","fred","BAMLC0A0CM","US IG OAS","%",False),
 ("Credit","fred","BAMLC0A4CBBB","US BBB OAS","%",False),
 ("Credit","fred","BAMLH0A1HYBB","US BB OAS","%",False),
 ("Credit","fred","BAMLH0A3HYC","US CCC & lower OAS","%",False),
 # Short-term funding: 3m AA financial commercial paper against the 3m bill.
 ("Credit","fred","DCPF3M","3m AA financial CP","%",False),
 ("Credit","fred","DTB3","3m T-bill (secondary market)","%",False),
 ("Credit","yf","EMB","EM USD sovereign","$",False),
 ("Credit","yf","EMLC","EM local-ccy debt","$",False),
]

# Spreads computed after the pull. None of these is downloadable as one series.
# (group, key, label, unit, a, b, mode)  mode: "diff" | "bp" | "pct"
DERIVED = [
 # Rate differentials, signed so that up = the currency on the chart's other
 # axis should be rising: Germany/UK minus US against EUR/USD and GBP/USD, and
 # US minus Japan against USD/JPY.
 ("FX vs rates","DE2Y-DGS2","Germany minus US 2y","bp","DE2Y","DGS2","bp"),
 ("FX vs rates","GB2Y-DGS2","UK minus US 2y","bp","GB2Y","DGS2","bp"),
 ("FX vs rates","DGS2-JGB2Y","US minus Japan 2y","bp","DGS2","JGB2Y","bp"),
 ("Corridor","SOFR-EFFR","SOFR minus EFFR","bp","SOFR","EFFR","bp"),
 ("Corridor","SOFR-IORB","SOFR minus IORB","bp","SOFR","IORB","bp"),
 # 2s30s is the spread the curve commentary leads with; 2s10s alone cannot
 # separate a front-end move from a long-end one.
 # Cap-weighted tech against the equal-weighted S&P, rebased. This is the
 # narrowness of the market in one line — rising means the index is being
 # carried by its largest names, falling means the average stock is leading.
 # It has been the dominant equity fact since mid-September and was not
 # chartable before, because it only exists as a relationship.
 ("Equity breadth","QQQ-RSP","Nasdaq 100 vs equal-weight S&P (rebased)","idx","QQQ","RSP","ratio"),
 # One line per question: rising = the first leg is beating the second.
 ("Equity leadership","MAGS-XMAG","Mag 7 ÷ S&P ex-Mag 7","idx","MAGS","XMAG","ratio"),
 ("Equity leadership","XLE-SPX","Energy (XLE) ÷ S&P 500","idx","XLE","^GSPC","ratio"),
 ("Equity leadership","XOP-SPX","Oil & gas producers (XOP) ÷ S&P 500","idx","XOP","^GSPC","ratio"),
 ("Equity leadership","BKX-SPX","KBW Banks ÷ S&P 500","idx","^BKX","^GSPC","ratio"),
 ("Equity leadership","KRE-SPX","Regional banks (KRE) ÷ S&P 500","idx","KRE","^GSPC","ratio"),
 ("AI complex","AIQ-RSP","AI ETF ÷ equal-weight S&P","idx","AIQ","RSP","ratio"),
 ("AI complex","SMH-QQQ","Semis ÷ Nasdaq 100","idx","SMH","QQQ","ratio"),
 ("AI complex","XSD-SMH","Equal-weight ÷ cap-weight semis","idx","XSD","SMH","ratio"),
 ("AI complex","IGV-SMH","Software ÷ semis","idx","IGV","SMH","ratio"),
 ("AI complex","DTCR-QQQ","Datacentre infra ÷ Nasdaq 100","idx","DTCR","QQQ","ratio"),
 ("AI complex","GRID-SPX","Grid ÷ S&P 500","idx","GRID","^GSPC","ratio"),
 ("AI complex","NLR-XLU","Nuclear ÷ utilities","idx","NLR","XLU","ratio"),
 ("Credit","CP-BILL","3m CP minus 3m T-bill","bp","DCPF3M","DTB3","bp"),
 ("Curve","DGS30-DGS2","2s30s","%","DGS30","DGS2","diff"),
 ("Curve","DGS30-DGS5","5s30s","%","DGS30","DGS5","diff"),
 # CPI as a RATE so it can sit beside the policy rate; the panel holds
 # CPIAUCSL as an index, which is unreadable next to a percentage.
 ("Inflation","CPI-YOY","US CPI year-on-year","%","CPIAUCSL","CPIAUCSL","yoy"),
 ("Curve","DGS10-DGS3MO","3m10y","%","DGS10","DGS3MO","diff"),
 ("Japan curve","JGB10-JGB2","JGB 2s10s","%","JGB10Y","JGB2Y","diff"),
 ("Crude","BRENT-WTI","Brent minus WTI (front futures)","$/bbl","BZ=F","CL=F","diff"),
 ("Products","CRACK-GASO","Gasoline crack (RBOB x42 - Brent)","$/bbl","RB=F","BZ=F","crack"),
 ("Products","CRACK-DIST","Distillate crack (HO x42 - Brent)","$/bbl","HO=F","BZ=F","crack"),
 # The 3-2-1 crack (three barrels of crude into two of gasoline and one of
 # distillate) has three legs, so it is built in fetch.py, not here.
]

# 50- and 200-day moving averages, built in fetch.py as "<id>-MA50" and
# "<id>-MA200" from each series' OWN trading days (the panel's forward-filled
# holidays would otherwise count as sessions). The page marks where they cross.
MA_KEYS = ["^GSPC", "^NDX", "^DJI", "DGS2", "DGS10", "NVDA", "ORCL"]

# Cyclicals vs defensives, built in fetch.py as "CYC-DEF": the equal-weighted
# (geometric mean) rebased sector ETFs of each side, divided. Sectors proposed
# and accepted 2026-12-16; checked that day against Goldman's basket on ZeroHedge:
# the direction of moves agreed (correlation 0.89), this one swings less.
CYCLICALS = ["XLY", "XLI", "XLB", "XLF", "XLE"]
DEFENSIVES = ["XLP", "XLU", "XLV"]

# Fewest points a pull may return before it counts as a failure. 50 catches a
# truncated download; a new listing legitimately has fewer.
MIN_PTS = {"ANT": 5}

# Futures contract months, generated from today's date so they roll forward on
# their own. They used to be typed in by hand and went stale: by 2026-12 three
# fed funds and three Brent months had expired and failed every pull.
import datetime as _dt
_CODES, _NAMES = "FGHJKMNQUVXZ", "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split()


def _months(first, count):
    t = _dt.date.today(); out = []
    for k in range(first, first + count):
        y, m = t.year + (t.month - 1 + k) // 12, (t.month - 1 + k) % 12
        out.append((f"{_CODES[m]}{y % 100:02d}", f"{_NAMES[m]} {y}"))
    return out


# Fed funds futures (ZQ): this month and the next 13, enough to price every FOMC
# meeting a year ahead, plus the month after the last as an anchor. A ZQ
# contract trades until the end of its own month.
FF_MONTHS = _months(0, 14)

# Brent futures (BZ): a month's contract expires at the end of the month two
# before it, so the front contract is two months out. Nine consecutive months
# give the term structure and the M1-M2 spread.
BRENT_MONTHS = _months(2, 9)

# Economic-calendar events mapped to the FRED series holding their history, so a
# click on an event can show how that print has actually trended.
# Economic calendar: TradingView's public endpoint. Forward-looking, carries
# forecast / previous / actual, and covers Asia — which ForexFactory's free feed
# does not. Historical actuals come from the SAME endpoint keyed by event title,
# so an event can never be charted against the wrong series (an earlier version
# wired "ISM Manufacturing PMI" to manufacturing employment via FRED).
TV_CAL = "https://economic-calendar.tradingview.com/events"
TV_COUNTRIES = ["US","EU","GB","JP","CN","KR","SG","IN","ID","TH","MY","PH","AU","NZ"]
TV_NAMES = {"US":"United States","EU":"Euro area","GB":"United Kingdom","JP":"Japan",
            "CN":"China","KR":"Korea","SG":"Singapore","IN":"India","ID":"Indonesia",
            "TH":"Thailand","MY":"Malaysia","PH":"Philippines","AU":"Australia",
            "NZ":"New Zealand"}
# How many days of ALREADY-PRINTED releases the calendar carries alongside the
# forward window. Seven covers the trading week, so on a Friday the page can show
# Monday's actual against the consensus it beat or missed.
CAL_BACK = 7
TV_UA = ("Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 "
         "(KHTML, like Gecko) Chrome/128.0 Safari/537.36")

# AsianBondsOnline (ADB). Free CSV, Bloomberg-sourced, daily back to 2006.
# Validated 2026-09-05 against FRED T10Y2Y on the US series: mean difference
# -0.78bp over 167 days in 2026, max 5bp. Accurate enough to plot.
ADB_BASE = "https://asianbondsonline.adb.org/downloads/standard_download_csv.php"
# "US" was dropped: by 2026-12-07 ADB answered 400 "Invalid download
# parameters" to any request including it, which emptied the whole section.
ADB_ECONOMIES = ["CN","HK","ID","JP","KR","MY","PH","SG","TH","VN"]
ADB_NAMES = {"US":"United States","CN":"China","HK":"Hong Kong","ID":"Indonesia","JP":"Japan",
             "KR":"Korea","MY":"Malaysia","PH":"Philippines","SG":"Singapore","TH":"Thailand",
             "VN":"Viet Nam"}
ADB_INDICATORS = [("Int_rate_spread_2yrvs10yr","2s10s","bp"),
                  ("Yld_volatility","10y yield volatility","")]

# CFTC Commitments of Traders, official Socrata API, free and keyless.
# Weekly, released Friday for the prior Tuesday.
CFTC_URL = "https://publicreporting.cftc.gov/resource/gpe5-46if.json"
CFTC_CONTRACTS = [("USD INDEX","USD index"),("EURO FX","EUR"),("JAPANESE YEN","JPY"),
                  ("BRITISH POUND","GBP"),("AUSTRALIAN DOLLAR","AUD"),
                  ("CHINESE RENMINBI-HK (CNH)","CNH")]


# Columns deliberately removed from the master Excel file. Without this list the
# store keeps every column forever and its checks block a run that drops one.
RETIRED = {
    # Yahoo Asia FX, replaced by ECB reference rates on 2026-12-08
    "JPY=X", "KRW=X", "TWD=X", "SGD=X", "CNY=X", "HKD=X", "INR=X", "IDR=X",
    "THB=X", "MYR=X", "PHP=X",
}
