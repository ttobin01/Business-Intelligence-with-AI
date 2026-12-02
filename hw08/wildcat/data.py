"""Data layer for the Wildcat Capital Insights app (extended from ICE 13 wildcat_data.py).

load_tables() reads the six CSVs once; build_monthly() and client_snapshots() turn ~300K raw
rows into the two small tables the pages use. streamlit_app.py caches all three with
@st.cache_data, so no page ever reads a raw CSV.

Business rule: AUM is a balance. It is summed across clients within one month here,
and never across months (metrics.ending_aum() picks the last month).
"""

from pathlib import Path

import pandas as pd

# data.py sits in hw08/wildcat/, so the data folder is one level up: hw08/data/wildcat.
DATA_DIR = Path(__file__).resolve().parent.parent / "data" / "wildcat"

# The six files the app uses, and which columns in each are dates.
TABLE_DATE_COLUMNS = {
    "dim_client": [],
    "dim_advisor": [],
    "dim_benchmark": [],
    "fact_portfolio_snapshot": ["snapshot_date"],
    "fact_fees": ["fee_date"],
    "fact_transactions": ["txn_date"],
}

KEYS = ["month", "client_tier", "advisor_id"]


def load_tables():
    """Read the six CSVs (dates as dates) into a dict keyed by file name, and add advisor = first + last name."""
    tables = {}
    for name, date_cols in TABLE_DATE_COLUMNS.items():
        path = DATA_DIR / f"{name}.csv"
        if not path.exists():
            raise FileNotFoundError(f"{path} not found: the six Wildcat CSVs belong in hw08/data/wildcat/")
        tables[name] = pd.read_csv(path, parse_dates=date_cols)

    advisors = tables["dim_advisor"]
    advisors["advisor"] = advisors["first_name"] + " " + advisors["last_name"]
    return tables


def build_monthly(tables):
    """One row per month x client_tier x advisor_id (4,500 rows) with AUM, clients, fees, fee basis, net flows and the alpha parts."""
    client_tier = tables["dim_client"][["client_id", "client_tier"]]

    # a. Snapshots -> ending AUM, number of clients, and the two parts of the AUM-weighted alpha.
    #    Suspect returns (is_return_suspect = 1) count in AUM but not in the alpha parts.
    snap = tables["fact_portfolio_snapshot"].merge(client_tier, on="client_id", how="left")
    snap["month"] = snap["snapshot_date"]
    clean = snap["is_return_suspect"] == 0
    snap["alpha_num"] = (snap["aum"] * snap["active_alpha_ytd"]).where(clean, 0.0)
    snap["alpha_den"] = snap["aum"].where(clean, 0.0)
    snap_monthly = snap.groupby(KEYS, as_index=False).agg(
        ending_aum=("aum", "sum"),
        clients=("client_id", "nunique"),
        alpha_num=("alpha_num", "sum"),
        alpha_den=("alpha_den", "sum"),
    )

    # b. Fees -> total fees and the AUM they were charged on.
    fees = tables["fact_fees"].merge(client_tier, on="client_id", how="left")
    fees["month"] = fees["fee_date"]
    fee_monthly = fees.groupby(KEYS, as_index=False).agg(
        fees=("amount", "sum"),
        fee_basis=("aum_basis", "sum"),
    )

    # c. Transactions -> net flows (deposits minus withdrawals only), daily rolled to the 1st of the month.
    txn = tables["fact_transactions"]
    txn = txn[txn["txn_type"].isin(["Deposit", "Withdrawal"])].copy()
    txn = txn.merge(client_tier, on="client_id", how="left")
    txn["month"] = txn["txn_date"].dt.to_period("M").dt.to_timestamp()
    txn["signed_amount"] = txn["amount"].where(txn["txn_type"] == "Deposit", -txn["amount"])
    flow_monthly = txn.groupby(KEYS, as_index=False).agg(net_flows=("signed_amount", "sum"))

    # d. Combine a, b and c; keep every row that appears in any of them; missing numbers become 0.
    monthly = (
        snap_monthly
        .merge(fee_monthly, on=KEYS, how="outer")
        .merge(flow_monthly, on=KEYS, how="outer")
    )
    number_cols = ["ending_aum", "clients", "alpha_num", "alpha_den", "fees", "fee_basis", "net_flows"]
    monthly[number_cols] = monthly[number_cols].fillna(0)
    monthly["clients"] = monthly["clients"].astype(int)

    advisors = tables["dim_advisor"][["advisor_id", "advisor", "region"]]
    monthly = monthly.merge(advisors, on="advisor_id", how="left")
    monthly["year"] = monthly["month"].dt.year

    columns = [
        "month", "year", "client_tier", "advisor_id", "advisor", "region",
        "ending_aum", "clients", "fees", "fee_basis", "net_flows", "alpha_num", "alpha_den",
    ]
    return monthly[columns].sort_values(KEYS).reset_index(drop=True)


def client_snapshots(tables):
    """One row per client per month: the snapshot plus client name, tier, risk profile, advisor, region and benchmark name."""
    clients = tables["dim_client"][["client_id", "first_name", "last_name", "client_tier", "risk_profile", "is_active"]].copy()
    clients["client"] = clients["first_name"] + " " + clients["last_name"]
    advisors = tables["dim_advisor"][["advisor_id", "advisor", "region"]]
    bench = tables["dim_benchmark"][["benchmark_id", "name"]].rename(columns={"name": "benchmark"})

    snap = tables["fact_portfolio_snapshot"][[
        "snapshot_date", "client_id", "advisor_id", "benchmark_id", "aum",
        "return_ytd", "benchmark_return_ytd", "active_alpha_ytd", "is_return_suspect",
    ]]
    out = (
        snap.merge(clients.drop(columns=["first_name", "last_name"]), on="client_id", how="left")
        .merge(advisors, on="advisor_id", how="left")      # the advisor on the snapshot row, as in the Power BI model
        .merge(bench, on="benchmark_id", how="left")
        .rename(columns={"snapshot_date": "month"})
    )
    out["year"] = out["month"].dt.year
    columns = [
        "month", "year", "client_id", "client", "client_tier", "risk_profile", "is_active",
        "advisor_id", "advisor", "region", "benchmark", "aum",
        "return_ytd", "benchmark_return_ytd", "active_alpha_ytd", "is_return_suspect",
    ]
    return out[columns].sort_values(["client_id", "month"]).reset_index(drop=True)
