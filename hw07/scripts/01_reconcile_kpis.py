"""
01_reconcile_kpis.py - HW7 Part D: reconcile the dashboard's 2024 KPIs to pandas.

    python hw07/scripts/01_reconcile_kpis.py
    python hw07/scripts/01_reconcile_kpis.py --self-test   # prove the checks fail on damaged inputs

This extends the Assignment 6 script (hw06/scripts/01_reconcile_measures.py): it imports
that script's loader and its DAX-style measure functions (last snapshot per slice,
SAMEPERIODLASTYEAR, DAX BLANK rules, TOPN over the clients in the filter) and adds
    - the new measure  Market Change = ( [Ending AUM] - [Ending AUM LY] ) - [Net Flows]
    - a region filter (dim_advisor[region], which reaches every fact through advisor_id)

Input:  hw06/data/                      the eight Wildcat Capital Clean CSVs (same source as Assignment 6)
        hw07/reports/powerbi_values.csv  measure, slice, value - read from Power BI (DAX query view)
        hw07/data/growth_extract.csv     built by 00_make_extract.py (for the extract check)
Output: hw07/reports/kpi_reconciliation.csv  measure, slice, powerbi_value, pandas_value, abs_diff, match
        hw07/reports/extract_check.csv       2024 extract rows summed to tier / region vs the same rows above
        hw07/reports/extract_cell_check.csv  all 75 extract cells x 4 columns vs the Assignment 6 measure logic

Reconciled, all for 2024:
    Page 1 cards at the firm level   Ending AUM, AUM YoY %, Net Flows, Market Change, Organic Growth Rate
                                     (+ Ending AUM LY, the base of YoY and organic growth)
    the flows / market split         Net Flows, Market Change (+ Ending AUM, Ending AUM LY) for each tier and region
    Page 2 cards for one tier        UHNW: Ending AUM, Ending Clients, Avg AUM per Client, Fee Yield (bps),
                                     AUM-Weighted Alpha, Alpha Signal
Matching uses the Assignment 6 rules: $0.01 for currency, 0.0001 for ratios, plus 1e-9 relative
agreement, exact counts and text, and a blank only where one is expected (none are expected here).
"""

import importlib.util
import sys
from pathlib import Path

import numpy as np
import pandas as pd

REPO = Path(__file__).resolve().parents[2]
HW7 = REPO / "hw07"
REPORTS = HW7 / "reports"

# --- reuse the Assignment 6 script ------------------------------------------------------
_spec = importlib.util.spec_from_file_location("a6", REPO / "hw06" / "scripts" / "01_reconcile_measures.py")
a6 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(a6)
check, dsub, div, fmt = a6.check, a6.dsub, a6.div, a6.fmt

YEAR = 2024
PAGE2_TIER = "UHNW"
TIERS = ["HNW", "Retail", "UHNW"]
PAGE1_CARDS = ["Ending AUM", "AUM YoY %", "Ending AUM LY", "Net Flows", "Market Change", "Organic Growth Rate"]
SPLIT = ["Net Flows", "Market Change", "Ending AUM", "Ending AUM LY"]
PAGE2_CARDS = ["Ending AUM", "Ending Clients", "Avg AUM per Client", "Fee Yield (bps)",
               "AUM-Weighted Alpha", "Alpha Signal"]

# Market Change is in dollars; everything else keeps the Assignment 6 classification
a6.CURRENCY = set(a6.CURRENCY) | {"Market Change"}
a6.ALLOWED_BLANKS = set()          # every 2024 value must exist


def with_region(m, region):
    """A region filter on dim_advisor reaches every fact through the fact's own advisor_id; keep only those rows.
    Verified in hw07.pbix (Model view / pbixray): fact_transactions, fact_portfolio_snapshot and fact_fees each have
    an active advisor_id -> dim_advisor relationship, and there is no dim_client -> dim_advisor relationship, so
    dim_client is not filtered by region and TOPN still sees every client.
    Note: in this data no client ever changes advisor (fact advisor_id always equals dim_client.advisor_id), so the
    numbers would be the same through dim_client; the data alone cannot tell the two paths apart."""
    if region is None:
        return m
    advisors = set(m["advisor_region"][m["advisor_region"] == region].index)
    out = dict(m)
    for k in ("snap", "fees", "tx"):
        out[k] = m[k][m[k]["advisor_id"].isin(advisors)]
    return out


def kpis(m, tier=None, region=None):
    mm = with_region(m, region)
    ctx = a6.Ctx(mm, year=YEAR, tier=tier)
    v = a6.measures(mm, ctx)
    v["Market Change"] = dsub(dsub(v["Ending AUM"], v["Ending AUM LY"]), v["Net Flows"])
    return v


def pandas_values(m):
    out = []

    def add(slice_name, names, **kw):
        v = kpis(m, **kw)
        for n in names:
            out.append({"measure": n, "slice": slice_name, "value": v[n]})

    add(f"year={YEAR}", PAGE1_CARDS)
    for tr in TIERS:
        add(f"tier={tr} ({YEAR})", SPLIT, tier=tr)
    for rg in sorted(m["advisor_region"].unique()):
        add(f"region={rg} ({YEAR})", SPLIT, region=rg)
    add(f"page2 tier={PAGE2_TIER} ({YEAR})", PAGE2_CARDS, tier=PAGE2_TIER)
    df = pd.DataFrame(out)
    check(not df.duplicated(["measure", "slice"]).any(), "a measure/slice is listed twice")
    for r in df.itertuples():
        check(r.value != "" and not (not isinstance(r.value, str) and pd.isna(r.value)),
              f"pandas {r.measure} / {r.slice} is blank")

    # the parts must add up to the firm: a check on the pandas side itself
    firm = df[df["slice"] == f"year={YEAR}"].set_index("measure")["value"]
    for dim in ("tier=", "region="):
        part = df[df["slice"].str.startswith(dim)]
        for meas in SPLIT:
            s = a6.dsum(part.loc[part["measure"] == meas, "value"].astype(float))
            check(abs(s - firm[meas]) < 0.005, f"{meas} by {dim[:-1]} does not add up to the firm total")
    return df


def read_extract():
    ex = pd.read_csv(HW7 / "data" / "growth_extract.csv")
    check(len(ex) == 75, f"growth_extract.csv has {len(ex)} rows, expected 75")
    return ex


def extract_check(rec, ex, regions):
    """2024 rows of the extract, summed to tier and to region, vs the Power BI values reconciled above.
    The source data and the extract are both in cents, so the $0.01 tolerance is enough here."""
    ex = ex[ex["year"] == YEAR]
    check(len(ex) == len(TIERS) * len(regions), f"the extract has {len(ex)} rows for {YEAR}, expected 15")
    check(ex[list(("ending_aum", "ending_aum_ly", "net_flows", "market_change"))].notna().all().all(),
          f"a {YEAR} extract cell is blank")
    check(set(ex["client_tier"]) == set(TIERS) and set(ex["region"]) == set(regions),
          "a tier or region is missing from the extract")
    cols = {"ending_aum": "Ending AUM", "ending_aum_ly": "Ending AUM LY",
            "net_flows": "Net Flows", "market_change": "Market Change"}
    pbi = rec.set_index(["measure", "slice"])["powerbi_value"]
    out = []
    for dim, prefix in (("client_tier", "tier"), ("region", "region")):
        g = ex.groupby(dim)[list(cols)].agg(lambda x: a6.dsum(x.astype(float)))
        check(len(g) == (len(TIERS) if prefix == "tier" else len(regions)), f"a {prefix} is missing")
        for key, row in g.iterrows():
            for col, meas in cols.items():
                pb = float(pbi[(meas, f"{prefix}={key} ({YEAR})")])
                diff = abs(row[col] - pb)
                out.append({"dimension": prefix, "member": key, "measure": meas,
                            "extract_sum": f"{row[col]:.2f}", "powerbi_value": fmt(meas, pb),
                            "abs_diff": f"{diff:.6f}", "match": diff <= a6.CURRENCY_TOL})
    out = pd.DataFrame(out)
    check(len(out) == 32, f"extract check has {len(out)} rows, expected 32")
    return out


def extract_cell_check(m, ex):
    """Every extract cell (year x tier x region) vs the Assignment 6 measure logic for the same filter.
    This tests all 75 cells and 2021-2023 as well, not only 2024 totals. For 2020 the extract is blank
    by design; the DAX-style value is shown next to it (Market Change = Ending AUM - Net Flows there)."""
    cols = {"ending_aum": "Ending AUM", "ending_aum_ly": "Ending AUM LY",
            "net_flows": "Net Flows", "market_change": "Market Change"}
    out = []
    for rg in sorted(m["advisor_region"].unique()):
        mm = with_region(m, rg)
        for r in ex[ex["region"] == rg].itertuples(index=False):
            ctx = a6.Ctx(mm, year=int(r.year), tier=r.client_tier)
            D, C = ctx.dates, ctx.clients
            end, ly = a6.ending_aum(mm, D, C), a6.ending_aum(mm, a6.shift_years(mm, D), C)
            nf = a6.net_flows(mm, D, C)
            dax = {"Ending AUM": end, "Ending AUM LY": ly, "Net Flows": nf,
                   "Market Change": dsub(dsub(end, ly), nf)}
            for col, meas in cols.items():
                e, d = getattr(r, col), dax[meas]
                if pd.isna(e):
                    # only 2020's prior-year columns may be blank in the extract
                    ok = int(r.year) == 2020 and col in ("ending_aum_ly", "market_change")
                    diff = np.nan
                else:
                    diff = abs(e - d)
                    ok = diff <= a6.CURRENCY_TOL
                out.append({"year": int(r.year), "client_tier": r.client_tier, "region": rg, "measure": meas,
                            "extract": "" if pd.isna(e) else f"{e:.2f}",
                            "dax_logic": "" if pd.isna(d) else f"{d:.2f}",
                            "abs_diff": "" if pd.isna(diff) else f"{diff:.6f}", "match": ok})
    out = pd.DataFrame(out)
    check(len(out) == 300, f"cell check has {len(out)} rows, expected 300 (75 cells x 4)")
    return out


def self_test(m, pdv, ex, regions):
    """Each damaged input must make the run fail."""
    good = pdv.assign(value=[v if isinstance(v, str) else repr(float(v)) for v in pdv["value"]])
    rec, problems = a6.compare(pdv, good)
    check(not problems and rec["match"].all(), "a perfect export does not reconcile")
    check(extract_check(rec, ex, regions)["match"].all(), "the real extract fails the extract check")
    i = good.index[(good["measure"] == "Market Change") & (good["slice"] == "tier=Retail (2024)")][0]
    _, problems = a6.compare(pdv, good.assign(value=good["value"].where(
        good.index != i, repr(float(good.at[i, "value"]) + 0.05))))
    check(problems, "self-test: a Market Change value off by $0.05 was accepted")
    print("  self-test ok: fails when a Power BI Market Change value is off by $0.05")

    j = ex.index[(ex["year"] == YEAR) & (ex["client_tier"] == "HNW") & (ex["region"] == "West")][0]
    cases = {
        "one 2024 extract cell off by $0.05": ex.assign(net_flows=ex["net_flows"].where(ex.index != j, ex.at[j, "net_flows"] + 0.05)),
        "a region's rows deleted from the extract": ex[ex["region"] != "Midwest"],
        "a 2024 extract cell blanked": ex.assign(ending_aum=ex["ending_aum"].where(ex.index != j)),
    }
    for name, bad in cases.items():
        try:
            caught = not extract_check(rec, bad, regions)["match"].all()
        except AssertionError:
            caught = True
        check(caught, f"self-test: the extract check did NOT fail on '{name}'")
        print(f"  self-test ok: the extract check fails on '{name}'")
    bad = ex.assign(market_change=ex["market_change"].where(ex.index != j, ex.at[j, "market_change"] - 0.05))
    check(not extract_cell_check(m, bad)["match"].all(), "self-test: the cell check did NOT fail on a damaged cell")
    print("  self-test ok: the cell check fails on one 2024 market_change cell off by $0.05")


def main():
    REPORTS.mkdir(exist_ok=True)
    m = a6.load()
    adv = pd.read_csv(a6.DATA_DIR / "dim_advisor.csv", dtype=str, keep_default_na=False)
    check(len(adv) == 25, f"dim_advisor: {len(adv)} rows, expected 25")
    check(adv["advisor_id"].is_unique, "dim_advisor.advisor_id is not unique")
    m["advisor_region"] = adv.set_index("advisor_id")["region"]
    for k in ("snap", "fees", "tx"):
        check(m[k]["advisor_id"].isin(m["advisor_region"].index).all(), f"{k}: an advisor_id is not in dim_advisor")

    pdv = pandas_values(m)
    print(f"pandas: {len(pdv)} values for {YEAR}")
    ex = read_extract()
    regions = sorted(m["advisor_region"].unique())

    if "--self-test" in sys.argv:
        self_test(m, pdv, ex, regions)
        print("Self-test passed: every damaged input makes the run fail.")
        return

    path = REPORTS / "powerbi_values.csv"
    check(path.exists(), f"missing {path}: export the Power BI values first")
    pbi = pd.read_csv(path, dtype=str, keep_default_na=False)
    check(list(pbi.columns) == ["measure", "slice", "value"], f"powerbi_values.csv columns are {list(pbi.columns)}")
    rec, problems = a6.compare(pdv, pbi)
    rec.to_csv(REPORTS / "kpi_reconciliation.csv", index=False, lineterminator="\n")
    print(f"reconciliation: {int(rec['match'].sum())} of {len(pdv)} rows match -> reports/kpi_reconciliation.csv")
    for p in problems:
        print("  " + p)
    check(not problems, f"{len(problems)} problem(s) - see above")

    ec = extract_check(rec, ex, regions)
    ec.to_csv(REPORTS / "extract_check.csv", index=False, lineterminator="\n")
    print(f"extract check: {int(ec['match'].sum())} of {len(ec)} tier/region sums match Power BI -> reports/extract_check.csv")
    check(ec["match"].all(), "the extract does not match the reconciled Power BI values")

    cc = extract_cell_check(m, ex)
    cc.to_csv(REPORTS / "extract_cell_check.csv", index=False, lineterminator="\n")
    print(f"cell check: {int(cc['match'].sum())} of {len(cc)} extract cells match the Assignment 6 measure logic "
          f"-> reports/extract_cell_check.csv")
    check(cc["match"].all(), "an extract cell does not match the measure logic")
    print("All rows match.")


if __name__ == "__main__":
    main()
