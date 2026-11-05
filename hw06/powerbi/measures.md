# HW6 Measure Library: AUM & Performance

**Tyler Tobin** | MIS3060 Business Intelligence with AI | Villanova University

All measures live in the `_Measures` table of `powerbi/hw06.pbix`, which is the posted `Wildcat_Star_Model.pbix` with my measures added. Every measure value quoted below is recomputed independently in pandas by `scripts/01_reconcile_measures.py` and reconciled to Power BI in `reports/measure_reconciliation.csv`.

**The three DAX patterns** (from the Assignment 5 additivity classes):

| Pattern | Used for | What it does |
|---|---|---|
| **SUM** | additive measures | Adds the rows in the filter. |
| **Last balance** | semi-additive measures | Takes the balance on the last snapshot date in the filter. Snapshots are dated the 1st of each month, so `LASTNONBLANK` finds the last date that has data; `LASTDATE` would return a date with no snapshot. |
| **Recompute and weight** | non-additive measures | Rebuilds a rate from additive parts with `DIVIDE`, or weights it row by row with `SUMX`. |

## Part A — Measure library

### Base measures (from ICE 9 and ICE 10)

```DAX
Total Fees = SUM ( fact_fees[amount] )

Net Flows =
CALCULATE ( SUM ( fact_transactions[amount] ), fact_transactions[txn_type] = "Deposit" )
    - CALCULATE ( SUM ( fact_transactions[amount] ), fact_transactions[txn_type] = "Withdrawal" )
```

- **Pattern:** SUM (both are additive).
- **Format:** currency.
- **Meaning:** total fees billed, and new money in minus money out.

### 0. AUM (naive SUM): wrong on purpose

```DAX
AUM (naive SUM) = SUM ( fact_portfolio_snapshot[aum] )
```

- **Pattern:** SUM applied to a balance. **This is wrong.**
- **Format:** currency.
- **Meaning:** it adds every month's balance together, so the total shows $566.68 billion when the firm actually manages $12.73 billion. It is in the model only to show the mistake and is not on the report page.

### 1. Ending AUM

```DAX
Ending AUM =
CALCULATE (
    SUM ( fact_portfolio_snapshot[aum] ),
    LASTNONBLANK ( dim_date[date], CALCULATE ( COUNTROWS ( fact_portfolio_snapshot ) ) )
)
```

- **Pattern:** last balance.
- **Format:** currency.
- **Meaning:** how much money the firm (or the selected group) manages on the last snapshot date in the filter. With no filter it is $12,729,572,078.86 on 2024-12-01.

### 2. Ending Clients

```DAX
Ending Clients =
CALCULATE (
    DISTINCTCOUNT ( fact_portfolio_snapshot[client_id] ),
    LASTNONBLANK ( dim_date[date], CALCULATE ( COUNTROWS ( fact_portfolio_snapshot ) ) )
)
```

- **Pattern:** last balance (a count taken on the same last date).
- **Format:** whole number.
- **Meaning:** how many clients had an account on that last snapshot date: 2,325 today.

### 3. Avg AUM per Client

```DAX
Avg AUM per Client = DIVIDE ( [Ending AUM], [Ending Clients] )
```

- **Pattern:** recompute (a ratio of two last-balance measures).
- **Format:** currency.
- **Meaning:** the typical account size today, $5.48 million. Both parts use the same last date, so the ratio is consistent.

### 4. Ending AUM LY and AUM YoY %

```DAX
Ending AUM LY = CALCULATE ( [Ending AUM], SAMEPERIODLASTYEAR ( dim_date[date] ) )

AUM YoY % = DIVIDE ( [Ending AUM] - [Ending AUM LY], [Ending AUM LY] )
```

- **Pattern:** last balance shifted back one year, then recomputed as a ratio.
- **Format:** currency and percentage.
- **Meaning:** how much AUM grew over the last year. In 2024 it grew 19.58%, from $10.64B to $12.73B.
- **Blank in 2020:** there is no 2019 data. `DIVIDE` has no 0 alternate, so the cell stays blank instead of showing a false 0%.

### 5. Ending AUM PM and AUM MoM %

```DAX
Ending AUM PM = CALCULATE ( [Ending AUM], DATEADD ( dim_date[date], -1, MONTH ) )

AUM MoM % = DIVIDE ( [Ending AUM] - [Ending AUM PM], [Ending AUM PM] )
```

- **Pattern:** last balance shifted back one month, then recomputed as a ratio.
- **Format:** currency and percentage.
- **Meaning:** month-over-month growth. December 2024 was up 4.25% from November ($12.21B to $12.73B).

### 6. Avg Monthly AUM

```DAX
Avg Monthly AUM =
DIVIDE (
    SUM ( fact_portfolio_snapshot[aum] ),
    DISTINCTCOUNT ( fact_portfolio_snapshot[snapshot_date] )
)
```

- **Pattern:** recompute (Σ balances ÷ number of months).
- **Format:** currency.
- **Meaning:** the average amount managed during the period, which is what fees are actually earned on. For 2024 it is $11.29B, below the $12.73B year-end balance because AUM grew during the year.

### 7. Fee Yield (bps)

```DAX
Fee Yield (bps) = DIVIDE ( [Total Fees] * 12 * 10000, SUM ( fact_portfolio_snapshot[aum] ) )
```

- **Pattern:** recompute and weight, using two fact tables (fees ÷ snapshot AUM).
- **Format:** number with 2 decimals (bps).
- **Meaning:** annualized revenue per dollar managed: 43.15 bps in 2024. It is lower than the Effective Fee Rate; see Part C (b).

### 8. Organic Growth Rate

```DAX
Organic Growth Rate = DIVIDE ( [Net Flows], [Ending AUM LY] )
```

- **Pattern:** recompute (an additive flow ÷ last year's balance).
- **Format:** percentage.
- **Meaning:** growth from new client money only, leaving out market returns. In 2024 it was 0.73%, against 19.58% total AUM growth.
- **Read it by year, not at the grand total.** With no date filter, the measure divides five years of net flows by the December 2023 balance (3.08%), which is not a meaningful rate.
- **Net Flows includes some deposits and withdrawals after a client left.** 516 of them are flagged `is_post_departure_txn = 1`. They stay in, because the measure follows the assignment's definition, but a manager may want to filter them out.

### 9. AUM-Weighted Alpha (drafted with Claude; see Part D)

```DAX
AUM-Weighted Alpha =
VAR LastSnapshotDate =
    LASTNONBLANK (
        dim_date[Date],
        CALCULATE ( COUNTROWS ( fact_portfolio_snapshot ) )
    )
VAR CleanRows =
    CALCULATETABLE (
        FILTER (
            fact_portfolio_snapshot,
            fact_portfolio_snapshot[is_return_suspect] <> 1
                && NOT ISBLANK ( fact_portfolio_snapshot[active_alpha_ytd] )
        ),
        LastSnapshotDate
    )
VAR WeightedAlpha =
    SUMX (
        CleanRows,
        fact_portfolio_snapshot[active_alpha_ytd] * fact_portfolio_snapshot[aum]
    )
VAR CleanAUM =
    SUMX ( CleanRows, fact_portfolio_snapshot[aum] )
RETURN
    DIVIDE ( WeightedAlpha, CleanAUM )
```

Claude's draft from `claude/dax_session.md`, used as written. It picks the last snapshot date first (the same `LASTNONBLANK` test as `[Ending AUM]`), and only then drops the suspect rows.

- **Pattern:** recompute and weight (`SUMX ( aum × alpha ) ÷ Σ aum`), read only on the last snapshot date, excluding `is_return_suspect = 1`.
- **Format:** percentage.
- **Meaning:** how far clients beat or trailed their benchmarks this year, with big accounts counting more: +1.45% in 2024.

### 10. Alpha Signal

```DAX
Alpha Signal =
VAR a = [AUM-Weighted Alpha]
RETURN
    SWITCH (
        TRUE (),
        ISBLANK ( a ), BLANK (),
        a >= 0.02, "Outperforming",
        a <= -0.02, "Lagging",
        "In line"
    )
```

- **Pattern:** a text label built on a recomputed measure (it cannot be summed).
- **Format:** text.
- **Meaning:** a quick flag for managers. The firm is "In line" in 2024; Retail clients are "Outperforming" (+2.40%).

### 11. Top 10 Client Share

```DAX
Top 10 Client Share =
VAR Top10Clients = TOPN ( 10, VALUES ( dim_client[client_id] ), [Ending AUM] )
RETURN
    DIVIDE ( CALCULATE ( [Ending AUM], Top10Clients ), [Ending AUM] )
```

- **Pattern:** last balance, recomputed as a share.
- **Format:** percentage.
- **How it works:** `VALUES ( dim_client[client_id] )` keeps only the clients in the current filter, so in the tier table each tier ranks its own clients. Using `ALL ( dim_client )` would rank the whole firm and could go above 100%.
- **Meaning:** how concentrated the business is. The 10 largest clients hold 6.16% of firm AUM, but 8.13% inside the UHNW tier.

**Formats used:**

| Format | Measures |
|---|---|
| `$#,0.00` | currency |
| `#,0` | Ending Clients |
| `0.00%` | percentages |
| `0.00` | Fee Yield (bps) |

## Part C — Design questions

Every number in these answers is computed and checked by `scripts/01_reconcile_measures.py` and saved in `reports/part_c_evidence.csv`. The ones that are measure values (for example the SUMX total and the Effective Fee Rate) are also reconciled to Power BI.

**(a) `Ending AUM` vs `SUMX ( VALUES ( dim_client[client_id] ), [Ending AUM] )`**

- `Ending AUM` with no filters: **$12,729,572,078.86**. This is the sum of the 2,325 accounts on the last snapshot, 2024-12-01.
- The SUMX version: **$13,149,297,713.80**, which is **$419,725,634.94** more.

SUMX evaluates `[Ending AUM]` once per client, so each client gets its own last date. For the 175 clients who left between December 2022 and November 2023, that is their final balance from 2022 or 2023. The extra $419.7M is exactly the sum of those 175 old balances: money the firm no longer manages.

`Ending AUM` answers "How much do we manage today?" because it only counts accounts that still exist on the latest date.

**(b) Why 2024 `Fee Yield (bps)` is lower than `Effective Fee Rate (bps)`**

| Measure | 2024 | Denominator |
|---|---:|---|
| Fee Yield (bps) | **43.15 bps** | snapshot `aum` ($135.46B summed over 2024) |
| Effective Fee Rate (bps) | **45.53 bps** | fee `aum_basis` ($128.39B) |

Both measures use the same fees, $48,714,005.93. Pandas shows why the denominators differ: **1,684 of the 27,900** client-months in the 2024 snapshots (1,082 clients) have **no fee row**. Together they hold $7.07B of AUM, which is 5.2% of the 2024 total.

- That AUM is in Fee Yield's denominator but earned no fees.
- If those months are removed, Fee Yield becomes exactly 45.53 bps, the Effective Fee Rate.
- `aum_basis` equals the snapshot `aum` for every client-month that does have a fee.

So the gap is not a pricing difference. It comes from **missing fee rows**: 7,350 client-months across all five years. The data cannot tell whether these were fee waivers or billing mistakes. Fee Yield is the honest number for "revenue per dollar we manage", but someone should check the unbilled months with billing.

**(c) Why `AUM-Weighted Alpha` is read at the last snapshot, and why suspects are excluded**

`active_alpha_ytd` is year-to-date. Each month's value already includes all the earlier months of that year, so the December snapshot holds the full-year result. Averaging or summing across months would mix partial years with the full year. For example, weighting all 2024 months gives 0.32% instead of the true 1.45%.

The `is_return_suspect = 1` rows are the snapshots where the return is distorted by deposits and withdrawals. In December 2024 there are 148 of them, and their alpha runs from −121% to +7,134%.

Results for the 2024-12-01 snapshot:

| Version | Rows | Value |
|---|---:|---:|
| AUM-weighted, suspects excluded (the measure) | 2,177 | **1.45%** |
| Simple mean, same rows | 2,177 | **0.88%** |
| AUM-weighted, suspects included | 2,325 | **1.67%** |
| Simple mean, suspects included | 2,325 | 15.56% |

- Weighting matters: large accounts did better than small ones, so the weighted value is higher than the simple mean.
- The suspect rows push the number up, a lot when unweighted.

**(d) Organic Growth Rate by client tier, 2024**

| Tier | Organic Growth Rate | AUM YoY % | Net Flows |
|---|---:|---:|---:|
| Retail | **9.87%** | 19.13% | $44.18M |
| HNW | **1.18%** | 19.64% | $25.23M |
| UHNW | **0.10%** | 19.59% | $8.10M |

All three tiers grew about 19–20% in 2024, but new money explains very different parts of that:

- **UHNW:** almost all of its growth came from markets, since new money added only 0.10%.
- **Retail:** brought in the most net new money in dollars and nearly 10% of its starting balance, so Retail is where Wildcat is actually winning new assets.

**What it does not tell you:**

- **Market vs flow split is approximate.** YoY − organic is only a rough estimate of the market's share, because the timing of the flows during the year is ignored.
- **Profitability is missing.** Fee yields differ a lot by tier (Retail 82.8 bps vs UHNW 36.1 bps), so a dollar of Retail money is worth more.
- **Source of the money is unknown.** It does not say whether the flows came from new clients or from existing ones adding money; the client count did not change in 2024.
- **Tier is today's tier.** `client_tier` is a current attribute, not tracked over time.

## Appendix — DAX queries used to export the Power BI values (Part B)

These queries were run in DAX query view, and the result grids were saved as `reports/powerbi_values.csv`.

- **Query 1:** 108 numeric rows.
- **Query 2:** 9 `Alpha Signal` rows.

Each value is multiplied by 1. That way the export carries the raw number instead of a formatted one, and a blank stays blank (e.g. 2020 has no prior year).

The filtered slices use `CALCULATETABLE` (tiers in 2024 or 2022; single months).

Besides the required slices, the queries add a few that the required ones cannot test:

- **June 2023:** differs from the grand total.
- **January 2020:** has no prior month, so it should be blank.
- **March 2024:** its prior month is a leap-year February.
- **The tiers in 2022:** some clients left in 2022–23.

```DAX
// Query 1 of 2 - numeric measures (108 rows). Copy the whole result grid.
EVALUATE
UNION (
    ROW ( "measure", "AUM (naive SUM)", "slice", "Total", "value", [AUM (naive SUM)] * 1 ),
    ROW ( "measure", "Total Fees", "slice", "Total", "value", [Total Fees] * 1 ),
    ROW ( "measure", "Net Flows", "slice", "Total", "value", [Net Flows] * 1 ),
    ROW ( "measure", "Ending AUM", "slice", "Total", "value", [Ending AUM] * 1 ),
    ROW ( "measure", "Ending Clients", "slice", "Total", "value", [Ending Clients] * 1 ),
    ROW ( "measure", "Avg AUM per Client", "slice", "Total", "value", [Avg AUM per Client] * 1 ),
    ROW ( "measure", "Ending AUM LY", "slice", "Total", "value", [Ending AUM LY] * 1 ),
    ROW ( "measure", "AUM YoY %", "slice", "Total", "value", [AUM YoY %] * 1 ),
    ROW ( "measure", "Ending AUM PM", "slice", "Total", "value", [Ending AUM PM] * 1 ),
    ROW ( "measure", "AUM MoM %", "slice", "Total", "value", [AUM MoM %] * 1 ),
    ROW ( "measure", "Avg Monthly AUM", "slice", "Total", "value", [Avg Monthly AUM] * 1 ),
    ROW ( "measure", "Fee Yield (bps)", "slice", "Total", "value", [Fee Yield (bps)] * 1 ),
    ROW ( "measure", "Organic Growth Rate", "slice", "Total", "value", [Organic Growth Rate] * 1 ),
    ROW ( "measure", "AUM-Weighted Alpha", "slice", "Total", "value", [AUM-Weighted Alpha] * 1 ),
    ROW ( "measure", "Top 10 Client Share", "slice", "Total", "value", [Top 10 Client Share] * 1 ),
    SELECTCOLUMNS ( VALUES ( dim_date[year] ), "measure", "AUM (naive SUM)", "slice", "year=" & dim_date[year], "value", [AUM (naive SUM)] * 1 ),
    SELECTCOLUMNS ( VALUES ( dim_date[year] ), "measure", "Ending AUM", "slice", "year=" & dim_date[year], "value", [Ending AUM] * 1 ),
    SELECTCOLUMNS ( VALUES ( dim_date[year] ), "measure", "Ending AUM LY", "slice", "year=" & dim_date[year], "value", [Ending AUM LY] * 1 ),
    SELECTCOLUMNS ( VALUES ( dim_date[year] ), "measure", "AUM YoY %", "slice", "year=" & dim_date[year], "value", [AUM YoY %] * 1 ),
    SELECTCOLUMNS ( VALUES ( dim_date[year] ), "measure", "Avg Monthly AUM", "slice", "year=" & dim_date[year], "value", [Avg Monthly AUM] * 1 ),
    SELECTCOLUMNS ( VALUES ( dim_date[year] ), "measure", "Fee Yield (bps)", "slice", "year=" & dim_date[year], "value", [Fee Yield (bps)] * 1 ),
    SELECTCOLUMNS ( VALUES ( dim_date[year] ), "measure", "Organic Growth Rate", "slice", "year=" & dim_date[year], "value", [Organic Growth Rate] * 1 ),
    SELECTCOLUMNS ( VALUES ( dim_date[year] ), "measure", "AUM-Weighted Alpha", "slice", "year=" & dim_date[year], "value", [AUM-Weighted Alpha] * 1 ),
    CALCULATETABLE ( SELECTCOLUMNS ( VALUES ( dim_client[client_tier] ), "measure", "Ending AUM", "slice", "tier=" & dim_client[client_tier] & " (2024)", "value", [Ending AUM] * 1 ), dim_date[year] = 2024 ),
    CALCULATETABLE ( SELECTCOLUMNS ( VALUES ( dim_client[client_tier] ), "measure", "Avg AUM per Client", "slice", "tier=" & dim_client[client_tier] & " (2024)", "value", [Avg AUM per Client] * 1 ), dim_date[year] = 2024 ),
    CALCULATETABLE ( SELECTCOLUMNS ( VALUES ( dim_client[client_tier] ), "measure", "Ending AUM LY", "slice", "tier=" & dim_client[client_tier] & " (2024)", "value", [Ending AUM LY] * 1 ), dim_date[year] = 2024 ),
    CALCULATETABLE ( SELECTCOLUMNS ( VALUES ( dim_client[client_tier] ), "measure", "AUM YoY %", "slice", "tier=" & dim_client[client_tier] & " (2024)", "value", [AUM YoY %] * 1 ), dim_date[year] = 2024 ),
    CALCULATETABLE ( SELECTCOLUMNS ( VALUES ( dim_client[client_tier] ), "measure", "Fee Yield (bps)", "slice", "tier=" & dim_client[client_tier] & " (2024)", "value", [Fee Yield (bps)] * 1 ), dim_date[year] = 2024 ),
    CALCULATETABLE ( SELECTCOLUMNS ( VALUES ( dim_client[client_tier] ), "measure", "Organic Growth Rate", "slice", "tier=" & dim_client[client_tier] & " (2024)", "value", [Organic Growth Rate] * 1 ), dim_date[year] = 2024 ),
    CALCULATETABLE ( SELECTCOLUMNS ( VALUES ( dim_client[client_tier] ), "measure", "AUM-Weighted Alpha", "slice", "tier=" & dim_client[client_tier] & " (2024)", "value", [AUM-Weighted Alpha] * 1 ), dim_date[year] = 2024 ),
    CALCULATETABLE ( SELECTCOLUMNS ( VALUES ( dim_client[client_tier] ), "measure", "Top 10 Client Share", "slice", "tier=" & dim_client[client_tier] & " (2024)", "value", [Top 10 Client Share] * 1 ), dim_date[year] = 2024 ),
    CALCULATETABLE ( SELECTCOLUMNS ( VALUES ( dim_client[client_tier] ), "measure", "Net Flows", "slice", "tier=" & dim_client[client_tier] & " (2024)", "value", [Net Flows] * 1 ), dim_date[year] = 2024 ),
    CALCULATETABLE ( ROW ( "measure", "Ending AUM", "slice", "month=2024-12", "value", [Ending AUM] * 1 ), dim_date[year] = 2024, dim_date[month] = 12 ),
    CALCULATETABLE ( ROW ( "measure", "Ending AUM PM", "slice", "month=2024-12", "value", [Ending AUM PM] * 1 ), dim_date[year] = 2024, dim_date[month] = 12 ),
    CALCULATETABLE ( ROW ( "measure", "AUM MoM %", "slice", "month=2024-12", "value", [AUM MoM %] * 1 ), dim_date[year] = 2024, dim_date[month] = 12 ),
    CALCULATETABLE ( ROW ( "measure", "Ending AUM", "slice", "month=2023-06", "value", [Ending AUM] * 1 ), dim_date[year] = 2023, dim_date[month] = 6 ),
    CALCULATETABLE ( ROW ( "measure", "Ending AUM PM", "slice", "month=2023-06", "value", [Ending AUM PM] * 1 ), dim_date[year] = 2023, dim_date[month] = 6 ),
    CALCULATETABLE ( ROW ( "measure", "AUM MoM %", "slice", "month=2023-06", "value", [AUM MoM %] * 1 ), dim_date[year] = 2023, dim_date[month] = 6 ),
    CALCULATETABLE ( ROW ( "measure", "Ending AUM", "slice", "month=2020-01", "value", [Ending AUM] * 1 ), dim_date[year] = 2020, dim_date[month] = 1 ),
    CALCULATETABLE ( ROW ( "measure", "Ending AUM PM", "slice", "month=2020-01", "value", [Ending AUM PM] * 1 ), dim_date[year] = 2020, dim_date[month] = 1 ),
    CALCULATETABLE ( ROW ( "measure", "AUM MoM %", "slice", "month=2020-01", "value", [AUM MoM %] * 1 ), dim_date[year] = 2020, dim_date[month] = 1 ),
    CALCULATETABLE ( ROW ( "measure", "Ending AUM", "slice", "month=2024-03", "value", [Ending AUM] * 1 ), dim_date[year] = 2024, dim_date[month] = 3 ),
    CALCULATETABLE ( ROW ( "measure", "Ending AUM PM", "slice", "month=2024-03", "value", [Ending AUM PM] * 1 ), dim_date[year] = 2024, dim_date[month] = 3 ),
    CALCULATETABLE ( ROW ( "measure", "AUM MoM %", "slice", "month=2024-03", "value", [AUM MoM %] * 1 ), dim_date[year] = 2024, dim_date[month] = 3 ),
    CALCULATETABLE ( SELECTCOLUMNS ( VALUES ( dim_client[client_tier] ), "measure", "Ending AUM", "slice", "tier=" & dim_client[client_tier] & " (2022)", "value", [Ending AUM] * 1 ), dim_date[year] = 2022 ),
    CALCULATETABLE ( SELECTCOLUMNS ( VALUES ( dim_client[client_tier] ), "measure", "Avg AUM per Client", "slice", "tier=" & dim_client[client_tier] & " (2022)", "value", [Avg AUM per Client] * 1 ), dim_date[year] = 2022 ),
    CALCULATETABLE ( SELECTCOLUMNS ( VALUES ( dim_client[client_tier] ), "measure", "AUM-Weighted Alpha", "slice", "tier=" & dim_client[client_tier] & " (2022)", "value", [AUM-Weighted Alpha] * 1 ), dim_date[year] = 2022 ),
    CALCULATETABLE ( SELECTCOLUMNS ( VALUES ( dim_client[client_tier] ), "measure", "Top 10 Client Share", "slice", "tier=" & dim_client[client_tier] & " (2022)", "value", [Top 10 Client Share] * 1 ), dim_date[year] = 2022 ),
    ROW ( "measure", "SUMX of Ending AUM over clients", "slice", "Total", "value", SUMX ( VALUES ( dim_client[client_id] ), [Ending AUM] ) ),
    CALCULATETABLE ( ROW ( "measure", "Effective Fee Rate (bps)", "slice", "year=2024", "value", DIVIDE ( SUM ( fact_fees[amount] ) * 12 * 10000, SUM ( fact_fees[aum_basis] ) ) ), dim_date[year] = 2024 )
)
```

```DAX
// Query 2 of 2 - the text measure Alpha Signal (9 rows). Copy the whole result grid.
EVALUATE
UNION (
    ROW ( "measure", "Alpha Signal", "slice", "Total", "value", [Alpha Signal] ),
    SELECTCOLUMNS ( VALUES ( dim_date[year] ), "measure", "Alpha Signal", "slice", "year=" & dim_date[year], "value", [Alpha Signal] ),
    CALCULATETABLE ( SELECTCOLUMNS ( VALUES ( dim_client[client_tier] ), "measure", "Alpha Signal", "slice", "tier=" & dim_client[client_tier] & " (2024)", "value", [Alpha Signal] ), dim_date[year] = 2024 )
)
```
