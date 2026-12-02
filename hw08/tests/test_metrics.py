"""Tests for wildcat/metrics.py against the verified Assignment 6 values (and the Assignment 7 reconciliation).

Run from the hw08/ folder:   pytest -q

Expected values come from hw06/reports/pandas_values.csv (Assignment 6, reconciled to Power BI)
and hw07/reports/kpi_reconciliation.csv (Assignment 7, reconciled to Power BI). Dollar values
must match to the cent; rates and ratios to 1e-9.
"""

import math

import pytest

from wildcat import data, metrics as m


@pytest.fixture(scope="module")
def monthly():
    """The monthly table, built once for every test in this file."""
    return data.build_monthly(data.load_tables())


@pytest.fixture(scope="module")
def y2024(monthly):
    return monthly[monthly["year"] == 2024]


def test_monthly_table_shape(monthly):
    """ICE 13 Checkpoint 2a: 60 months x 3 tiers x 25 advisors, no duplicate keys, no blanks."""
    assert len(monthly) == 4_500
    assert not monthly.duplicated(["month", "client_tier", "advisor_id"]).any()
    assert monthly.isna().sum().sum() == 0
    assert monthly["month"].min().strftime("%Y-%m-%d") == "2020-01-01"
    assert monthly["month"].max().strftime("%Y-%m-%d") == "2024-12-01"


def test_firm_2024_kpis(y2024):
    """ICE 13 Checkpoint 2b / Assignment 6: Ending AUM, Total Fees, Net Flows, Effective Fee Rate for 2024."""
    assert m.ending_aum(y2024) == pytest.approx(12_729_572_078.86, abs=0.01)
    assert m.total_fees(y2024) == pytest.approx(48_714_005.93, abs=0.01)
    assert m.net_flows(y2024) == pytest.approx(77_513_055.26, abs=0.01)
    assert m.effective_fee_rate_bps(y2024) == pytest.approx(45.5323199074, abs=1e-9)
    assert m.money(m.ending_aum(y2024)) == "$12.73B"
    assert m.money(m.total_fees(y2024)) == "$48.7M"
    assert f"{m.effective_fee_rate_bps(y2024):.1f}" == "45.5"


def test_growth_split_2024(monthly):
    """Assignment 7: Market Change = (Ending AUM - Ending AUM LY) - Net Flows; Organic Growth = Net Flows / Ending AUM LY."""
    g = m.growth_split(monthly, 2024)
    assert g["ending_aum_ly"] == pytest.approx(10_644_971_737.00, abs=0.01)
    assert g["aum_yoy"] == pytest.approx(0.1958295798, abs=1e-9)
    assert g["market_change"] == pytest.approx(2_007_087_286.60, abs=0.01)
    assert g["organic_growth"] == pytest.approx(0.0072816591, abs=1e-9)
    assert g["aum_change"] == pytest.approx(g["net_flows"] + g["market_change"], abs=0.01)


def test_segment_uhnw_2024(monthly):
    """One segment (Assignment 7, Page 2, UHNW 2024): Ending AUM, clients, AUM per client, fee yield, weighted alpha, signal."""
    uhnw = monthly[monthly["client_tier"] == "UHNW"]
    cur = uhnw[uhnw["year"] == 2024]
    assert m.ending_aum(cur) == pytest.approx(9_647_598_426.64, abs=0.01)
    assert m.ending_clients(cur) == 244
    assert m.ending_aum(cur) / m.ending_clients(cur) == pytest.approx(39_539_337.81409836, abs=0.01)
    assert m.fee_yield_bps(cur) == pytest.approx(36.14221284927199, abs=1e-9)
    assert m.weighted_alpha(cur) == pytest.approx(0.014096625252727844, abs=1e-12)
    assert m.alpha_signal(m.weighted_alpha(cur)) == "In line"
    g = m.growth_split(uhnw, 2024)
    assert g["net_flows"] == pytest.approx(8_101_601.39, abs=0.01)
    assert g["market_change"] == pytest.approx(1_572_474_887.34, abs=0.01)


def test_segment_region_northeast_2024(monthly):
    """One region (Assignment 7 reconciliation, Northeast 2024) and ICE 13 Checkpoint 5."""
    ne = monthly[monthly["region"] == "Northeast"]
    cur = ne[ne["year"] == 2024]
    g = m.growth_split(ne, 2024)
    assert g["ending_aum"] == pytest.approx(4_530_738_631.38, abs=0.01)
    assert g["net_flows"] == pytest.approx(32_200_393.44, abs=0.01)
    assert g["market_change"] == pytest.approx(703_081_496.10, abs=0.01)
    assert f"{m.effective_fee_rate_bps(cur):.1f}" == "46.2"


def test_trap_ending_aum_is_not_the_sum_of_monthly_aum(y2024):
    """Trap: adding 12 monthly balances gives $135.46B for 2024; Ending AUM must be the last month only ($12.73B)."""
    naive = y2024["ending_aum"].sum()
    assert naive == pytest.approx(135_459_843_783.73, abs=0.01)
    assert m.ending_aum(y2024) != pytest.approx(naive)
    assert m.ending_aum(y2024) == pytest.approx(y2024.loc[y2024["month"] == y2024["month"].max(), "ending_aum"].sum())


def test_first_year_has_no_prior_year(monthly):
    """2020 is the first year: no Ending AUM LY, so YoY, Market Change and Organic Growth are NaN (not 0); money() shows n/a."""
    g = m.growth_split(monthly, 2020)
    assert g["ending_aum"] == pytest.approx(8_130_190_789.37, abs=0.01)
    for key in ("ending_aum_ly", "aum_yoy", "aum_change", "market_change", "organic_growth"):
        assert math.isnan(g[key]), key
    assert g["net_flows"] != 0          # flows exist in 2020; only the prior-year comparisons are missing
    assert m.money(g["market_change"]) == "n/a"


def test_negative_market_change_2022_and_money_format(monthly):
    """2022: AUM fell, so Market Change is negative; money() puts the sign first."""
    g = m.growth_split(monthly, 2022)
    assert g["market_change"] == pytest.approx(-777_716_973.41, abs=0.01)
    assert m.money(g["market_change"]) == "-$777.7M"
    assert m.money(-1_200_000) == "-$1.2M"
    assert m.money(float("nan")) == "n/a"
    assert m.money(None) == "n/a"
    # the unit is chosen after rounding: no "$1000K" or "$1000.0M" just below a boundary
    assert m.money(999_999) == "$1.0M"
    assert m.money(999_960_000) == "$1.00B"
    assert m.money(999.6) == "$1K"


def test_weighted_alpha_excludes_suspect_returns(y2024):
    """Firm 2024 AUM-weighted alpha matches Assignment 6 (suspect returns excluded) and differs from the all-rows weighting."""
    assert m.weighted_alpha(y2024) == pytest.approx(0.0144799468, abs=1e-10)
    last = y2024[y2024["month"] == y2024["month"].max()]
    # alpha_den leaves out suspect rows, so it is smaller than the month's total AUM
    assert last["alpha_den"].sum() < last["ending_aum"].sum()
    assert m.alpha_signal(0.02) == "Outperforming"
    assert m.alpha_signal(-0.02) == "Lagging"
    assert m.alpha_signal(float("nan")) == "n/a"


def test_fee_yield_2024(y2024):
    """Assignment 6: Fee Yield 2024 = fees x 12 x 10,000 / sum of monthly AUM = 43.15 bps (lower than the 45.53 bps fee rate)."""
    assert m.fee_yield_bps(y2024) == pytest.approx(43.1543441090, abs=1e-9)
    assert m.ending_clients(y2024) == 2_325


def test_tier_and_region_splits_add_up_to_the_firm(monthly):
    """Net flows and Market Change by tier, and by region, add up to the firm totals (no row lost or counted twice)."""
    firm = m.growth_split(monthly, 2024)
    for by in ("client_tier", "region"):
        parts = m.split_by(monthly, 2024, by)
        assert parts["net_flows"].sum() == pytest.approx(firm["net_flows"], abs=0.01)
        assert parts["market_change"].sum() == pytest.approx(firm["market_change"], abs=0.01)


def test_split_title_matches_the_power_bi_measure(monthly):
    """split_title() returns the same text as the Assignment 7 [Split Title] DAX measure (Power BI test results, 30 Nov)."""
    assert m.split_title(m.growth_split(monthly, 2024), 2024) == "Market change drove 96% of 2024 AUM growth"
    assert m.split_title(m.growth_split(monthly, 2022), 2022) == \
        "Market change drove all of the 2022 AUM decline despite net inflows"
    assert m.split_title(m.growth_split(monthly, 2020), 2020) == \
        "No 2019 AUM on record, so the 2020 change can't be split"
    retail = monthly[monthly["client_tier"] == "Retail"]
    assert m.split_title(m.growth_split(retail, 2023), 2023) == \
        "Net inflows drove all of 2023 AUM growth despite market losses"
    assert m.split_title(m.growth_split(retail, 2024), 2024) == "Net inflows drove 52% of 2024 AUM growth"


def test_numbers_in_the_audited_summary(monthly):
    """Every number in claude/audited_summary.md that is not covered by a test above (2024, all tiers and regions)."""
    firm = m.growth_split(monthly, 2024)
    assert f"{firm['market_change'] / firm['aum_change']:.1%}" == "96.3%"
    assert f"{firm['net_flows'] / firm['aum_change']:.1%}" == "3.7%"
    uhnw = m.growth_split(monthly[monthly["client_tier"] == "UHNW"], 2024)
    assert m.money(uhnw["aum_change"]) == "$1.58B"
    assert f"{uhnw['aum_change'] / firm['aum_change']:.1%}" == "75.8%"
    retail = m.growth_split(monthly[monthly["client_tier"] == "Retail"], 2024)
    assert f"{retail['net_flows'] / retail['aum_change']:.1%}" == "51.6%"
    regions = m.split_by(monthly, 2024, "region")
    assert regions.iloc[0]["region"] == "Northeast"
    assert m.money(regions.iloc[0]["aum_change"]) == "$735.3M"
    # advisors: fee-rate range and the only advisor more than 5 bps above the firm rate
    cur = monthly[monthly["year"] == 2024]
    board = m.advisor_scorecard(cur, m.effective_fee_rate_bps(cur))
    assert f"{board['fee_rate_bps'].min():.1f}" == "42.1" and f"{board['fee_rate_bps'].max():.1f}" == "53.8"
    above = board[board["flag"] == "Above firm"]
    assert above["advisor"].tolist() == ["Jeffrey Lawrence"] and above["region"].tolist() == ["Southeast"]
    assert f"{m.weighted_alpha(cur):.2%}" == "1.45%"


def test_share_of_clients_beating_their_benchmark():
    """62% of clients beat their benchmark in 2024: year-end snapshots, clients with a suspect return in ANY month
    of 2024 excluded (the Client Explorer default)."""
    snaps = data.client_snapshots(data.load_tables())
    y = snaps[snaps["year"] == 2024]
    suspect_in_year = y.groupby("client_id")["is_return_suspect"].max()
    year_end = y[y["month"] == y["month"].max()]
    book = year_end[year_end["client_id"].map(suspect_in_year) == 0]
    assert len(book) == 2_151
    assert m.share_beating_benchmark(book) == pytest.approx(1_329 / 2_151)
    assert f"{m.share_beating_benchmark(book):.0%}" == "62%"
    assert math.isnan(m.share_beating_benchmark(book.iloc[0:0]))
