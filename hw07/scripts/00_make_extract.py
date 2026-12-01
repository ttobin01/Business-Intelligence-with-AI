"""
00_make_extract.py - HW7 Part A, item 5: a small aggregated extract for prototyping
the "markets vs new money" visuals with Claude, built in pandas (not from Power BI).

    python hw07/scripts/00_make_extract.py

Input:  hw06/data/   the eight Wildcat Capital Clean CSVs - the same source files the
                     Assignment 6 script (hw06/scripts/01_reconcile_measures.py) reads
Output: hw07/data/growth_extract.csv   one row per year x client tier x region (75 rows)

Columns
    year, client_tier, region      the grain (region = dim_advisor[region] of the advisor on each fact row,
                                   the same fact -> dim_advisor relationship the Power BI model uses)
    ending_aum      BALANCE  aum on the December snapshot of that year (dated 1 December, the last
                             snapshot of the year; this is what [Ending AUM] / LASTNONBLANK returns)
    ending_aum_ly   BALANCE  the same balance one year earlier; blank for the first year (2020)
    net_flows       FLOW     deposits - withdrawals dated in that calendar year ([Net Flows])
    market_change   FLOW     ending_aum - ending_aum_ly - net_flows ([Market Change]); blank for 2020.
                             Note: in Power BI, [Market Change] for 2020 is NOT blank. DAX treats the blank
                             [Ending AUM LY] as 0, so it returns ending AUM - net flows, a meaningless number.
                             That is why the report's year slicer leaves out 2020.

Every claim is checked with check(), which raises even under python -O.
"""

import math
from pathlib import Path

import numpy as np
import pandas as pd

REPO = Path(__file__).resolve().parents[2]
SOURCE_DIR = REPO / "hw06" / "data"
OUT = REPO / "hw07" / "data" / "growth_extract.csv"

ROWS = {"dim_advisor": 25, "dim_client": 2_500, "dim_date": 1_827,
        "fact_portfolio_snapshot": 129_547, "fact_transactions": 298_572}
TIERS = ["Retail", "HNW", "UHNW"]


def check(condition, message):
    """Raise if a claimed result does not hold (still runs under python -O)."""
    if not bool(condition):
        raise AssertionError(message)


def fsum(x):
    """Exact (correctly rounded) float sum: identical on every pandas version."""
    return math.fsum(x.tolist())


def load():
    t = {}
    for name, n in ROWS.items():
        path = SOURCE_DIR / f"{name}.csv"
        check(path.exists(), f"missing {path} - the Assignment 6 source CSVs belong in hw06/data/")
        df = pd.read_csv(path, dtype=str, keep_default_na=False)
        check(len(df) == n, f"{name}: {len(df)} rows, expected {n}")
        t[name] = df
    adv, cli = t["dim_advisor"], t["dim_client"]
    check(adv["advisor_id"].is_unique and cli["client_id"].is_unique, "dimension keys are not unique")
    region = adv.set_index("advisor_id")["region"]
    tier = cli.set_index("client_id")["client_tier"]
    check(set(tier) == set(TIERS), f"unexpected tiers {set(tier)}")
    calendar = set(t["dim_date"]["date"])

    snap = t["fact_portfolio_snapshot"].copy()
    snap["d"] = pd.to_datetime(snap["snapshot_date"], format="%Y-%m-%d", errors="raise")
    snap["aum"] = pd.to_numeric(snap["aum"], errors="raise")
    tx = t["fact_transactions"].copy()
    tx["d"] = pd.to_datetime(tx["txn_date"], format="%Y-%m-%d", errors="raise")
    tx["amount"] = pd.to_numeric(tx["amount"], errors="raise")
    check(set(tx["txn_type"]) == {"Buy", "Sell", "Dividend", "Deposit", "Withdrawal", "Advisory Fee"},
          "unexpected txn_type values (DAX compares text without case, pandas does not)")

    for df, col in ((snap, "snapshot_date"), (tx, "txn_date")):
        check(df[col].isin(calendar).all(), f"a {col} is outside dim_date, so Power BI would not see it")
        check(df["advisor_id"].isin(region.index).all(), "an advisor_id has no dim_advisor row")
        check(df["client_id"].isin(tier.index).all(), "a client_id has no dim_client row")
        df["region"] = df["advisor_id"].map(region)       # fact -> dim_advisor, as in the model
        df["client_tier"] = df["client_id"].map(tier)     # fact -> dim_client
        df["year"] = df["d"].dt.year
    check(snap["d"].dt.day.eq(1).all(), "a snapshot is not dated the 1st of the month")
    return snap, tx, sorted(region.unique())


def build(snap, tx, regions):
    years = sorted(snap["year"].unique())
    rows = []
    for y in years:
        for tr in TIERS:
            for rg in regions:
                cell = (snap["year"] == y) & (snap["client_tier"] == tr) & (snap["region"] == rg)
                s = snap[cell]
                check(not s.empty, f"no snapshots for {y} / {tr} / {rg}")
                last = s["d"].max()
                # the last snapshot in the cell must be the December one, so this balance is the same
                # one [Ending AUM] (LASTNONBLANK) shows for the cell in Power BI
                check(last.month == 12, f"{y} / {tr} / {rg}: last snapshot is {last:%Y-%m-%d}, not December")
                ending = fsum(s.loc[s["d"] == last, "aum"])

                prev = snap[(snap["year"] == y - 1) & (snap["client_tier"] == tr) & (snap["region"] == rg)]
                ending_ly = fsum(prev.loc[prev["d"] == prev["d"].max(), "aum"]) if not prev.empty else np.nan

                t = tx[(tx["year"] == y) & (tx["client_tier"] == tr) & (tx["region"] == rg)]
                # a cell with no deposits or withdrawals would be 0 here but BLANK in DAX
                check(t["txn_type"].isin(["Deposit", "Withdrawal"]).any(), f"{y} / {tr} / {rg}: no cash flows")
                flows = fsum(t.loc[t["txn_type"] == "Deposit", "amount"]) - fsum(t.loc[t["txn_type"] == "Withdrawal", "amount"])
                market = ending - ending_ly - flows if not np.isnan(ending_ly) else np.nan
                rows.append({"year": y, "client_tier": tr, "region": rg, "ending_aum": ending,
                             "ending_aum_ly": ending_ly, "net_flows": flows, "market_change": market})
    return pd.DataFrame(rows)


def validate(df, snap, tx):
    years = sorted(df["year"].unique())
    check(len(df) == 75 and len(years) == 5, f"expected 75 rows (5 years x 3 tiers x 5 regions), got {len(df)}")
    check(not df.duplicated(["year", "client_tier", "region"]).any(), "the grain is not unique")
    first = df["year"] == years[0]
    check(df.loc[first, ["ending_aum_ly", "market_change"]].isna().all().all(), "the first year should be blank")
    check(df.loc[~first].notna().all().all(), "a blank outside the first year")
    # balances: the cells of one year add up to the firm's December balance (never add across years)
    for y in years:
        firm_dec = fsum(snap.loc[snap["d"] == snap.loc[snap["year"] == y, "d"].max(), "aum"])
        check(abs(fsum(df.loc[df["year"] == y, "ending_aum"]) - firm_dec) < 0.005, f"{y}: cells do not add to firm AUM")
    # flows: every deposit and withdrawal lands in exactly one cell
    cash = tx[tx["txn_type"].isin(["Deposit", "Withdrawal"])]
    total_flows = fsum(cash.loc[cash["txn_type"] == "Deposit", "amount"]) - fsum(cash.loc[cash["txn_type"] == "Withdrawal", "amount"])
    check(abs(fsum(df["net_flows"]) - total_flows) < 0.005, "net flows by cell do not add to the firm total")
    # each cell's prior-year balance is that same cell's balance one year earlier
    prev = df.assign(year=df["year"] + 1).set_index(["year", "client_tier", "region"])["ending_aum"]
    later = df.loc[~first].set_index(["year", "client_tier", "region"])["ending_aum_ly"]
    check((later - prev.reindex(later.index)).abs().max() < 0.005, "ending_aum_ly != the cell's ending_aum a year earlier")
    # the identity that defines market_change (it holds by construction; kept as a guard against later edits)
    nf = df.loc[~first]
    check(((nf["ending_aum"] - nf["ending_aum_ly"] - nf["net_flows"] - nf["market_change"]).abs() < 1e-6).all(),
          "market_change != ending_aum - ending_aum_ly - net_flows")


def main():
    snap, tx, regions = load()
    df = build(snap, tx, regions)
    validate(df, snap, tx)
    out = df.copy()
    for c in ["ending_aum", "ending_aum_ly", "net_flows", "market_change"]:
        out[c] = [("" if pd.isna(v) else f"{v:.2f}") for v in out[c]]
    OUT.parent.mkdir(exist_ok=True)
    out.to_csv(OUT, index=False, lineterminator="\n")

    y = df[df["year"] == df["year"].max()]
    chg = y["ending_aum"].sum() - y["ending_aum_ly"].sum()
    print(f"Wrote {len(df)} rows -> {OUT.relative_to(REPO)}")
    print(f"{int(y['year'].iloc[0])} firm: ending AUM ${y['ending_aum'].sum():,.2f} | change ${chg:,.2f} = "
          f"net flows ${y['net_flows'].sum():,.2f} + market change ${y['market_change'].sum():,.2f}")
    print("All checks passed.")


if __name__ == "__main__":
    main()
