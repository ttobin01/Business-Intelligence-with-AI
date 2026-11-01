# HW5 Star Schema Design: Wildcat Capital

**Tyler Tobin** | MIS3060 Business Intelligence with AI | Villanova University

**Data:** the eight `Wildcat Capital Clean` files from the course, used exactly as released.

**Evidence:** every count below comes from `scripts/01_star_checks.py`. That script checks each claim and stops if any fails. Its results are saved in `reports/`:

| File | What it shows |
|---|---|
| `key_checks.csv` | primary keys |
| `relationship_checks.csv` | foreign keys |
| `grain_checks.csv` | grain |
| `measure_checks.csv` | additivity |
| `powerbi_expected.csv` | the numbers the Power BI model must reproduce |
| `reflection_checks.csv` | the numbers behind Part F |

The foreign keys are tested with the HW4 function `check_referential_integrity()`, imported unchanged from `hw04/scripts/03_validate.py`.

---

## Part A — Keys

| Table | Type | Primary key | Foreign keys (column → table[column]) |
|---|---|---|---|
| dim_advisor | Dimension | `advisor_id` | — |
| dim_benchmark | Dimension | `benchmark_id` | — |
| dim_client | Dimension | `client_id` | `advisor_id` → dim_advisor[advisor_id] |
| dim_date | Dimension | `date_id` (unique business key: `date`) | — |
| dim_security | Dimension | `security_id` | `benchmark_id` → dim_benchmark[benchmark_id] |
| fact_fees | Fact | `fee_id` | `client_id` → dim_client[client_id]<br>`advisor_id` → dim_advisor[advisor_id]<br>`fee_date` → dim_date[date] |
| fact_portfolio_snapshot | Fact | `snapshot_id` | `client_id` → dim_client[client_id]<br>`advisor_id` → dim_advisor[advisor_id]<br>`benchmark_id` → dim_benchmark[benchmark_id]<br>`snapshot_date` → dim_date[date] |
| fact_transactions | Fact | `txn_id` | `client_id` → dim_client[client_id]<br>`advisor_id` → dim_advisor[advisor_id]<br>`security_id` → dim_security[security_id] *(blank on cash rows; see below)*<br>`txn_date` → dim_date[date] |

That gives 13 foreign keys:

- 10 are ID-based: two in dimension tables and eight in fact tables.
- 3 are date joins.

**Uniqueness and integrity, proven in code:**

- Every primary key is complete, unique and written as a canonical positive whole number (no spaces, signs, leading zeros or decimals, so `045` and `45` could never pass as two keys). For example, there are 298,572 `txn_id` values for 298,572 rows. Every table's shape matches the handout.
- Every non-blank foreign key is written the same way, and a blank key is truly empty. Text such as `NULL`, `NA` or a space would fail, even though the HW4 function treats those as null.
- Every date (in `dim_date` and in the three facts) is a valid calendar date written `yyyy-mm-dd`; an impossible date such as 2021-02-30 would fail.
- All 13 foreign keys match their parent at 100%, with 0 orphan rows.
- Every parent column on the "one" side is unique and never blank.

**Keys that can legitimately be blank:**

- `fact_transactions.security_id` is blank on exactly the **101,528 cash rows**: Deposit 35,956, Advisory Fee 35,742 and Withdrawal 29,830. These rows move cash and involve no security. `shares` and `price` are blank on exactly the same rows.
- Every Buy, Sell and Dividend row has a `security_id` that exists in `dim_security`. The script treats a blank key on those rows as a failure, and there are none.
- No other foreign key has a single blank value.

**Date keys match `dim_date[date]`, not `dim_date[date_id]`:**

- `fee_date`, `snapshot_date` and `txn_date` hold ISO calendar dates (`yyyy-mm-dd`). `date_id` is a sequence number (1 = 2020-01-01 … 1,827 = 2024-12-31) that no fact table stores.
- The `date` column is unique and has no gaps, so it can serve as the "one" side of the relationship.
- Every fact date falls inside the calendar: transactions run 2020-01-01 to 2024-12-30, and fees and snapshots run 2020-01-01 to 2024-12-01.

**Columns that look like links but are not foreign keys:**

- **`dim_client.client_since`** runs from 2015-01-01 to 2022-12-30. Only 968 of the 2,500 dates fall inside `dim_date` (2020–2024), so it is a descriptive date, not a key.
- **`fact_portfolio_snapshot.account_type`** equals the client's `primary_account_type` on all 129,547 rows. It is a copied attribute: there is no account dimension for it to point to.
- **`fact_portfolio_snapshot.year` and `month`** repeat the year and month of `snapshot_date` on every row (checked). They are date parts, not keys.

## Part B — Grain

- **fact_fees:** One row represents one monthly fee charge billed to one client for one month (`fee_date` is always the 1st of the month), with a single fee type, the AUM it was based on, and the rate charged.
- **fact_portfolio_snapshot:** One row represents one client's account position in one month (`snapshot_date` is always the 1st of the month): the AUM balance, the year-to-date returns, and the cash share on that date.
- **fact_transactions:** One row represents one individual transaction for one client on one date: a Buy, Sell, Dividend, Deposit, Withdrawal or Advisory Fee debit.

**Uniqueness checks** (`reports/grain_checks.csv`):

| Fact table | Grain columns | Duplicates | What else was checked |
|---|---|---:|---|
| fact_fees | `client_id` + `fee_date` | 0 of 122,197 rows | `fee_type` is never blank, and because `client_id` + `fee_date` is unique, each client-month has exactly one fee row whatever its type (Management 71,122, Advisory 32,370, Custodial 10,259, Performance 8,446). The grain is the client-month, not "per fee type." |
| fact_portfolio_snapshot | `client_id` + `snapshot_date` | 0 of 129,547 rows | — |
| fact_transactions | one event: all columns except `txn_id` | 0 of 298,572 rows | `txn_id` is only the primary key, so the grain test is that no two rows describe the same event. Values are normalised first (numbers parsed, text trimmed), so `100` vs `100.00` could not hide a double load. Client + date is **not** the grain: 25,119 rows sit on a client-day that has more than one transaction. |

Both monthly facts cover the same 60 months, always dated the 1st.

## Part C — Measures

To classify each measure, I asked what its total would represent if the values were added across clients, across months, and across both.

| Fact table | Numeric column | Class | Across clients | Across months | What this means for summing or averaging |
|---|---|---|---|---|---|
| fact_fees | `amount` | **Additive** | ✓ | ✓ | Fees can be summed over any dimension. The total is $204,675,583.12, and every row equals `round(aum_basis × bps_charged / 120,000, 2)`. |
| fact_fees | `aum_basis` | **Semi-additive** | ✓ | ✗ | It is a balance: it equals the snapshot `aum` for the same client-month on all 122,197 rows. Sum it across clients within one month, never across months. Dec-2024 is $12.51B, but summing all 60 months gives $538.5B. |
| fact_fees | `bps_charged` | **Non-additive** | ✗ | ✗ | It is a rate. Summing is meaningless and the simple average misleads (75.99 bps). Recompute it as Σ fees × 12 × 10,000 ÷ Σ `aum_basis`, which gives 45.61 bps. |
| fact_portfolio_snapshot | `aum` | **Semi-additive** | ✓ | ✗ | It is a month-start balance. Sum across clients, and take the latest month across time. Ending AUM on 2024-12-01 is $12,729,572,078.86 across 2,325 clients; summing all 60 months would give $566.7B. |
| fact_portfolio_snapshot | `return_ytd` | **Non-additive** | ✗ | ✗ | A year-to-date ratio, equal to `benchmark_return_ytd + active_alpha_ytd` on every row. Weight it by AUM at a single month. Dec-2024, all 2,325 rows: 20.00% weighted vs 33.49% simple average; excluding the 148 `is_return_suspect` rows: 19.78% vs 18.81%. |
| fact_portfolio_snapshot | `benchmark_return_ytd` | **Non-additive** | ✗ | ✗ | The benchmark's YTD return, identical for every client on that benchmark in a month. February YTD already contains January. Read it at one month for one benchmark; never sum or average it across clients. |
| fact_portfolio_snapshot | `active_alpha_ytd` | **Non-additive** | ✗ | ✗ | The difference of two YTD returns. Weight it by AUM at one month. Dec-2024 excluding the 148 `is_return_suspect` rows (as on the Week 9 slide): 1.45% weighted vs 0.88% simple; with them: 1.67% vs 15.56%. |
| fact_portfolio_snapshot | `cash_pct` | **Non-additive** | ✗ | ✗ | Each account's cash share (0.01–0.08). Weight it by `aum`; never sum it. |
| fact_transactions | `amount` | **Additive** | ✓ | ✓ | Amounts can be summed over clients, dates and securities, **but within one `txn_type`**. They are always positive, and the direction comes from `txn_type`. Deposits $1.82B − Withdrawals $1.49B = net flows $327,439,026.62. A total across all types ($16.1B) represents nothing. |
| fact_transactions | `shares` | **Additive, within one security** | within a security | within a security | A quantity of one specific security, so summing across securities adds unlike units. Sum it only for one security and one trade type. *Interpretation:* on the 53,826 Dividend rows `amount` equals the full market value (`shares × price`), so `shares` there appears to be the position held rather than shares traded. The data cannot prove this, because the same identity also holds on Buy and Sell rows. |
| fact_transactions | `price` | **Non-additive** | ✗ | ✗ | A per-share price ($10–$500). A sum of prices is meaningless. Use a weighted average price (Σ amount ÷ Σ shares) for one security; this is valid because `amount = shares × price` on all 197,044 Buy, Sell and Dividend rows. |

**Numeric columns in the facts that are not measures:**

- **Keys:** `fee_id`, `snapshot_id`, `txn_id`, `client_id`, `advisor_id`, `benchmark_id`, `security_id`. Use them for joining and counting, never summing.
- **Date parts:** `fact_portfolio_snapshot.year` and `month`. Slice by `dim_date` instead.
- **0/1 flags:** `fact_portfolio_snapshot.is_return_suspect` (3,875 rows = 1) and `fact_transactions.is_post_departure_txn` (2,410 rows = 1). Use them as filters. Summing them only counts flagged rows.
- **Looks numeric but is text:** `fact_portfolio_snapshot.account_type`. The value `529` names a plan type, not a number.

**Numeric attributes in the dimensions that should never be summed:**

| Table | Column(s) | Why it must not be summed |
|---|---|---|
| dim_advisor | `years_experience`, `aum_target_mm` | Describe one advisor. Through a relationship they would repeat on every fact row of that advisor. |
| dim_client | `age` | A person's attribute. Average it over distinct clients. |
| dim_client | `initial_aum` | One opening balance per client, taken on different dates from 2015 to 2022. A total matches no point in time, and reached through a fact it would be counted once per fee or snapshot row. Use `fact_portfolio_snapshot[aum]` for AUM. |
| dim_client | `zip_code` | A code that must stay Text (228 ZIPs start with 0). |
| dim_date | `date_id`, `year`, `quarter`, `month`, `week_of_year`, and the 0/1 flags `is_month_end`, `is_quarter_end`, `is_year_end`, `is_trading_day` | Calendar labels and flags, used to slice and filter. |
| dim_security | `expense_ratio_bps` | A rate, blank for the 281 single stocks. Apply it to amounts (amount × bps ÷ 10,000); never add it up. |
| all dimensions | the keys `advisor_id`, `benchmark_id`, `client_id`, `security_id` | Identifiers, not quantities. |

## Part E — Relationships and design questions

**The model built in Part D** (`powerbi/model_view.png`):

| # | From (many) | To (one) | Cardinality | Direction | Active |
|---|---|---|---|---|---|
| 1 | fact_fees[client_id] | dim_client[client_id] | *:1 | Single | Yes |
| 2 | fact_portfolio_snapshot[client_id] | dim_client[client_id] | *:1 | Single | Yes |
| 3 | fact_transactions[client_id] | dim_client[client_id] | *:1 | Single | Yes |
| 4 | fact_fees[advisor_id] | dim_advisor[advisor_id] | *:1 | Single | Yes |
| 5 | fact_portfolio_snapshot[advisor_id] | dim_advisor[advisor_id] | *:1 | Single | Yes |
| 6 | fact_transactions[advisor_id] | dim_advisor[advisor_id] | *:1 | Single | Yes |
| 7 | fact_fees[fee_date] | dim_date[date] | *:1 | Single | Yes |
| 8 | fact_portfolio_snapshot[snapshot_date] | dim_date[date] | *:1 | Single | Yes |
| 9 | fact_transactions[txn_date] | dim_date[date] | *:1 | Single | Yes |
| 10 | fact_portfolio_snapshot[benchmark_id] | dim_benchmark[benchmark_id] | *:1 | Single | Yes |
| 11 | fact_transactions[security_id] | dim_security[security_id] | *:1 | Single | Yes |
| 12 | dim_security[benchmark_id] | dim_benchmark[benchmark_id] | *:1 | Single | Yes |
| 13 | dim_client[advisor_id] | dim_advisor[advisor_id] | *:1 | Single | **No (inactive)** |

All 13 foreign keys from Part A became relationships, and 12 of them are active.

**Conformed dimensions:** `dim_client`, `dim_advisor` and `dim_date` connect to all three fact tables, so one slicer on any of them filters fees, snapshots and transactions consistently. The other two dimensions each serve one fact:

- `dim_security` serves `fact_transactions`.
- `dim_benchmark` serves `fact_portfolio_snapshot` directly, and `fact_transactions` through `dim_security`.

`dim_date` is marked as the date table on its `date` column.

**(a) Why do some transactions have no `security_id`, and is that a defect?**
No, it is not a defect. Exactly 101,528 rows have no `security_id`, and every one of them is a Deposit, Withdrawal or Advisory Fee debit. These events move cash into, out of, or within an account; no security is bought, sold or paid out, so there is nothing to point to. On those same rows, and only those, `shares` and `price` are also blank, while every Buy, Sell and Dividend row has a valid `security_id` (0 orphans). The blank is a structural "not applicable," so the column stays a Whole Number with nulls. In a visual by `dim_security[ticker]`, these rows appear as one `(Blank)` row: 101,528 transactions worth $3,573,887,227.67. That row is expected, not an orphan. Filling the blank with a fake "cash" security would invent data and distort counts by security.

**(b) `advisor_id` is in `dim_client` and on all three facts. Which relationships are active, and why?**
I kept the three **fact → dim_advisor** relationships active and made **dim_client → dim_advisor** inactive. With both active, `dim_advisor` could reach each fact two ways: directly, or through `dim_client`. Power BI allows only one active path, so one side must be inactive. I chose the direct links for three reasons:

1. They keep the model a star: the advisor slicer reaches every fact in one step, as the guide's slicer test expects.
2. The fact's own `advisor_id` records the advisor credited with that fee, trade or snapshot when it happened. If a client is later reassigned, the history keeps its original advisor, whereas the path through `dim_client` would silently move it to the client's current advisor.
3. The data shows `advisor_id` equals the client's advisor in `dim_client` on 100% of rows in all three facts, so today both paths give identical numbers. The choice changes no result and protects against future reassignments.

The inactive relationship stays in the model. A future measure can use it with `USERELATIONSHIP` to report by the client's current advisor.

**(c) The date dimension has `date_id`, but the facts store calendar dates. Which column did you join on, and why?**
I joined all three fact date columns (`fee_date`, `snapshot_date`, `txn_date`) to **`dim_date[date]`**. A relationship needs the same values on both sides, and the facts hold ISO dates such as 2024-12-01, not the sequence numbers in `date_id`. Joining to `date_id` would match nothing, and every date slicer would show `(Blank)`. `dim_date[date]` is unique and has no gaps across 1,827 days, so it is a valid "one" side. It is also the column used to mark the date table, which DAX time-intelligence requires. Both sides are set to the **Date** type, not Date/Time, so the values compare exactly.

**(d) Star or snowflake: does anything connect one dimension to another? Did you keep it?**
Yes: two dimension tables point to other dimensions.

- **`dim_security.benchmark_id → dim_benchmark`: kept, active.** This is a snowflake branch. It is the only way to analyze trades by the benchmark of the security traded, and it creates no second path. Note that `dim_benchmark` then plays two roles: the client's portfolio benchmark for snapshots, and the security's benchmark for transactions. A benchmark slicer means something slightly different for each fact. In the snapshot data, a client's benchmark is fixed and follows `risk_profile` (for example, Aggressive → S&P 500, Conservative → Conservative Blend).
- **`dim_client.advisor_id → dim_advisor`: kept, inactive**, as explained in (b).

The model is therefore a star with one snowflake branch (security → benchmark). I kept that branch because flattening the benchmark name into `dim_security` would mean adding columns, which this assignment does not allow.

## Part F — Reflection

**Q1 (fact_fees): "How much fee revenue did each advisor region earn in each year?"**
**Answerable in one visual with no DAX.** Use a matrix with `dim_advisor[region]` on the rows, `dim_date[year]` on the columns, and the sum of `fact_fees[amount]`. Fees are additive, both dimensions are related to `fact_fees`, and the cells add up exactly to the $204,675,583.12 total. For example, the Northeast grew from $12.00M in 2020 to $17.54M in 2024. One caveat: the region is the region of the advisor credited on each fee row, which is the attribution the business wants.

**Q2 (fact_portfolio_snapshot): "What was each client tier's AUM at the end of each year?"**
**Not answerable in one visual without a workaround.**

- `aum` is semi-additive. Putting `dim_date[year]` on an axis with Sum of `aum` adds twelve monthly balances: the 2024 cell shows $135.46B, while the true ending AUM is $12.73B (Retail $0.53B, HNW $2.55B, UHNW $9.65B).
- The calendar cannot help: every snapshot is dated the 1st of the month, so 0 snapshot rows fall on a `dim_date` date flagged `is_month_end` or `is_year_end`.
- A visual-level filter of month = 12 would show the December 1 position, not the year-end one, and would only work while years are on the axis. The correct answer needs a semi-additive DAX measure (latest snapshot in the period).

**Schema fix:** record each snapshot as of the month's last day, or add a period-end flag to the snapshot fact. Then `is_month_end` and `is_year_end` in `dim_date` select the right balance without DAX.

**Q3 (fact_transactions): "How much net new money (deposits minus withdrawals) did each advisor bring in each year?"**
**Not answerable in one visual without DAX.**

- `amount` is always positive and the direction lives only in `txn_type`.
- Filtering to Deposit and Withdrawal and summing gives deposits **plus** withdrawals: $3.31B instead of the $327.4M net.
- A matrix can show the two types side by side, but it cannot subtract them. That needs `CALCULATE` measures (Deposits − Withdrawals).
- The answer itself exists in the data: the 125 advisor-year net flows (25 advisors × 5 years) add up exactly to the yearly totals. For example, Danielle Johnson (advisor 1) brought in the largest 2024 net flow, $6,303,869.29.

**Schema fix:** add a small transaction-type dimension (`txn_type`, a direction sign of +1/−1, an "is external cash flow" flag) related to `fact_transactions`, or store a signed amount in the fact. Net flows then become a plain sum.

**Honest assessment:** the model answers "how much" questions for the two additive measures (fees, and transaction amounts within one type) directly, sliced by client, advisor, date, security or benchmark. It does not answer "how much at a point in time" (balances) or "net" questions without DAX. All rates and returns must be rebuilt as weighted ratios. Assignment 6 (DAX measures) addresses these gaps.
