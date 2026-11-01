"""
01_star_checks.py - Proves the facts behind hw05/star_design.md (HW5 Parts A-C)
and produces the numbers to check the Power BI model against (Part D).

    python hw05/scripts/01_star_checks.py

Input:  the eight "Wildcat Capital Clean" CSVs, copied into hw05/data/
Output: hw05/reports/key_checks.csv           Part A - primary keys: present, unique, whole numbers
        hw05/reports/relationship_checks.csv  Part A - all 13 foreign keys (10 ID + 3 date),
                                              via the HW4 function check_referential_integrity()
        hw05/reports/grain_checks.csv         Part B - one row per <grain> is unique in each fact
        hw05/reports/measure_checks.csv       Part C - evidence for additive / semi- / non-additive
        hw05/reports/powerbi_expected.csv     Part D - row counts and values the model must show
        hw05/reports/reflection_checks.csv    Part F - numbers behind the three business questions

Every claim is checked with check(), which raises if it does not hold (even
under python -O), so the script stops instead of printing a wrong statement.
The tables are read as text (dtype=str, keep_default_na=False), as in HW4.
"""

import importlib.util
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HW_DIR = Path(__file__).resolve().parents[1]
REPO_DIR = HW_DIR.parent
DATA_DIR = HW_DIR / "data"
REPORTS_DIR = HW_DIR / "reports"

# Reuse the referential-integrity function built in HW4 (the assignment asks for it).
_spec = importlib.util.spec_from_file_location(
    "hw04_validate", REPO_DIR / "hw04" / "scripts" / "03_validate.py")
_hw04 = importlib.util.module_from_spec(_spec)
sys.path.insert(0, str(REPO_DIR / "hw04" / "scripts"))     # 03_validate imports wildcat_schema
_spec.loader.exec_module(_hw04)
check_referential_integrity = _hw04.check_referential_integrity


def check(condition, message):
    """Raise if a claimed result does not hold (still runs under python -O)."""
    if not bool(condition):
        raise AssertionError(message)


def num(s):
    """Text -> float; blank becomes NaN."""
    return pd.to_numeric(s.where(s.str.strip() != ""), errors="coerce")


def money(x):
    return f"${x:,.2f}"


# ---------------------------------------------------------------------------
# What the handout says (rows, columns) and what Part A concludes (type, PK)
# ---------------------------------------------------------------------------

TABLES = {
    #  name                        rows     cols  type          primary key
    "dim_advisor":             (25,      7,  "Dimension", "advisor_id"),
    "dim_benchmark":           (8,       4,  "Dimension", "benchmark_id"),
    "dim_client":              (2_500,  14,  "Dimension", "client_id"),
    "dim_date":                (1_827,  12,  "Dimension", "date_id"),
    "dim_security":            (500,     8,  "Dimension", "security_id"),
    "fact_fees":               (122_197, 8,  "Fact",      "fee_id"),
    "fact_portfolio_snapshot": (129_547, 14, "Fact",      "snapshot_id"),
    "fact_transactions":       (298_572, 10, "Fact",      "txn_id"),
}

CASH_TYPES = ["Deposit", "Withdrawal", "Advisory Fee"]       # no security involved
SECURITY_TYPES = ["Buy", "Sell", "Dividend"]                  # always about one security

# (child table, FK column, parent table, parent column, kind, rows that MUST have a key)
RELATIONSHIPS = [
    ("dim_client", "advisor_id", "dim_advisor", "advisor_id", "ID", None),
    ("dim_security", "benchmark_id", "dim_benchmark", "benchmark_id", "ID", None),
    ("fact_fees", "client_id", "dim_client", "client_id", "ID", None),
    ("fact_fees", "advisor_id", "dim_advisor", "advisor_id", "ID", None),
    ("fact_portfolio_snapshot", "client_id", "dim_client", "client_id", "ID", None),
    ("fact_portfolio_snapshot", "advisor_id", "dim_advisor", "advisor_id", "ID", None),
    ("fact_portfolio_snapshot", "benchmark_id", "dim_benchmark", "benchmark_id", "ID", None),
    ("fact_transactions", "client_id", "dim_client", "client_id", "ID", None),
    ("fact_transactions", "advisor_id", "dim_advisor", "advisor_id", "ID", None),
    ("fact_transactions", "security_id", "dim_security", "security_id", "ID",
     lambda df: df["txn_type"].isin(SECURITY_TYPES)),          # blank allowed on cash rows only
    ("fact_fees", "fee_date", "dim_date", "date", "date", None),
    ("fact_portfolio_snapshot", "snapshot_date", "dim_date", "date", "date", None),
    ("fact_transactions", "txn_date", "dim_date", "date", "date", None),
]

GRAINS = {
    "fact_fees": ["client_id", "fee_date"],
    "fact_portfolio_snapshot": ["client_id", "snapshot_date"],
}
# fact_transactions has no natural grain key (txn_id is just its primary key, already
# proven unique), so its grain is checked as "no two rows describe the same event":
# a full-row duplicate test on normalised values, in grain_checks().

# A key must be a positive whole number written canonically: no sign, no leading
# zeros, no spaces, no decimals. '045', ' 45', '-0' or '45.0' would all fail, so
# two spellings of one id can never pass as two keys (Power BI would merge them).
WHOLE = r"[1-9][0-9]*"
ISO_DATE = r"[0-9]{4}-[0-9]{2}-[0-9]{2}"


def strict_date(s, label):
    """Parse yyyy-mm-dd strictly: '2021-02-30', '12/01/2024' or a time part raise."""
    check(s.str.fullmatch(ISO_DATE).all(), f"{label} is not written as yyyy-mm-dd")
    try:
        return pd.to_datetime(s, format="%Y-%m-%d", errors="raise")
    except (ValueError, TypeError) as e:
        raise AssertionError(f"{label} holds an impossible date: {e}") from None


def load():
    t = {}
    for name, (rows, cols, _, _) in TABLES.items():
        path = DATA_DIR / f"{name}.csv"
        check(path.exists(), f"missing {path} - copy the Wildcat Capital Clean CSVs into hw05/data/")
        df = pd.read_csv(path, dtype=str, keep_default_na=False)
        check(df.shape == (rows, cols), f"{name}: shape {df.shape} differs from the handout ({rows}, {cols})")
        t[name] = df
    print(f"Loaded 8 tables from {DATA_DIR.relative_to(REPO_DIR)}/ - every shape matches the handout table.")
    return t


# ---------------------------------------------------------------------------
# Part A - primary keys
# ---------------------------------------------------------------------------

def key_checks(t):
    print("\n[Part A] Primary keys: present, unique, Whole Number")
    out = []
    for name, (rows, _, kind, pk) in TABLES.items():
        k = t[name][pk]
        blank = int((k.str.strip() == "").sum())
        dup = int(k.duplicated().sum())
        whole = bool(k.str.fullmatch(WHOLE).all())
        check(blank == 0 and dup == 0 and whole, f"{name}.{pk} is not a clean primary key")
        out.append({"table": name, "type": kind, "primary_key": pk, "rows": rows,
                    "distinct_keys": int(k.nunique()), "blank_keys": blank, "duplicate_keys": dup,
                    "all_whole_numbers": whole, "min": int(k.astype(int).min()), "max": int(k.astype(int).max())})
        print(f"  {name:24s} {pk:12s} {rows:>7,} rows = {k.nunique():>7,} distinct keys; 0 blank; whole numbers")

    # dim_date also has a unique business key, 'date' - the column the facts actually store
    d = t["dim_date"]
    check(d["date"].is_unique and d["date"].str.fullmatch(ISO_DATE).all(), "dim_date[date] is not a unique ISO date")
    span = strict_date(d["date"], "dim_date[date]")
    for flag in ["is_month_end", "is_quarter_end", "is_year_end", "is_trading_day"]:
        check(set(d[flag]) == {"0", "1"}, f"dim_date[{flag}] is not stored as 0/1")
    check(((span - span.min()).dt.days + 1).astype(str).equals(d["date_id"]), "date_id is not 1..N in date order")
    check(span.diff().dropna().dt.days.eq(1).all(), "dim_date has gaps")
    out.append({"table": "dim_date", "type": "Dimension", "primary_key": "date (business key)",
                "rows": len(d), "distinct_keys": int(d["date"].nunique()), "blank_keys": 0,
                "duplicate_keys": 0, "all_whole_numbers": False,
                "min": d["date"].min(), "max": d["date"].max()})
    print(f"  dim_date also has a unique business key 'date': {d['date'].min()} to {d['date'].max()}, "
          f"no gaps; date_id = 1..{len(d)} in date order")
    return pd.DataFrame(out)


# ---------------------------------------------------------------------------
# Part A - foreign keys (13 relationships) using the HW4 function
# ---------------------------------------------------------------------------

def relationship_checks(t):
    print("\n[Part A] Foreign keys: check_referential_integrity() on all 13 relationships")
    out = []
    unknown = set(t["fact_transactions"]["txn_type"]) - set(CASH_TYPES) - set(SECURITY_TYPES)
    check(not unknown, f"txn_type values that are neither cash nor security types: {unknown}")
    for child, col, parent, pcol, kind, required in RELATIONSHIPS:
        df = t[child]
        req = required(df) if required else True
        r = check_referential_integrity(df, col, t[parent], pcol, required=req)
        check(r["orphan_row_count"] == 0, f"{child}.{col}: {r['orphan_row_count']} orphan rows")
        check(r["required_null_rows"] == 0, f"{child}.{col}: blank where a key is required")
        check(r["dim_key_duplicates"] == 0 and r["dim_null_keys"] == 0, f"{parent}.{pcol} is not a unique key")
        if kind == "ID":
            # blank means exactly "" (no spaces, no NULL/NA tokens); anything else must be a canonical id,
            # so the HW4 function's lenient normalisation (NULL -> null, 45.0 -> 45) cannot hide a bad key
            ok = (df[col] == "") | df[col].str.fullmatch(WHOLE)
            check(ok.all(), f"{child}.{col} has a value that is neither empty nor a canonical whole number")
        out.append({"from_table": child, "fk_column": col, "to_table": parent, "to_column": pcol,
                    "kind": kind, "rows": r["rows"], "blank_keys": r["null_key_rows"],
                    "null_key_rate": round(r["null_key_rate"], 6), "matched_rows": r["matched_rows"],
                    "match_rate": r["match_rate"], "orphan_rows": r["orphan_row_count"],
                    "distinct_orphan_keys": r["distinct_orphan_keys"],
                    "parents_used": int(df.loc[df[col] != "", col].nunique()),
                    "parents_available": len(t[parent])})
        print(f"  {child + '.' + col:38s} -> {parent}[{pcol}]".ljust(80) +
              f"match {r['match_rate']:.2%} | orphans {r['orphan_row_count']} | blank {r['null_key_rows']:,}")

    # The blank security_ids are exactly the cash rows (structure, not a defect)
    tx = t["fact_transactions"]
    blank = tx["security_id"] == ""
    check(set(tx.loc[blank, "txn_type"]) == set(CASH_TYPES), "blank security_id on a non-cash row")
    check((blank == tx["txn_type"].isin(CASH_TYPES)).all(), "a cash row has a security_id")
    check(((tx["shares"] == "") == blank).all() and ((tx["price"] == "") == blank).all(),
          "shares/price are not blank exactly where security_id is blank")
    print(f"  fact_transactions.security_id is blank on exactly the {blank.sum():,} cash rows "
          f"({', '.join(f'{k} {v:,}' for k, v in tx.loc[blank, 'txn_type'].value_counts().items())}); "
          "shares and price are blank on the same rows")

    # Dates the facts store match dim_date[date], never dim_date[date_id]
    for child, col in [("fact_fees", "fee_date"), ("fact_portfolio_snapshot", "snapshot_date"),
                       ("fact_transactions", "txn_date")]:
        strict_date(t[child][col], f"{child}.{col}")
    print("  All three fact date columns hold valid calendar dates written yyyy-mm-dd (strict parse), the "
          "same values as dim_date[date]; no fact stores date_id")
    return pd.DataFrame(out)


def non_relationship_evidence(t):
    """Columns that LOOK like links but are not foreign keys (Part A notes, Part E)."""
    print("\n[Part A] Columns that look like links but are not foreign keys")
    c, d = t["dim_client"], t["dim_date"]
    in_cal = c["client_since"].isin(set(d["date"]))
    check(not in_cal.all(), "client_since unexpectedly fits inside dim_date")
    print(f"  dim_client.client_since: {c['client_since'].min()} to {c['client_since'].max()}; only "
          f"{in_cal.sum():,} of {len(c):,} fall inside dim_date ({d['date'].min()}..{d['date'].max()}) "
          "-> it cannot be a foreign key to dim_date (most values have no calendar row); a descriptive date")

    snap = t["fact_portfolio_snapshot"]
    acct = snap["client_id"].map(c.set_index("client_id")["primary_account_type"])
    check((acct == snap["account_type"]).all(), "snapshot account_type differs from the client's")
    check("529" in set(snap["account_type"]), "account_type has no '529' value")
    d529 = strict_date(snap["snapshot_date"], "fact_portfolio_snapshot.snapshot_date")
    check((snap["year"] == d529.dt.year.astype(str)).all() and (snap["month"] == d529.dt.month.astype(str)).all(),
          "snapshot year/month do not repeat snapshot_date")
    print("  fact_portfolio_snapshot.year and month repeat the parts of snapshot_date on every row (date parts, "
          "not keys); account_type holds the text code '529'")
    print(f"  fact_portfolio_snapshot.account_type equals dim_client.primary_account_type on all "
          f"{len(snap):,} rows -> a copied attribute, not a key (no account dimension exists)")

    sec = t["dim_security"]
    no_er = sec["expense_ratio_bps"] == ""
    check((no_er == (sec["is_etf"] == "False")).all(), "expense_ratio_bps blanks are not exactly the single stocks")
    print(f"  dim_security.expense_ratio_bps is blank on exactly the {int(no_er.sum())} single stocks "
          f"(is_etf = False); the {int((~no_er).sum())} ETFs all have one -> a rate attribute, never summed")

    # Two paths to dim_advisor: the fact's own advisor_id, and the client's advisor
    for f in ["fact_fees", "fact_portfolio_snapshot", "fact_transactions"]:
        df = t[f]
        via_client = df["client_id"].map(c.set_index("client_id")["advisor_id"])
        check((via_client == df["advisor_id"]).all(), f"{f}: advisor_id differs from the client's advisor")
    print("  advisor_id on every row of all three facts equals the client's advisor in dim_client "
          "(both paths to dim_advisor give the same answer today)")

    # The snapshot benchmark is fixed per client and follows risk_profile
    per_client = snap.groupby("client_id")["benchmark_id"].nunique()
    check(per_client.max() == 1, "a client has more than one snapshot benchmark")
    bm = snap.drop_duplicates("client_id").set_index("client_id")["benchmark_id"]
    by_risk = pd.crosstab(c.set_index("client_id").loc[bm.index, "risk_profile"], bm)
    check((by_risk.gt(0).sum(axis=1) == 1).all(), "risk_profile does not determine the benchmark")
    names = t["dim_benchmark"].set_index("benchmark_id")["name"]
    mapping = {rp: names[row.idxmax()] for rp, row in by_risk.iterrows()}
    print(f"  snapshot benchmark_id is fixed per client and follows risk_profile: "
          + "; ".join(f"{k} -> {v}" for k, v in mapping.items()))
    return mapping


# ---------------------------------------------------------------------------
# Part B - grain
# ---------------------------------------------------------------------------

def grain_checks(t):
    print("\n[Part B] Grain: the declared grain columns are unique in each fact")
    out = []
    for f, cols in GRAINS.items():
        df = t[f]
        dup = int(df.duplicated(cols).sum())
        check(dup == 0, f"{f}: grain {cols} is not unique ({dup} duplicates)")
        out.append({"fact_table": f, "grain_columns": " + ".join(cols), "rows": len(df),
                    "distinct_grain_values": int(len(df) - dup), "duplicates": dup})
        print(f"  {f:24s} grain ({' + '.join(cols)}): {len(df):,} rows, 0 duplicates")

    fees, snap, tx = t["fact_fees"], t["fact_portfolio_snapshot"], t["fact_transactions"]
    for name, col in [("fact_fees", "fee_date"), ("fact_portfolio_snapshot", "snapshot_date")]:
        check((t[name][col].str[8:] == "01").all(), f"{name}.{col} is not always the 1st")
    # fee_type never blank + (client_id, fee_date) unique => one fee row per client-month,
    # so the grain is the client-month, not "client-month per fee type"
    check(fees["fee_type"].str.strip().ne("").all(), "a fee row has no fee_type")
    months = fees["fee_date"].nunique()
    check(months == snap["snapshot_date"].nunique() == 60, "the facts do not cover 60 months")

    # fact_transactions: no two rows describe the same event. Values are normalised first
    # (numbers parsed, text stripped) so 100 vs 100.00 or a trailing space cannot hide a double load.
    norm = pd.DataFrame({c: tx[c].str.strip() for c in tx.columns if c != "txn_id"})
    for c in ["client_id", "advisor_id", "security_id", "shares", "price", "amount"]:
        norm[c] = num(tx[c]).round(6)
    full_dup = int(norm.duplicated().sum())
    check(full_dup == 0, "two transactions are identical apart from txn_id (after normalising values)")
    out.append({"fact_table": "fact_transactions",
                "grain_columns": "all columns except txn_id (numbers parsed, text stripped)",
                "rows": len(tx), "distinct_grain_values": len(tx) - full_dup, "duplicates": full_dup})
    print(f"  fact_transactions grain (one event): no two rows are identical apart from txn_id, after "
          f"normalising values -> {len(tx):,} distinct events, 0 duplicates")
    shared = tx.duplicated(["client_id", "txn_date"], keep=False)
    repeats = tx.duplicated(["client_id", "txn_date"])
    print(f"  fee_date and snapshot_date are always the 1st of the month ({months} months); fee_type is never "
          f"blank and client_id + fee_date is unique, so there is one fee row per client-month whatever its "
          f"type ({', '.join(f'{k} {v:,}' for k, v in fees['fee_type'].value_counts().items())})")
    print(f"  client + date is NOT the transaction grain: {int(shared.sum()):,} rows sit on a client-day that "
          f"has more than one transaction ({int(repeats.sum()):,} beyond the first of each such day)")
    return pd.DataFrame(out)


# ---------------------------------------------------------------------------
# Part C - evidence for each measure's additivity
# ---------------------------------------------------------------------------

def measure_checks(t):
    print("\n[Part C] Additivity evidence")
    fees, snap, tx = t["fact_fees"], t["fact_portfolio_snapshot"], t["fact_transactions"]
    rows = []

    def add(table, column, cls, evidence):
        rows.append({"table": table, "column": column, "classification": cls, "evidence": evidence})
        print(f"  {table}.{column} [{cls}]: {evidence}")

    amt, basis, bps = num(fees["amount"]), num(fees["aum_basis"]), num(fees["bps_charged"])
    recompute = (basis * bps / 120_000).round(2)
    check(((recompute - amt).abs() <= 0.011).all(), "fee amount != aum_basis x bps / 120,000")
    check(amt.notna().all() and (amt > 0).all(), "a fee amount is blank or not positive")
    add("fact_fees", "amount", "Additive",
        f"total {money(amt.sum())}; amount = round(aum_basis x bps_charged / 120,000, 2) on every row, "
        "so fees add up across clients, months and advisors")

    key = lambda df, d: df["client_id"] + "|" + df[d]
    snap_aum = pd.Series(num(snap["aum"]).values, index=key(snap, "snapshot_date"))
    matched = snap_aum.reindex(key(fees, "fee_date")).values
    check(not np.isnan(matched).any(), "a fee row has no snapshot for the same client-month")
    check((np.abs(basis.values - matched) <= 0.005).all(),
          "aum_basis differs from the snapshot aum for the same client-month (by more than half a cent)")
    dec = fees["fee_date"] == fees["fee_date"].max()
    add("fact_fees", "aum_basis", "Semi-additive",
        f"equals the snapshot aum for the same client-month on all {len(fees):,} rows (a balance): "
        f"{fees['fee_date'].max()} total {money(basis[dec].sum())} vs {money(basis.sum())} if summed over 60 months")

    weighted = amt.sum() * 12 * 10_000 / basis.sum()
    add("fact_fees", "bps_charged", "Non-additive",
        f"a rate: simple AVERAGE {bps.mean():.2f} bps vs AUM-weighted {weighted:.2f} bps; "
        f"summing gives {bps.sum():,.0f} 'bps', which means nothing")

    aum = num(snap["aum"])
    last = snap["snapshot_date"] == snap["snapshot_date"].max()
    check(aum.notna().all(), "blank aum")
    add("fact_portfolio_snapshot", "aum", "Semi-additive",
        f"{snap['snapshot_date'].max()} ending AUM {money(aum[last].sum())} across {int(last.sum()):,} clients "
        f"vs {money(aum.sum())} if summed over all 60 months")

    ret, bench, alpha = num(snap["return_ytd"]), num(snap["benchmark_return_ytd"]), num(snap["active_alpha_ytd"])
    check(((ret - (bench + alpha)).abs() <= 1e-5).all(), "return_ytd != benchmark + alpha")
    not_suspect = snap["is_return_suspect"] == "0"
    n_susp = int((last & ~not_suspect).sum())

    def avg_pair(x, mask):
        return x[mask].mean(), (x[mask] * aum[mask]).sum() / aum[mask].sum()

    r_all_s, r_all_w = avg_pair(ret, last)
    r_ok_s, r_ok_w = avg_pair(ret, last & not_suspect)
    add("fact_portfolio_snapshot", "return_ytd", "Non-additive",
        f"year-to-date ratio (= benchmark_return_ytd + active_alpha_ytd on every row); {snap['snapshot_date'].max()} "
        f"all {int(last.sum()):,} rows: simple average {r_all_s:.2%} vs AUM-weighted {r_all_w:.2%}; "
        f"excluding the {n_susp} is_return_suspect rows: simple {r_ok_s:.2%} vs AUM-weighted {r_ok_w:.2%}")
    per_bm_month = snap.groupby(["benchmark_id", "snapshot_date"])["benchmark_return_ytd"].nunique()
    check(per_bm_month.max() == 1, "a benchmark has two YTD returns in the same month")
    add("fact_portfolio_snapshot", "benchmark_return_ytd", "Non-additive",
        f"the benchmark's year-to-date return, identical for every client on that benchmark in a month "
        f"({len(per_bm_month)} benchmark-months): February YTD already contains January, so adding months "
        "double counts, and adding clients repeats the same index return")
    a_all_s, a_all_w = avg_pair(alpha, last)
    a_ok_s, a_ok_w = avg_pair(alpha, last & not_suspect)
    add("fact_portfolio_snapshot", "active_alpha_ytd", "Non-additive",
        f"difference of two YTD returns; {snap['snapshot_date'].max()} all rows: AUM-weighted {a_all_w:.2%} vs "
        f"simple {a_all_s:.2%}; excluding the {n_susp} is_return_suspect rows: AUM-weighted {a_ok_w:.2%} vs "
        f"simple {a_ok_s:.2%}")
    cash = num(snap["cash_pct"])
    check(cash.between(0, 1).all(), "cash_pct outside 0..1")
    add("fact_portfolio_snapshot", "cash_pct", "Non-additive",
        f"a share of each account (range {cash.min():.4f}-{cash.max():.4f}); weight by aum, never sum")

    tamt = num(tx["amount"])
    check((tamt > 0).all(), "a transaction amount is zero or negative")
    by_type = tamt.groupby(tx["txn_type"]).sum()
    net = by_type["Deposit"] - by_type["Withdrawal"]
    add("fact_transactions", "amount", "Additive",
        f"always positive (direction comes from txn_type); Deposits {money(by_type['Deposit'])} - "
        f"Withdrawals {money(by_type['Withdrawal'])} = net flows {money(net)}; mixing types in one total "
        f"({money(tamt.sum())}) means nothing")

    sh, pr = num(tx["shares"]), num(tx["price"])
    div = tx["txn_type"] == "Dividend"
    sec_rows = tx["txn_type"].isin(SECURITY_TYPES)
    identity = ((sh * pr).round(2) - tamt).abs() <= 0.011
    check(identity[sec_rows].all(), "amount != shares x price on a Buy/Sell/Dividend row")
    add("fact_transactions", "shares", "Additive (only within one security)",
        f"a quantity of a specific security: summing across securities adds unlike units. amount = shares x price "
        f"on all {int(sec_rows.sum()):,} Buy/Sell/Dividend rows, so for one security sum(amount) / sum(shares) is the "
        f"share-weighted price. Interpretation (not provable from the data): on the {int(div.sum()):,} Dividend rows "
        "amount equals the full market value, so shares there looks like the position held, not shares traded")
    add("fact_transactions", "price", "Non-additive",
        f"a per-share price (range {money(pr.min())}-{money(pr.max())}); a sum of prices is meaningless")

    for table, col in [("fact_portfolio_snapshot", "is_return_suspect"),
                       ("fact_transactions", "is_post_departure_txn")]:
        v = t[table][col]
        check(set(v) == {"0", "1"}, f"{table}.{col} is not 0/1")
        add(table, col, "Not a measure (0/1 flag)", f"{int((v == '1').sum()):,} rows = 1; use as a filter")
    return pd.DataFrame(rows)


# ---------------------------------------------------------------------------
# Part D - what the Power BI model must show
# ---------------------------------------------------------------------------

def powerbi_expected(t):
    print("\n[Part D] Numbers the Power BI model must reproduce")
    out = []

    def add(check_name, value, how):
        out.append({"check": check_name, "expected_value": value, "how_to_see_it_in_power_bi": how})
        print(f"  {check_name}: {value}")

    for name, (rows, _, _, pk) in TABLES.items():
        add(f"Count of {name}[{pk}]", f"{rows:,}", f"Card visual: {pk} with Count (or COUNTROWS)")

    tx = t["fact_transactions"]
    amt = num(tx["amount"])
    blank = tx["security_id"] == ""
    add("Rows with (Blank) dim_security[ticker]", f"{int(blank.sum()):,}",
        "Table visual: dim_security[ticker] + Count of txn_id; the (Blank) row = cash rows")
    add("Amount on the (Blank) ticker row", money(amt[blank].sum()),
        "Table visual: dim_security[ticker] + Sum of fact_transactions[amount]")
    add("Total fact_transactions amount", money(amt.sum()), "Total row of the same table visual")
    add("Total fees", money(num(t["fact_fees"]["amount"]).sum()), "Card: Sum of fact_fees[amount]")

    zip_zero = t["dim_client"]["zip_code"].str.startswith("0")
    add("ZIP codes with a leading zero", f"{int(zip_zero.sum()):,}",
        "Only kept if zip_code is Text (e.g. 03897)")
    adv = t["dim_advisor"].iloc[0]
    for f in ["fact_fees", "fact_portfolio_snapshot", "fact_transactions"]:
        n = int((t[f]["advisor_id"] == adv["advisor_id"]).sum())
        add(f"{f} rows for advisor {adv['advisor_id']} ({adv['first_name']} {adv['last_name']})", f"{n:,}",
            "Slicer on dim_advisor: picking this advisor must filter all three facts to these counts")
    for name, col in [("fact_transactions", "txn_date"), ("fact_fees", "fee_date"),
                      ("fact_portfolio_snapshot", "snapshot_date")]:
        add(f"{name}[{col}] range", f"{t[name][col].min()} to {t[name][col].max()}",
            "inside dim_date (2020-01-01 to 2024-12-31): no (Blank) on a date slicer")
    return pd.DataFrame(out)


# ---------------------------------------------------------------------------
# Part F - evidence for the three reflection questions
# ---------------------------------------------------------------------------

def reflection_checks(t):
    print("\n[Part F] Evidence for the reflection questions")
    fees, snap, tx = t["fact_fees"], t["fact_portfolio_snapshot"], t["fact_transactions"]
    adv, cli, dd = t["dim_advisor"], t["dim_client"], t["dim_date"]
    out = []

    def add(question, item, value):
        out.append({"question": question, "item": item, "value": value})
        print(f"  {question} | {item}: {value}")

    # Q1 fact_fees: fee revenue by advisor region and year (additive -> one visual)
    region = fees["advisor_id"].map(adv.set_index("advisor_id")["region"])
    check(region.notna().all() and region.str.strip().ne("").all(), "a fee row's advisor has no region")
    amt = num(fees["amount"])
    tbl = amt.groupby([region, fees["fee_date"].str[:4]]).sum().unstack()
    check(abs(tbl.values.sum() - amt.sum()) < 0.01, "region x year cells do not add up to total fees")
    for r in tbl.index:
        add("Q1 fees by region and year", f"{r} 2020 / 2024", f"{money(tbl.loc[r, '2020'])} / {money(tbl.loc[r, '2024'])}")
    add("Q1 fees by region and year", "all cells add up to total fees", money(tbl.values.sum()))

    # Q2 fact_portfolio_snapshot: AUM by tier at each year end (semi-additive -> not one visual)
    tier = snap["client_id"].map(cli.set_index("client_id")["client_tier"])
    aum = num(snap["aum"])
    yr24 = snap["year"] == "2024"
    dec24 = snap["snapshot_date"] == "2024-12-01"
    add("Q2 AUM by tier at year end", "2024: Sum of aum with year on the axis (adds 12 balances)", money(aum[yr24].sum()))
    add("Q2 AUM by tier at year end", "2024: the true ending AUM (2024-12-01 snapshot)", money(aum[dec24].sum()))
    check(set(tier) == {"Retail", "HNW", "UHNW"}, f"unexpected client tiers: {set(tier)}")
    by_tier = aum[dec24].groupby(tier[dec24]).sum()
    check(abs(by_tier.sum() - aum[dec24].sum()) < 0.01, "tier ending AUM does not add up to the total")
    for tr in ["Retail", "HNW", "UHNW"]:
        add("Q2 AUM by tier at year end", f"{tr} ending AUM 2024-12-01", money(by_tier[tr]))
    month_end = set(dd.loc[dd["is_month_end"] == "1", "date"])
    year_end = set(dd.loc[dd["is_year_end"] == "1", "date"])
    check(len(month_end) == 60 and len(year_end) == 5, "dim_date month-end / year-end flags are not usable")
    n_me, n_ye = int(snap["snapshot_date"].isin(month_end).sum()), int(snap["snapshot_date"].isin(year_end).sum())
    check(n_me == 0 and n_ye == 0, "a snapshot is dated on a month end")
    add("Q2 AUM by tier at year end", "snapshot rows on a dim_date is_month_end / is_year_end date", f"{n_me} / {n_ye}")

    # Q3 fact_transactions: net flows by year (amount is unsigned -> not one visual)
    tamt = num(tx["amount"])
    flows = tamt.groupby([tx["txn_date"].str[:4], tx["txn_type"]]).sum().unstack()
    check(flows[["Deposit", "Withdrawal"]].notna().all().all(), "a year has no deposits or no withdrawals")
    for y in flows.index:
        add("Q3 net new money by year", y,
            f"Deposits {money(flows.loc[y, 'Deposit'])} - Withdrawals {money(flows.loc[y, 'Withdrawal'])} = "
            f"{money(flows.loc[y, 'Deposit'] - flows.loc[y, 'Withdrawal'])}")
    both = flows["Deposit"].sum() + flows["Withdrawal"].sum()
    add("Q3 net new money by year", "Sum of amount over Deposit + Withdrawal (what a plain visual shows)", money(both))
    cash = tx["txn_type"].isin(["Deposit", "Withdrawal"])
    sign = np.where(tx["txn_type"] == "Withdrawal", -1.0, 1.0)
    adv_year = (tamt * sign)[cash].groupby([tx.loc[cash, "advisor_id"], tx.loc[cash, "txn_date"].str[:4]]).sum()
    check(adv_year.notna().all(), "an advisor-year net flow is missing")
    yearly = adv_year.groupby(level=1).sum()
    check(np.allclose(yearly.values, (flows["Deposit"] - flows["Withdrawal"]).values, rtol=0, atol=0.01),
          "advisor-year net flows do not add up to the yearly totals")
    top = adv_year.xs("2024", level=1).idxmax()
    name = adv.set_index("advisor_id").loc[top]
    add("Q3 net new money by advisor and year", "advisor-year cells (25 advisors x 5 years)", f"{len(adv_year)}")
    add("Q3 net new money by advisor and year", f"largest 2024 net flow: advisor {top} ({name['first_name']} {name['last_name']})",
        money(adv_year[(top, "2024")]))
    return pd.DataFrame(out)


def main():
    REPORTS_DIR.mkdir(exist_ok=True)
    t = load()
    outputs = {
        "key_checks.csv": key_checks(t),
        "relationship_checks.csv": relationship_checks(t),
    }
    non_relationship_evidence(t)
    outputs["grain_checks.csv"] = grain_checks(t)
    outputs["measure_checks.csv"] = measure_checks(t)
    outputs["powerbi_expected.csv"] = powerbi_expected(t)
    outputs["reflection_checks.csv"] = reflection_checks(t)
    for name, df in outputs.items():
        df.to_csv(REPORTS_DIR / name, index=False, lineterminator="\n")
    print(f"\nAll checks passed. Saved {', '.join(outputs)} to {REPORTS_DIR.relative_to(REPO_DIR)}/")


if __name__ == "__main__":
    main()
