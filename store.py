"""The master Excel file: every raw series the dashboard draws, from 2015 on,
only ever added to. fetch.py is its only writer.

    data/macro-data.xlsx            the master (GitHub keeps it in the "data" Release)
    data/macro-data-previous.xlsx   the one before, as an undo

Each run pulls the last OVERLAP_DAYS of Yahoo data and adds it. Dates already
in the file are overwritten only by the source's own newer value; a value the
source no longer returns is kept, so the history is locked in. Once every
FULL_EVERY_DAYS (or with FULL=1) Yahoo is pulled in full and compared, because
adjusted ETF prices are rewritten after every dividend.

Nothing is saved unless the checks in `validate` pass.

Sheets: About, Data (dates down, series across: row 1 ids, row 2 names),
Series, Checks (one row per run), Revisions (past values a source changed).
"""
import os, shutil, datetime as dt
from pathlib import Path
import pandas as pd

HERE = Path(__file__).resolve().parent
DATA = HERE / "data"
MASTER = DATA / "macro-data.xlsx"
PREV = DATA / "macro-data-previous.xlsx"
FIRST = pd.Timestamp("2015-01-01")
OVERLAP_DAYS = 10
FULL_EVERY_DAYS = 7
SETTLING_DAYS = 3        # newer values are still being settled: changes there are not revisions
KEEP_CHECKS = 2000       # rows of run history kept in the Checks sheet
SGT = dt.timezone(dt.timedelta(hours=8))

# FRED publishes these in $mn; the file keeps them as published and the
# dashboard divides by 1000. fetch.py uses this same list.
MN_SERIES = ("WSHOTSL", "WSHOMCB", "WALCL", "WCICL", "WTREGEN", "WRBWFRBL")


def now_sgt():
    return dt.datetime.now(SGT)


def is_contract(col):
    return (col.startswith("ZQ") and col.endswith(".CBT")) or \
           (col.startswith("BZ") and col.endswith(".NYM") and col != "BZ=F")


class Master:
    def __init__(self):
        self.data = pd.DataFrame()
        self.labels = {}
        self.about = {}
        self.checks = pd.DataFrame()
        self.revisions = pd.DataFrame()
        self.exists = MASTER.exists()
        if not self.exists:
            return
        book = pd.read_excel(MASTER, sheet_name=None, header=None)
        d = book["Data"]
        cols = [str(c) for c in d.iloc[0, 1:]]
        body = d.iloc[2:, :]
        idx = pd.to_datetime(body.iloc[:, 0])
        self.data = pd.DataFrame(body.iloc[:, 1:].values, index=idx, columns=cols) \
                      .apply(pd.to_numeric, errors="coerce").sort_index()
        self.data.index.name = None
        self.labels = {c: str(n) for c, n in zip(cols, d.iloc[1, 1:]) if pd.notna(n)}
        a = book.get("About")
        if a is not None:
            self.about = {str(k): v for k, v in zip(a.iloc[:, 0], a.iloc[:, 1])}
        for name in ("Checks", "Revisions"):
            s = book.get(name)
            if s is not None and len(s) > 0:
                setattr(self, name.lower(), pd.DataFrame(s.iloc[1:].values,
                                                         columns=list(s.iloc[0])))

    def has(self, col):
        return col in self.data.columns and self.data[col].notna().any()

    def col(self, col):
        return self.data[col].dropna() if col in self.data.columns else None

    def full_due(self):
        """True when Yahoo should be pulled in full this run."""
        if os.environ.get("FULL") == "1" or not self.exists:
            return True
        last = self.about.get("Last full re-download (SGT)")
        try:
            last = dt.datetime.strptime(str(last)[:16], "%Y-%m-%d %H:%M").replace(tzinfo=SGT)
        except ValueError:
            return True
        return now_sgt() - last >= dt.timedelta(days=FULL_EVERY_DAYS)


def since():
    """Start date for an update pull: OVERLAP_DAYS back, so a missed run, a late
    publisher or a corrected close is caught by the next run."""
    return (dt.date.today() - dt.timedelta(days=OVERLAP_DAYS)).isoformat()


def prefer_new(old, new):
    """New values win where they exist; old ones fill everything else."""
    if old is None or not len(old):
        return new
    if new is None or not len(new):
        return old
    return new.combine_first(old)


def lock_in(M, series, contracts, labels, retired=()):
    """Merge this run's pulls into the master. Returns the merged series dict,
    the merged contracts dict, the new master frame, and the run's revisions.

    Every column already in the master stays, even if its source failed this
    run or it was removed from series.py: that is what locks history in.
    The one exception is `retired` (series.RETIRED): ids removed on purpose,
    which are dropped from the master."""
    today = pd.Timestamp(now_sgt().date())
    settle = today - pd.Timedelta(days=SETTLING_DAYS)
    revs = []
    merged = {}
    pulled = dict(series); pulled.update(contracts)
    for col in sorted((set(pulled) | set(M.data.columns)) - set(retired)):
        new = pulled.get(col)
        if new is not None:
            new = new.dropna()
            new = new[new.index >= FIRST]
        old = M.col(col)
        if old is not None and new is not None and len(new):
            both = old.index.intersection(new.index)
            both = both[both < settle]
            if len(both):
                o, n = old.loc[both].astype(float), new.loc[both].astype(float)
                diff = (n - o).abs() > (o.abs() * 1e-9 + 1e-9)
                if diff.any():
                    ch = ((n[diff] / o[diff] - 1).abs() * 100).replace([float("inf")], float("nan"))
                    revs.append({"Run (SGT)": now_sgt().strftime("%Y-%m-%d %H:%M"),
                                 "Series": col, "Name": labels.get(col, col),
                                 "Values changed": int(diff.sum()),
                                 "First date": str(diff[diff].index.min())[:10],
                                 "Last date": str(diff[diff].index.max())[:10],
                                 "Largest change %": round(float(ch.max()), 4)
                                 if ch.notna().any() else None})
        merged[col] = prefer_new(old, new)
    frame = pd.DataFrame({c: s for c, s in merged.items() if s is not None and len(s)}).sort_index()
    frame = frame[frame.index >= FIRST]
    out_series = {c: merged[c] for c in merged
                  if not is_contract(c) and merged[c] is not None and len(merged[c])}
    out_contracts = {c: merged[c] for c in merged if is_contract(c) and merged[c] is not None}
    return out_series, out_contracts, frame, revs


def validate(M, new, yahoo_daily, retired=()):
    """Checks before anything is saved. Blockers stop the save (and the run);
    warnings are written to the Checks sheet."""
    block, warn = [], []
    old = M.data
    today = pd.Timestamp(now_sgt().date())
    if len(new.index) and new.index.max() > today:
        block.append(f"future date {str(new.index.max())[:10]}")
    if not new.index.is_unique:
        block.append("duplicate dates")
    if len(old):
        gone = [c for c in old.columns if c not in new.columns and c not in retired]
        if gone:
            block.append(f"columns lost: {', '.join(gone[:5])}")
        if len(new) < len(old):
            block.append(f"rows fell from {len(old)} to {len(new)}")
        lost = []
        for c in old.columns:
            if c not in new.columns:
                continue
            had = old[c].dropna().index
            now = new[c].reindex(had)
            if now.isna().any():
                lost.append(c)
        if lost:
            block.append(f"values lost in: {', '.join(lost[:5])}")
        # implausible jumps on newly added values only (a warning: real shocks happen)
        for c in new.columns:
            s = new[c].dropna()
            prev = old[c].dropna() if c in old.columns else pd.Series(dtype=float)
            fresh = s.index.difference(prev.index)
            if len(prev) < 60 or not len(fresh):
                continue
            typical = prev.diff().abs().tail(250).median()
            if not typical or pd.isna(typical):
                continue
            d = s.diff().abs().reindex(fresh)
            big = d[d > 12 * typical]
            if len(big):
                warn.append(f"{c} moved {float(big.iloc[-1]):.4g} on {str(big.index[-1])[:10]} "
                            f"(typical day {typical:.3g})")
    # daily Yahoo series that stopped arriving
    cutoff = today - pd.offsets.BDay(5)
    for c in yahoo_daily:
        if c in new.columns:
            last = new[c].last_valid_index()
            if last is not None and last < cutoff:
                warn.append(f"{c} has no data since {str(last)[:10]}")
    return block, warn


def save(M, frame, labels, units, sources, full, block, warn, revs, notes=""):
    """Write the master (only if nothing blocked) and its run log."""
    stamp = now_sgt().strftime("%Y-%m-%d %H:%M")
    old = M.data
    added_rows = len(frame.index.difference(old.index)) if len(old) else len(frame)
    if len(old):
        o = old.reindex(index=frame.index, columns=frame.columns)
        added_vals = int((frame.notna() & o.isna()).sum().sum())
    else:
        added_vals = int(frame.notna().sum().sum())
    check = {"Run (SGT)": stamp, "Mode": "full re-download" if full else "update",
             "Result": ("BLOCKED: " + "; ".join(block)) if block else "saved",
             "Dates": len(frame), "New dates": added_rows, "New values": added_vals,
             "Series revised": len(revs), "Warnings": len(warn),
             "Warning detail": " | ".join(warn)[:30000], "Notes": notes}
    checks = pd.concat([M.checks, pd.DataFrame([check])], ignore_index=True).tail(KEEP_CHECKS)
    if block:
        return check
    revisions = pd.concat([M.revisions, pd.DataFrame(revs)], ignore_index=True) \
        if revs else M.revisions
    about = {
        "What this is": "Every raw daily series behind the macro dashboard, since 2015. "
                        "Rebuilt by GitHub every 3 hours; old values are kept even when a "
                        "source drops them. Read-only copy: edits here never reach the dashboard.",
        "Updated (SGT)": stamp,
        "Last full re-download (SGT)": stamp if full else M.about.get("Last full re-download (SGT)", ""),
        "Update rule": f"Each run adds the last {OVERLAP_DAYS} days from Yahoo; every "
                       f"{FULL_EVERY_DAYS} days Yahoo is re-downloaded in full and compared. "
                       "A source's newer value replaces an older one; changes to dates more than "
                       f"{SETTLING_DAYS} days old are logged in Revisions.",
        "Dashboard": "https://alloutaaron.github.io/macro-dashboard-live/",
    }
    series_rows = []
    for c in frame.columns:
        s = frame[c].dropna()
        src = sources.get(c, "")
        note = ("stored in $mn as published; the dashboard shows $bn" if c in MN_SERIES
                else ("futures contract; kept after it expires" if is_contract(c) else ""))
        series_rows.append({"Series": c, "Name": labels.get(c, c), "Unit": units.get(c, ""),
                            "Source": src, "First date": str(s.index.min())[:10] if len(s) else "",
                            "Last date": str(s.index.max())[:10] if len(s) else "",
                            "Values": len(s), "Note": note})
    DATA.mkdir(exist_ok=True)
    if MASTER.exists():
        shutil.copy2(MASTER, PREV)
    tmp = DATA / "macro-data.tmp.xlsx"
    with pd.ExcelWriter(tmp, engine="openpyxl") as xw:
        pd.DataFrame(list(about.items()), columns=["Item", "Value"]) \
          .to_excel(xw, sheet_name="About", index=False)
        frame.to_excel(xw, sheet_name="Data", startrow=2, header=False, index=True)
        ws = xw.sheets["Data"]
        ws.cell(row=1, column=1, value="Date")
        ws.cell(row=2, column=1, value="Name")
        for j, c in enumerate(frame.columns, start=2):
            ws.cell(row=1, column=j, value=c)
            ws.cell(row=2, column=j, value=labels.get(c, c))
        for (cell,) in ws.iter_rows(min_row=3, min_col=1, max_col=1):
            cell.number_format = "yyyy-mm-dd"
        ws.column_dimensions["A"].width = 12
        ws.freeze_panes = "B3"
        pd.DataFrame(series_rows).to_excel(xw, sheet_name="Series", index=False)
        checks.to_excel(xw, sheet_name="Checks", index=False)
        (revisions if len(revisions) else pd.DataFrame(columns=[
            "Run (SGT)", "Series", "Name", "Values changed", "First date", "Last date",
            "Largest change %"])).to_excel(xw, sheet_name="Revisions", index=False)
        for name in ("About", "Series", "Checks", "Revisions"):
            w = xw.sheets[name]
            w.freeze_panes = "A2"
            for col in w.columns:
                w.column_dimensions[col[0].column_letter].width = 18
        xw.sheets["About"].column_dimensions["B"].width = 110
    tmp.replace(MASTER)
    return check
