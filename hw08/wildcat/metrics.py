"""KPI functions for the Wildcat Capital Insights app. No Streamlit code in this file.

Each KPI takes an already-filtered monthly table (from data.build_monthly) and returns one number,
the same definition as the Assignment 6 DAX measure behind the Assignment 7 Power BI report.

Business rules (unchanged from ICE 13):
- AUM is a balance: the last month in the selection, never summed across months.
- Fees and flows are summed. Net flows = Deposits - Withdrawals only.
- Rates are recomputed from sums, never averaged across rows.
- The first year (2020) has no prior year: prior-year comparisons are NaN, not 0.
"""

import math

import pandas as pd

NAN = float("nan")

# Alpha Signal thresholds (same as the Assignment 6 / 7 measure): +/- 2 percentage points.
ALPHA_OUTPERFORM = 0.02
ALPHA_LAG = -0.02

# Advisor scorecard flag: a fee rate more than 5 bps above or below the firm rate.
GAP_FLAG_BPS = 5.0


def _last_month(df):
    """The last month in df that has AUM above 0, or None if there is none."""
    with_aum = df[df["ending_aum"] > 0]
    return None if with_aum.empty else with_aum["month"].max()


def _isnan(x):
    return x is None or (isinstance(x, float) and math.isnan(x))


# ---------------------------------------------------------------------------
# KPIs from ICE 13
# ---------------------------------------------------------------------------

def ending_aum(df):
    """Sum of ending_aum in the last month of df that has AUM above 0 (a balance: never summed across months); 0 if none."""
    last = _last_month(df)
    if last is None:
        return 0.0
    return float(df.loc[df["month"] == last, "ending_aum"].sum())


def total_fees(df):
    """Sum of fee dollars in df."""
    return float(df["fees"].sum())


def net_flows(df):
    """Sum of net flows in df (deposits minus withdrawals only)."""
    return float(df["net_flows"].sum())


def effective_fee_rate_bps(df):
    """Fees x 12 x 10,000 / fee basis (aum_basis), recomputed from sums; NaN if the fee basis is 0."""
    basis = df["fee_basis"].sum()
    if basis == 0:
        return NAN
    return float(df["fees"].sum() * 12 * 10_000 / basis)


def money(x):
    """Format dollars as $12.73B, $48.7M, $512K or $950, with the sign first (-$1.2M) and NaN/None as n/a."""
    if _isnan(x):
        return "n/a"
    sign = "-" if x < 0 else ""
    x = abs(x)
    # choose the unit AFTER rounding, so 999,999 shows as $1.0M (not $1000K)
    if round(x / 1e9, 2) >= 1:
        return f"{sign}${x / 1e9:.2f}B"
    if round(x / 1e6, 1) >= 1:
        return f"{sign}${x / 1e6:.1f}M"
    if round(x / 1e3) >= 1:
        return f"{sign}${x / 1e3:.0f}K"
    return f"{sign}${x:.0f}"


# ---------------------------------------------------------------------------
# New KPIs for Assignment 8
# ---------------------------------------------------------------------------

def ending_clients(df):
    """Number of clients with a snapshot in the last month of df that has AUM (a balance, like Ending AUM); 0 if none."""
    last = _last_month(df)
    if last is None:
        return 0
    return int(df.loc[df["month"] == last, "clients"].sum())


def fee_yield_bps(df):
    """Fees x 12 x 10,000 / sum of monthly AUM in df (revenue per dollar managed); NaN if there is no AUM."""
    aum = df["ending_aum"].sum()
    if aum == 0:
        return NAN
    return float(df["fees"].sum() * 12 * 10_000 / aum)


def pct_change(cur, prev):
    """cur / prev - 1; NaN if prev is missing or 0 (no prior year)."""
    if _isnan(prev) or _isnan(cur) or prev == 0:
        return NAN
    return cur / prev - 1


def growth_split(df, year):
    """For one year of df (all years of a segment): Ending AUM, Ending AUM LY, AUM YoY %, Net Flows, Market Change, Organic Growth Rate.

    Market Change = (Ending AUM - Ending AUM LY) - Net Flows; Organic Growth Rate = Net Flows / Ending AUM LY.
    The first year has no prior year, so Ending AUM LY and everything built on it are NaN.
    """
    cur = df[df["year"] == year]
    prev = df[df["year"] == year - 1]
    end = ending_aum(cur) if _last_month(cur) is not None else NAN
    ly = ending_aum(prev) if _last_month(prev) is not None else NAN
    flows = net_flows(cur)
    if _isnan(ly) or _isnan(end):
        change = market = organic = NAN
    else:
        change = end - ly
        market = change - flows
        organic = flows / ly if ly != 0 else NAN
    return {
        "ending_aum": end,
        "ending_aum_ly": ly,
        "aum_yoy": pct_change(end, ly),
        "aum_change": change,
        "net_flows": flows,
        "market_change": market,
        "organic_growth": organic,
    }


def weighted_alpha(df):
    """AUM-weighted active alpha (YTD) at the last month of df: sum of alpha_num / sum of alpha_den; suspect returns excluded; NaN if none."""
    last = _last_month(df)
    if last is None:
        return NAN
    at_last = df[df["month"] == last]
    den = at_last["alpha_den"].sum()
    if den == 0:
        return NAN
    return float(at_last["alpha_num"].sum() / den)


def alpha_signal(alpha):
    """'Outperforming' if alpha >= +2%, 'Lagging' if alpha <= -2%, otherwise 'In line'; 'n/a' if alpha is NaN."""
    if _isnan(alpha):
        return "n/a"
    if alpha >= ALPHA_OUTPERFORM:
        return "Outperforming"
    if alpha <= ALPHA_LAG:
        return "Lagging"
    return "In line"


# ---------------------------------------------------------------------------
# Small tables built from the KPI functions above (still no Streamlit)
# ---------------------------------------------------------------------------

def aum_trend(df):
    """Total AUM per month in df: summed across tiers and advisors WITHIN each month only."""
    return df.groupby("month", as_index=False)["ending_aum"].sum()


def split_by(df, year, by):
    """growth_split() for each value of column `by` (e.g. client_tier or region), largest AUM change first."""
    rows = []
    for key, part in df.groupby(by):
        g = growth_split(part, year)
        rows.append({by: key, **g})
    out = pd.DataFrame(rows)
    return out.sort_values("aum_change", ascending=False, na_position="last").reset_index(drop=True)


def gap_flag(gap_bps):
    """'Above firm' if the fee-rate gap is more than +5 bps, 'Below firm' if less than -5 bps, else 'In line'; 'n/a' if NaN."""
    if _isnan(gap_bps):
        return "n/a"
    if gap_bps > GAP_FLAG_BPS:
        return "Above firm"
    if gap_bps < -GAP_FLAG_BPS:
        return "Below firm"
    return "In line"


def advisor_scorecard(cur, firm_rate_bps):
    """One row per advisor in cur (one year): Ending AUM, clients, effective fee rate, gap vs the firm rate (bps) and a flag."""
    rows = []
    for (advisor_id, advisor, region), part in cur.groupby(["advisor_id", "advisor", "region"]):
        rate = effective_fee_rate_bps(part)
        gap = rate - firm_rate_bps if not (_isnan(rate) or _isnan(firm_rate_bps)) else NAN
        rows.append({
            "advisor_id": advisor_id, "advisor": advisor, "region": region,
            "ending_aum": ending_aum(part), "clients": ending_clients(part),
            "fees": total_fees(part), "fee_rate_bps": rate,
            "gap_bps": gap, "flag": gap_flag(gap),
        })
    out = pd.DataFrame(rows)
    return out.sort_values("ending_aum", ascending=False).reset_index(drop=True)


def split_title(g, year):
    """Insight title for the flows-vs-market split, the Python version of the Assignment 7 [Split Title] DAX measure."""
    end, ly, change = g["ending_aum"], g["ending_aum_ly"], g["aum_change"]
    flows = 0.0 if _isnan(g["net_flows"]) else g["net_flows"]
    market = g["market_change"]
    if _isnan(end):
        return f"No AUM snapshots for {year}"
    if _isnan(ly):
        return f"No {year - 1} AUM on record, so the {year} change can't be split"
    if change == 0:
        return f"{year} AUM finished level with {year - 1}"
    change_text = f"{year} AUM growth" if change > 0 else f"the {year} AUM decline"
    market_leads = abs(market) >= abs(flows)
    lead = "Market change" if market_leads else ("Net inflows" if flows > 0 else "Net outflows")
    if flows * market < 0:
        if market_leads:
            offset = "net inflows" if flows > 0 else "net outflows"
        else:
            offset = "market gains" if market > 0 else "market losses"
        return f"{lead} drove all of {change_text} despite {offset}"
    share = (market if market_leads else flows) / change
    return f"{lead} drove {share:.0%} of {change_text}"


def share_beating_benchmark(snapshots):
    """Share of clients (rows of a client-snapshot table, one per client) whose active alpha YTD is above 0; NaN if none."""
    if len(snapshots) == 0:
        return NAN
    return float((snapshots["active_alpha_ytd"] > 0).mean())
