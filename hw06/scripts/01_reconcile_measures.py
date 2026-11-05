"""
01_reconcile_measures.py - HW6 Part B: recompute every DAX measure in pandas and
reconcile it to the values exported from Power BI. Also computes and checks every
number used in the Part C answers.

    python hw06/scripts/01_reconcile_measures.py              # reconcile
    python hw06/scripts/01_reconcile_measures.py --self-test  # prove the reconciler fails when it should

Input:  hw06/data/                         the eight Wildcat Capital Clean CSVs (course data, not committed)
        hw06/reports/powerbi_values.csv    columns measure, slice, value (exported from DAX query view)
Output: hw06/reports/pandas_values.csv           every measure and slice computed here
        hw06/reports/measure_reconciliation.csv  measure, slice, powerbi_value, pandas_value, abs_diff, match
        hw06/reports/part_c_evidence.csv         every number quoted in the Part C answers

The pandas side never reads anything from Power BI. It rebuilds each measure from
the CSVs, following the filter context the DAX measure sees: the dates in the slice,
the clients in the slice, and DAX's BLANK rules (SUM over no rows is BLANK, not 0;
DIVIDE returns BLANK when the denominator is 0 or BLANK). Every claim is checked with
check(), which raises even under python -O.

Matching: `match` uses the assignment's tolerance ($0.01 for currency, 0.0001 for
ratios). On top of that the script requires a much tighter agreement (relative 1e-9,
counts exact), because both sides are double-precision sums of 2-decimal data and
should agree almost exactly; a 0.0001 absolute tolerance alone could hide a 10% error
in a small ratio such as UHNW's organic growth (0.001). A blank is accepted only where
it is expected (no prior period); any other blank fails.
"""

import math
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HW_DIR = Path(__file__).resolve().parents[1]
DATA_DIR = HW_DIR / "data"
REPORTS_DIR = HW_DIR / "reports"

CURRENCY_TOL = 0.01      # assignment tolerance for dollar values
RATIO_TOL = 0.0001       # assignment tolerance for ratios, percentages (as decimals) and bps
STRICT_REL = 1e-9        # extra check: both sides must agree to 9 significant digits

ROWS = {"dim_client": 2_500, "dim_date": 1_827, "fact_fees": 122_197,
        "fact_portfolio_snapshot": 129_547, "fact_transactions": 298_572}
TXN_TYPES = {"Buy", "Sell", "Dividend", "Deposit", "Withdrawal", "Advisory Fee"}


def check(condition, message):
    """Raise if a claimed result does not hold (still runs under python -O)."""
    if not bool(condition):
        raise AssertionError(message)


# ---------------------------------------------------------------------------
# DAX arithmetic with BLANK (NaN here)
# ---------------------------------------------------------------------------

def dsum(x):
    """SUM: BLANK over no rows, otherwise an exact (correctly rounded) float sum,
    so results do not depend on summation order or pandas version."""
    return np.nan if len(x) == 0 else math.fsum(x.tolist())


def dsub(a, b):
    """a - b in DAX: BLANK - BLANK = BLANK; otherwise a BLANK acts as 0."""
    if pd.isna(a) and pd.isna(b):
        return np.nan
    return (0.0 if pd.isna(a) else a) - (0.0 if pd.isna(b) else b)


def div(a, b):
    """DIVIDE without an alternate: BLANK when the numerator is BLANK, or the denominator is 0 or BLANK."""
    if pd.isna(a) or pd.isna(b) or b == 0:
        return np.nan
    return a / b


# ---------------------------------------------------------------------------
# Load the CSVs as text, then convert each column on purpose
# ---------------------------------------------------------------------------

def load():
    t = {}
    for name, rows in ROWS.items():
        path = DATA_DIR / f"{name}.csv"
        check(path.exists(), f"missing {path} - copy the Wildcat Capital Clean CSVs into hw06/data/")
        df = pd.read_csv(path, dtype=str, keep_default_na=False)
        check(len(df) == rows, f"{name}: {len(df)} rows, expected {rows}")
        t[name] = df

    cli, dd = t["dim_client"], t["dim_date"]
    check(cli["client_id"].is_unique, "dim_client.client_id is not unique")
    tier = cli.set_index("client_id")["client_tier"]
    check(set(tier) == {"Retail", "HNW", "UHNW"}, f"unexpected client tiers {set(tier)}")
    dates = pd.to_datetime(dd["date"], format="%Y-%m-%d", errors="raise")
    check(dates.is_unique and dates.diff().dropna().dt.days.eq(1).all(), "dim_date is not one row per day")

    def fact(name, date_col, money_cols):
        df = t[name].copy()
        df["d"] = pd.to_datetime(df[date_col], format="%Y-%m-%d", errors="raise")
        check(df["d"].isin(set(dates)).all(), f"{name}: a date is outside dim_date")
        check(df["client_id"].isin(set(cli["client_id"])).all(), f"{name}: client_id not in dim_client")
        for c in money_cols:
            df[c] = pd.to_numeric(df[c], errors="raise")
            check(df[c].notna().all(), f"{name}.{c} has blanks")
        return df

    snap = fact("fact_portfolio_snapshot", "snapshot_date", ["aum", "active_alpha_ytd"])
    snap["suspect"] = snap["is_return_suspect"].map({"0": False, "1": True})
    check(snap["suspect"].notna().all(), "is_return_suspect is not 0/1")
    # Shifting dates one by one equals DAX's month/year shifts only because every snapshot
    # sits on the 1st of a month and every slice is made of whole months (checked in Ctx).
    check(snap["d"].dt.day.eq(1).all(), "a snapshot is not dated the 1st of the month")
    check(not snap.duplicated(["client_id", "d"]).any(), "more than one snapshot per client per date")
    fees = fact("fact_fees", "fee_date", ["amount", "aum_basis"])
    check(fees["d"].dt.day.eq(1).all(), "a fee is not dated the 1st of the month")
    tx = fact("fact_transactions", "txn_date", ["amount"])
    # DAX compares text without regard to case; pandas does. Make sure the codes are exactly these.
    check(set(tx["txn_type"]) == TXN_TYPES, f"unexpected txn_type values {set(tx['txn_type']) - TXN_TYPES}")
    return {"tier": tier, "dates": set(dates), "date_series": dates,
            "snap": snap, "fees": fees, "tx": tx}


# ---------------------------------------------------------------------------
# A filter context = a set of dim_date dates + a set of clients
# ---------------------------------------------------------------------------

class Ctx:
    def __init__(self, m, year=None, month=None, tier=None):
        d = m["date_series"]
        if year is not None:
            d = d[d.dt.year == year]
        if month is not None:
            d = d[d.dt.month == month]
        months = d.dt.to_period("M")
        check(all(len(g) == p.days_in_month for p, g in d.groupby(months)), "a slice is not made of whole months")
        self.dates = set(d)
        self.clients = set(m["tier"].index) if tier is None else set(m["tier"][m["tier"] == tier].index)


def shift_years(m, dates, n=-1):
    """SAMEPERIODLASTYEAR: the same dates one year earlier, kept only if they exist in dim_date."""
    return {d + pd.DateOffset(years=n) for d in dates} & m["dates"]


def shift_months(m, dates, n=-1):
    """DATEADD ( dim_date[date], -1, MONTH ): dates one month earlier that exist in dim_date."""
    return {d + pd.DateOffset(months=n) for d in dates} & m["dates"]


def rows(df, dates, clients):
    return df[df["d"].isin(dates) & df["client_id"].isin(clients)]


def ending_aum(m, dates, clients):
    """LASTNONBLANK: the last date in the filter that has a snapshot row; sum aum on that date."""
    s = rows(m["snap"], dates, clients)
    if s.empty:
        return np.nan
    return dsum(s.loc[s["d"] == s["d"].max(), "aum"])


def ending_clients(m, dates, clients):
    s = rows(m["snap"], dates, clients)
    if s.empty:
        return np.nan
    return float(s.loc[s["d"] == s["d"].max(), "client_id"].nunique())


def total_fees(m, dates, clients):
    return dsum(rows(m["fees"], dates, clients)["amount"])


def net_flows(m, dates, clients):
    t = rows(m["tx"], dates, clients)
    return dsub(dsum(t.loc[t["txn_type"] == "Deposit", "amount"]),
                dsum(t.loc[t["txn_type"] == "Withdrawal", "amount"]))


def weighted_alpha(m, dates, clients, include_suspect=False):
    """aum-weighted active_alpha_ytd on the last snapshot date of the filter. The date is chosen
    from all rows first, then suspect rows are dropped (as in the measure in claude/dax_session.md)."""
    s = rows(m["snap"], dates, clients)
    if s.empty:
        return np.nan
    last = s[s["d"] == s["d"].max()]
    if not include_suspect:
        last = last[~last["suspect"]]
    if last.empty:
        return np.nan
    return div(dsum(last["aum"] * last["active_alpha_ytd"]), dsum(last["aum"]))


def alpha_signal(a):
    if pd.isna(a):
        return ""
    return "Outperforming" if a >= 0.02 else "Lagging" if a <= -0.02 else "In line"


def client_ending(m, dates, clients):
    """[Ending AUM] for each client on its own (TOPN evaluates it client by client)."""
    s = rows(m["snap"], dates, clients)
    last = s.groupby("client_id")["d"].transform("max")
    return s[s["d"] == last].groupby("client_id")["aum"].agg(dsum).sort_values(ascending=False)


def top10_share(m, dates, clients):
    per = client_ending(m, dates, clients)
    if per.empty:
        return np.nan
    check(len(per) <= 10 or per.iloc[9] != per.iloc[10], "a tie at rank 10 - TOPN would return more than 10 clients")
    top = set(per.index[:10])
    return div(ending_aum(m, dates, top), ending_aum(m, dates, clients))


def measures(m, ctx):
    """Every measure for one filter context, computed the way DAX evaluates it."""
    D, C = ctx.dates, ctx.clients
    s = rows(m["snap"], D, C)
    end, n = ending_aum(m, D, C), ending_clients(m, D, C)
    ly = ending_aum(m, shift_years(m, D), C)
    pm = ending_aum(m, shift_months(m, D), C)
    fees, nf = total_fees(m, D, C), net_flows(m, D, C)
    naive = dsum(s["aum"])
    alpha = weighted_alpha(m, D, C)
    return {
        "Total Fees": fees,
        "Net Flows": nf,
        "AUM (naive SUM)": naive,
        "Ending AUM": end,
        "Ending Clients": n,
        "Avg AUM per Client": div(end, n),
        "Ending AUM LY": ly,
        "AUM YoY %": div(dsub(end, ly), ly),
        "Ending AUM PM": pm,
        "AUM MoM %": div(dsub(end, pm), pm),
        "Avg Monthly AUM": div(naive, s["d"].nunique() or np.nan),
        "Fee Yield (bps)": div(np.nan if pd.isna(fees) else fees * 12 * 10_000, naive),
        "Organic Growth Rate": div(nf, ly),
        "AUM-Weighted Alpha": alpha,
        "Alpha Signal": alpha_signal(alpha),
        "Top 10 Client Share": top10_share(m, D, C),
    }


# ---------------------------------------------------------------------------
# Slices to reconcile
# ---------------------------------------------------------------------------

# Required by the assignment (Part B)
TOTAL = ["AUM (naive SUM)", "Total Fees", "Net Flows", "Ending AUM", "Ending Clients", "Avg AUM per Client",
         "Ending AUM LY", "AUM YoY %", "Ending AUM PM", "AUM MoM %", "Avg Monthly AUM", "Fee Yield (bps)",
         "Organic Growth Rate", "AUM-Weighted Alpha", "Alpha Signal", "Top 10 Client Share"]
BY_YEAR = ["AUM (naive SUM)", "Ending AUM", "Ending AUM LY", "AUM YoY %", "Avg Monthly AUM", "Fee Yield (bps)",
           "Organic Growth Rate", "AUM-Weighted Alpha", "Alpha Signal"]
BY_TIER_2024 = ["Ending AUM", "Avg AUM per Client", "Ending AUM LY", "AUM YoY %", "Fee Yield (bps)",
                "Organic Growth Rate", "AUM-Weighted Alpha", "Alpha Signal", "Top 10 Client Share",
                "Net Flows"]                       # Net Flows is extra: Part C (d) quotes it
DEC_2024 = ["Ending AUM", "Ending AUM PM", "AUM MoM %"]
# Extra slices that the required ones cannot test: a month whose answer differs from the
# grand total (2023-06), a month with no prior month (2020-01), a month whose prior month is
# a leap-year February (2024-03), and tiers in a year when some clients left (2022).
EXTRA_MONTHS = ["Ending AUM", "Ending AUM PM", "AUM MoM %"]
BY_TIER_2022 = ["Ending AUM", "Avg AUM per Client", "AUM-Weighted Alpha", "Top 10 Client Share"]

TEXT = {"Alpha Signal"}
COUNTS = {"Ending Clients"}
CURRENCY = {"AUM (naive SUM)", "Total Fees", "Net Flows", "Ending AUM", "Avg AUM per Client", "Ending AUM LY",
            "Ending AUM PM", "Avg Monthly AUM", "SUMX of Ending AUM over clients"}
# The only cells that may be blank: there is no 2019 data, so 2020 has no prior year and
# January 2020 has no prior month. Any other blank is an error on either side.
ALLOWED_BLANKS = {("Ending AUM LY", "year=2020"), ("AUM YoY %", "year=2020"), ("Organic Growth Rate", "year=2020"),
                  ("Ending AUM PM", "month=2020-01"), ("AUM MoM %", "month=2020-01")}


def pandas_values(m):
    out = []

    def add(ctx, slice_name, wanted):
        vals = measures(m, ctx)
        for name in wanted:
            out.append({"measure": name, "slice": slice_name, "value": vals[name]})

    add(Ctx(m), "Total", TOTAL)
    for y in range(2020, 2025):
        add(Ctx(m, year=y), f"year={y}", BY_YEAR)
    for tr in ["HNW", "Retail", "UHNW"]:
        add(Ctx(m, year=2024, tier=tr), f"tier={tr} (2024)", BY_TIER_2024)
    add(Ctx(m, year=2024, month=12), "month=2024-12", DEC_2024)
    for y, mo in [(2023, 6), (2020, 1), (2024, 3)]:
        add(Ctx(m, year=y, month=mo), f"month={y}-{mo:02d}", EXTRA_MONTHS)
    for tr in ["HNW", "Retail", "UHNW"]:
        add(Ctx(m, year=2022, tier=tr), f"tier={tr} (2022)", BY_TIER_2022)

    # Part C numbers that Power BI also exports (see the DAX query in powerbi/measures.md)
    allc = Ctx(m)
    out.append({"measure": "SUMX of Ending AUM over clients", "slice": "Total",
                "value": dsum(client_ending(m, allc.dates, allc.clients))})
    y24 = Ctx(m, year=2024)
    f = rows(m["fees"], y24.dates, y24.clients)
    out.append({"measure": "Effective Fee Rate (bps)", "slice": "year=2024",
                "value": div(dsum(f["amount"]) * 12 * 10_000, dsum(f["aum_basis"]))})

    df = pd.DataFrame(out)
    check(not df.duplicated(["measure", "slice"]).any(), "a measure/slice is listed twice")
    for r in df.itertuples():
        is_blank = (r.value == "") if r.measure in TEXT else pd.isna(r.value)
        check(is_blank == ((r.measure, r.slice) in ALLOWED_BLANKS),
              f"pandas {r.measure} / {r.slice} is {'blank' if is_blank else 'not blank'} unexpectedly")
    return df


# ---------------------------------------------------------------------------
# Part C evidence: every number quoted in the answers, computed and checked here
# ---------------------------------------------------------------------------

def part_c_evidence(m):
    snap, fees, tx = m["snap"], m["fees"], m["tx"]
    out = []

    def add(q, item, value):
        out.append({"question": q, "item": item, "value": value})

    # (a) Ending AUM vs SUMX over clients
    allc = Ctx(m)
    end = ending_aum(m, allc.dates, allc.clients)
    per = client_ending(m, allc.dates, allc.clients)
    sumx = dsum(per)
    last_date = snap.groupby("client_id")["d"].max()
    left = last_date[last_date < snap["d"].max()]
    left_bal = dsum(per[per.index.isin(left.index)])
    check(abs((sumx - end) - left_bal) < 0.005, "the SUMX gap is not the departed clients' last balances")
    add("a", "Ending AUM (no filters)", end)
    add("a", "SUMX of Ending AUM over clients", sumx)
    add("a", "difference", sumx - end)
    add("a", "clients whose last snapshot is before the latest date", len(left))
    add("a", "their last snapshot dates", f"{left.min():%Y-%m-%d} to {left.max():%Y-%m-%d}")
    add("a", "sum of those clients' last balances", left_bal)

    # (b) Fee Yield vs Effective Fee Rate, 2024
    y24 = Ctx(m, year=2024)
    s24, f24 = rows(snap, y24.dates, y24.clients), rows(fees, y24.dates, y24.clients)
    key = lambda df: df["client_id"] + "|" + df["d"].dt.strftime("%Y-%m-%d")
    billed = key(s24).isin(set(key(f24)))
    fy = div(dsum(f24["amount"]) * 120_000, dsum(s24["aum"]))
    eff = div(dsum(f24["amount"]) * 120_000, dsum(f24["aum_basis"]))
    fy_billed = div(dsum(f24["amount"]) * 120_000, dsum(s24.loc[billed, "aum"]))
    check(math.isclose(fy_billed, eff, rel_tol=1e-12), "Fee Yield on billed months does not equal the Effective Fee Rate")
    basis = pd.Series(snap["aum"].values, index=key(snap)).reindex(key(fees)).values
    check(not np.isnan(basis).any() and np.allclose(basis, fees["aum_basis"].values, rtol=0, atol=0.005),
          "aum_basis differs from the snapshot aum for a billed client-month")
    add("b", "2024 Total Fees", dsum(f24["amount"]))
    add("b", "2024 Fee Yield (bps)", fy)
    add("b", "2024 Effective Fee Rate (bps)", eff)
    add("b", "2024 sum of snapshot aum", dsum(s24["aum"]))
    add("b", "2024 sum of fee aum_basis", dsum(f24["aum_basis"]))
    add("b", "2024 snapshot client-months", len(s24))
    add("b", "2024 snapshot client-months with no fee row", int((~billed).sum()))
    add("b", "clients with at least one unbilled 2024 month", s24.loc[~billed, "client_id"].nunique())
    add("b", "aum in unbilled 2024 months", dsum(s24.loc[~billed, "aum"]))
    add("b", "share of 2024 aum that is unbilled", dsum(s24.loc[~billed, "aum"]) / dsum(s24["aum"]))
    add("b", "2024 Fee Yield on billed months only (bps)", fy_billed)
    add("b", "snapshot client-months with no fee row, all years", int((~key(snap).isin(set(key(fees)))).sum()))
    add("b", "fee rows with no snapshot", int((~key(fees).isin(set(key(snap)))).sum()))

    # (c) alpha at the last snapshot, with and without suspects
    dec = snap[snap["d"] == snap["d"].max()]
    ok = dec[~dec["suspect"]]
    sus = dec[dec["suspect"]]
    wavg = lambda df: div(dsum(df["aum"] * df["active_alpha_ytd"]), dsum(df["aum"]))
    a24 = rows(snap, y24.dates, y24.clients)
    a24 = a24[~a24["suspect"]]
    add("c", "last snapshot date", f"{snap['d'].max():%Y-%m-%d}")
    add("c", "rows on that date / suspect / not suspect", f"{len(dec)} / {len(sus)} / {len(ok)}")
    add("c", "suspect alpha min", sus["active_alpha_ytd"].min())
    add("c", "suspect alpha max", sus["active_alpha_ytd"].max())
    add("c", "AUM-weighted alpha, suspects excluded (the measure)", wavg(ok))
    add("c", "simple mean, suspects excluded", ok["active_alpha_ytd"].mean())
    add("c", "AUM-weighted alpha, suspects included", wavg(dec))
    add("c", "simple mean, suspects included", dec["active_alpha_ytd"].mean())
    add("c", "AUM-weighted alpha over all 2024 months (wrong: mixes partial years)", wavg(a24))
    jan = snap[snap["d"].dt.month == 1]
    add("c", "median |return_ytd| on 1 January snapshots (one month, not a full year)", jan["return_ytd"].astype(float).abs().median())

    # (d) organic growth vs AUM growth by tier, 2024
    for tr in ["Retail", "HNW", "UHNW"]:
        v = measures(m, Ctx(m, year=2024, tier=tr))
        add("d", f"{tr} Organic Growth Rate 2024", v["Organic Growth Rate"])
        add("d", f"{tr} AUM YoY % 2024", v["AUM YoY %"])
        add("d", f"{tr} Net Flows 2024", v["Net Flows"])
        add("d", f"{tr} Fee Yield (bps) 2024", v["Fee Yield (bps)"])
        add("d", f"{tr} Ending Clients Dec-2023 / Dec-2024",
            f"{ending_clients(m, Ctx(m, year=2023, tier=tr).dates, Ctx(m, tier=tr).clients):.0f} / {v['Ending Clients']:.0f}")
    post = tx[tx["txn_type"].isin(["Deposit", "Withdrawal"]) & (tx["is_post_departure_txn"] == "1")]
    add("d", "deposits/withdrawals flagged is_post_departure_txn (included in Net Flows)", len(post))
    return pd.DataFrame(out)


# ---------------------------------------------------------------------------
# Reconciliation
# ---------------------------------------------------------------------------

def fmt(measure, v):
    """Fixed decimals (6 for dollars, 10 otherwise) so the CSVs are identical across pandas versions."""
    if isinstance(v, str):
        return v
    if pd.isna(v):
        return ""
    return f"{v:.6f}" if measure in CURRENCY else f"{v:.10f}"


def parse_pbi(raw):
    """A Power BI value as exported: a plain number, or empty / (Blank) for BLANK."""
    raw = raw.strip()
    if raw in ("", "(Blank)"):
        return np.nan
    check(not any(c in raw for c in "$%,"), f"formatted value {raw!r} in powerbi_values.csv - export raw numbers")
    return float(raw)


def compare(pdv, pbi):
    """Return the reconciliation table and a list of problems (missing, extra, mismatched rows)."""
    problems = []
    pbi = pbi.copy()
    pbi["measure"], pbi["slice"] = pbi["measure"].str.strip(), pbi["slice"].str.strip()
    dup = pbi[pbi.duplicated(["measure", "slice"], keep=False)]
    if not dup.empty:
        problems.append(f"powerbi_values.csv repeats {len(dup)} measure/slice rows")
    pbi = pbi.drop_duplicates(["measure", "slice"])
    merged = pdv.merge(pbi, on=["measure", "slice"], how="outer", suffixes=("_pandas", "_pbi"), indicator=True)
    for r in merged[merged["_merge"] == "left_only"].itertuples():
        problems.append(f"missing from powerbi_values.csv: {r.measure} / {r.slice}")
    for r in merged[merged["_merge"] == "right_only"].itertuples():
        problems.append(f"not expected in powerbi_values.csv: {r.measure} / {r.slice}")

    out = []
    for r in merged[merged["_merge"] == "both"].itertuples():
        allowed_blank = (r.measure, r.slice) in ALLOWED_BLANKS
        if r.measure in TEXT:
            pb, pdx = r.value_pbi.strip(), r.value_pandas
            pb = "" if pb == "(Blank)" else pb
            ok = pb == pdx and (pb != "" or allowed_blank)
            out.append({"measure": r.measure, "slice": r.slice, "powerbi_value": pb, "pandas_value": pdx,
                        "abs_diff": "", "match": ok})
        else:
            pb, pdx = parse_pbi(r.value_pbi), r.value_pandas
            if pd.isna(pb) or pd.isna(pdx):
                diff, ok = (0.0, True) if (pd.isna(pb) and pd.isna(pdx) and allowed_blank) else (np.nan, False)
            else:
                diff = abs(pb - pdx)
                ok = diff <= (CURRENCY_TOL if r.measure in CURRENCY else RATIO_TOL)
                strict = (pb == pdx) if r.measure in COUNTS else math.isclose(pb, pdx, rel_tol=STRICT_REL, abs_tol=1e-12)
                if ok and not strict:
                    problems.append(f"{r.measure} / {r.slice} is within the assignment tolerance but not within "
                                    f"1e-9: Power BI {pb!r} vs pandas {pdx!r}")
            out.append({"measure": r.measure, "slice": r.slice, "powerbi_value": fmt(r.measure, pb),
                        "pandas_value": fmt(r.measure, pdx),
                        "abs_diff": "" if pd.isna(diff) else f"{diff:.10f}", "match": ok})
        if not out[-1]["match"]:
            problems.append(f"MISMATCH {r.measure} / {r.slice}: Power BI {out[-1]['powerbi_value']!r} "
                            f"vs pandas {out[-1]['pandas_value']!r}")
    order = {k: i for i, k in enumerate(zip(pdv["measure"], pdv["slice"]))}
    rec = pd.DataFrame(out)
    rec = rec.iloc[sorted(range(len(rec)), key=lambda i: order[(rec["measure"].iat[i], rec["slice"].iat[i])])]
    return rec, problems


def self_test(pdv):
    """The reconciler must fail on each of these damaged copies of a perfect export."""
    good = pdv.assign(value=["" if (not isinstance(v, str) and pd.isna(v)) else (v if isinstance(v, str) else repr(float(v)))
                             for v in pdv["value"]])          # a perfect export: full precision
    rec, problems = compare(pdv, good)
    check(not problems and rec["match"].all(), f"a perfect export does not reconcile: {problems[:3]}")
    i_num = good.index[(good["measure"] == "Organic Growth Rate") & (good["slice"] == "tier=UHNW (2024)")][0]
    i_cur = good.index[(good["measure"] == "Ending AUM") & (good["slice"] == "year=2023")][0]
    cases = {
        "small ratio off by 1e-6 relative": lambda d: d.assign(value=d["value"].where(
            d.index != i_num, repr(float(d.at[i_num, 'value']) * (1 + 1e-6)))),
        "currency off by $0.05": lambda d: d.assign(value=d["value"].where(
            d.index != i_cur, repr(float(d.at[i_cur, 'value']) + 0.05))),
        "one cell blanked": lambda d: d.assign(value=d["value"].where(d.index != i_cur, "")),
        "one row deleted": lambda d: d.drop(index=i_cur),
        "one row duplicated": lambda d: pd.concat([d, d.loc[[i_cur]]]),
        "an allowed blank filled in": lambda d: d.assign(value=d["value"].where(
            ~((d["measure"] == "AUM YoY %") & (d["slice"] == "year=2020")), "0")),
        "Alpha Signal label changed": lambda d: d.assign(value=d["value"].where(
            ~((d["measure"] == "Alpha Signal") & (d["slice"] == "Total")), "Lagging")),
    }
    for name, damage in cases.items():
        _, problems = compare(pdv, damage(good.copy()))
        check(problems, f"self-test: the reconciler did NOT fail on '{name}'")
        print(f"  self-test ok: fails on '{name}' ({problems[0][:70]}...)")
    try:
        compare(pdv, good.assign(value=good["value"].where(good.index != i_cur, "$12.73B")))
        raise RuntimeError("self-test: a formatted value was accepted")
    except AssertionError:
        print("  self-test ok: rejects a formatted value such as '$12.73B'")


def main():
    REPORTS_DIR.mkdir(exist_ok=True)
    m = load()
    pdv = pandas_values(m)
    pdv.assign(value=[fmt(a, b) for a, b in zip(pdv["measure"], pdv["value"])]).to_csv(
        REPORTS_DIR / "pandas_values.csv", index=False, lineterminator="\n")
    print(f"pandas: {len(pdv)} measure/slice values -> reports/pandas_values.csv")
    ev = part_c_evidence(m)
    ev.assign(value=[v if isinstance(v, str) else (f"{v:.10f}" if abs(v) < 1000 else f"{v:.2f}") if isinstance(v, float)
                     else str(v) for v in ev["value"]]).to_csv(
        REPORTS_DIR / "part_c_evidence.csv", index=False, lineterminator="\n")
    print(f"Part C: {len(ev)} checked numbers -> reports/part_c_evidence.csv")

    if "--self-test" in sys.argv:
        self_test(pdv)
        print("Self-test passed: the reconciler fails on every damaged export.")
        return

    path = REPORTS_DIR / "powerbi_values.csv"
    check(path.exists(), f"missing {path}: export the Power BI values first (powerbi/measures.md, Appendix)")
    pbi = pd.read_csv(path, dtype=str, keep_default_na=False)
    check(list(pbi.columns) == ["measure", "slice", "value"], f"powerbi_values.csv columns are {list(pbi.columns)}")
    rec, problems = compare(pdv, pbi)
    rec.to_csv(REPORTS_DIR / "measure_reconciliation.csv", index=False, lineterminator="\n")
    print(f"reconciliation: {int(rec['match'].sum())} of {len(pdv)} rows match -> reports/measure_reconciliation.csv")
    for p in problems:
        print("  " + p)
    check(not problems, f"{len(problems)} problem(s) - see above")
    print("All rows match (assignment tolerance, and within 1e-9 relative).")


if __name__ == "__main__":
    main()
