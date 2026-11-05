# Claude DAX session (Part D, step 2)

**Workflow:** the Draft step of Draft → Test → Debug → Review.

**Measure:** 9, `AUM-Weighted Alpha`.

**Tool:** a new chat in Claude Desktop, separate from the session that drafted the other measures.

Below are my prompt and Claude's full response, copied word for word. I only added Markdown code fences, bullets and table pipes so it displays properly on GitHub. The metadata pasted into the prompt is the same text as in `model_metadata.md`.

---

## My prompt

I'm building a DAX measure in Power BI for my Wildcat Capital star schema. My model metadata (columns, relationships and existing measures, exported with INFO.VIEW) is pasted below. Use only the table, column and measure names that appear in it.

What the metadata can't tell you:
- `fact_portfolio_snapshot` has one row per client per month. `snapshot_date` is always the 1st of the month.
- `aum` is a balance (semi-additive). It can be summed across clients on one date, but never across months.
- `active_alpha_ytd` is a year-to-date return (the client's return minus its benchmark's), so it is non-additive: it must never be summed or simply averaged.
- `is_return_suspect` is a 0/1 flag. 1 means the return is distorted by deposits and withdrawals.
- `dim_date` is the marked date table, joined to `fact_portfolio_snapshot[snapshot_date]` on `dim_date[date]`. The existing measure `[Ending AUM]` already finds the last snapshot date with LASTNONBLANK.

Business definition: **AUM-Weighted Alpha** = `active_alpha_ytd` weighted by `aum`, at the last snapshot in the current filter, excluding rows with `is_return_suspect = 1`.

Please give me:
1. the DAX measure (named AUM-Weighted Alpha, in the _Measures table, using DIVIDE);
2. a plain explanation of its filter context: which rows it sees at the grand total, in a table by `dim_date[year]`, and in a table by `dim_client[client_tier]` filtered to 2024;
3. a DAX query I can run in DAX query view to test it at the grand total, by year, and by client tier for 2024.

[=== Query 1: INFO.VIEW.COLUMNS (excluding RowNumber) ===
```
[Table]	[Column]	[DataType]	[DAX formula]	[IsHidden]
DateTableTemplate_b50879b8-a09d-4fd7-b9a6-7a34995295aa	Date	Date		true
DateTableTemplate_b50879b8-a09d-4fd7-b9a6-7a34995295aa	Day	Integer	DAY([Date])	true
DateTableTemplate_b50879b8-a09d-4fd7-b9a6-7a34995295aa	Quarter	Text	"Qtr " & [QuarterNo]	true
DateTableTemplate_b50879b8-a09d-4fd7-b9a6-7a34995295aa	QuarterNo	Integer	INT(([MonthNo] + 2) / 3)	true
DateTableTemplate_b50879b8-a09d-4fd7-b9a6-7a34995295aa	Month	Text	FORMAT([Date], "MMMM")	true
DateTableTemplate_b50879b8-a09d-4fd7-b9a6-7a34995295aa	MonthNo	Integer	MONTH([Date])	true
DateTableTemplate_b50879b8-a09d-4fd7-b9a6-7a34995295aa	Year	Integer	YEAR([Date])	true
dim_advisor	years_experience	Integer		false
dim_advisor	certifications	Text		false
dim_advisor	advisor_id	Integer		false
dim_advisor	first_name	Text		false
dim_advisor	last_name	Text		false
dim_advisor	region	Text		false
dim_advisor	aum_target_mm	Integer		false
dim_benchmark	ticker_proxy	Text		false
dim_benchmark	asset_class	Text		false
dim_benchmark	name	Text		false
dim_benchmark	benchmark_id	Integer		false
dim_client	client_since	Date		false
dim_client	first_name	Text		false
dim_client	primary_account_type	Text		false
dim_client	client_tier	Text		false
dim_client	risk_profile	Text		false
dim_client	zip_code	Text		false
dim_client	state	Text		false
dim_client	city	Text		false
dim_client	age	Integer		false
dim_client	last_name	Text		false
dim_client	initial_aum	Number		false
dim_client	client_id	Integer		false
dim_client	is_active	True/False		false
dim_client	advisor_id	Integer		false
dim_date	is_quarter_end	Integer		false
dim_date	is_year_end	Integer		false
dim_date	is_trading_day	Integer		false
dim_date	Year	Integer		false
dim_date	Date	Date		false
dim_date	date_id	Integer		false
dim_date	Month	Integer		false
dim_date	Quarter	Integer		false
dim_date	month_name	Text		false
dim_date	week_of_year	Integer		false
dim_date	day_of_week	Text		false
dim_date	is_month_end	Integer		false
dim_security	expense_ratio_bps	Integer		false
dim_security	security_id	Integer		false
dim_security	ticker	Text		false
dim_security	name	Text		false
dim_security	asset_class	Text		false
dim_security	sector	Text		false
dim_security	benchmark_id	Integer		false
dim_security	is_etf	True/False		false
fact_fees	client_id	Integer		false
fact_fees	amount	Number		false
fact_fees	bps_charged	Number		false
fact_fees	aum_basis	Number		false
fact_fees	fee_type	Text		false
fact_fees	fee_date	Date		false
fact_fees	advisor_id	Integer		false
fact_fees	fee_id	Integer		false
fact_portfolio_snapshot	aum	Number		false
fact_portfolio_snapshot	Year	Integer		false
fact_portfolio_snapshot	snapshot_date	Date		false
fact_portfolio_snapshot	benchmark_id	Integer		false
fact_portfolio_snapshot	advisor_id	Integer		false
fact_portfolio_snapshot	client_id	Integer		false
fact_portfolio_snapshot	snapshot_id	Integer		false
fact_portfolio_snapshot	is_return_suspect	Integer		false
fact_portfolio_snapshot	account_type	Text		false
fact_portfolio_snapshot	cash_pct	Number		false
fact_portfolio_snapshot	active_alpha_ytd	Number		false
fact_portfolio_snapshot	benchmark_return_ytd	Number		false
fact_portfolio_snapshot	return_ytd	Number		false
fact_portfolio_snapshot	Month	Integer		false
fact_transactions	txn_id	Integer		false
fact_transactions	amount	Number		false
fact_transactions	price	Number		false
fact_transactions	shares	Number		false
fact_transactions	txn_type	Text		false
fact_transactions	txn_date	Date		false
fact_transactions	security_id	Integer		false
fact_transactions	advisor_id	Integer		false
fact_transactions	client_id	Integer		false
fact_transactions	is_post_departure_txn	Integer		false
LocalDateTable_976ce71a-eea0-49bb-b089-dd421adaa4b8	Month	Text	FORMAT([Date], "MMMM")	true
LocalDateTable_976ce71a-eea0-49bb-b089-dd421adaa4b8	QuarterNo	Integer	INT(([MonthNo] + 2) / 3)	true
LocalDateTable_976ce71a-eea0-49bb-b089-dd421adaa4b8	Quarter	Text	"Qtr " & [QuarterNo]	true
LocalDateTable_976ce71a-eea0-49bb-b089-dd421adaa4b8	Day	Integer	DAY([Date])	true
LocalDateTable_976ce71a-eea0-49bb-b089-dd421adaa4b8	Date	Date		true
LocalDateTable_976ce71a-eea0-49bb-b089-dd421adaa4b8	Year	Integer	YEAR([Date])	true
LocalDateTable_976ce71a-eea0-49bb-b089-dd421adaa4b8	MonthNo	Integer	MONTH([Date])	true
```

=== Query 2: INFO.VIEW.RELATIONSHIPS ===
```
[ID]	[Name]	[Relationship]	[Model]	[IsActive]	[CrossFilteringBehavior]	[RelyOnReferentialIntegrity]	[FromTable]	[FromColumn]	[FromCardinality]	[ToTable]	[ToColumn]	[ToCardinality]	[State]	[SecurityFilteringBehavior]
2450	AutoDetected_47d2c78f-3915-4351-b30d-fc5f654a65f4	'fact_transactions'[advisor_id] *[<-]1 'dim_advisor'[advisor_id]	80f09b11-daf6-4dae-8d9b-186de3e966ea	true	OneDirection	false	fact_transactions	advisor_id	Many	dim_advisor	advisor_id	One	Ready	Single
3424	AutoDetected_080dc0c9-a847-4102-8fe6-5527ad4e80b2	'fact_transactions'[client_id] *[<-]1 'dim_client'[client_id]	80f09b11-daf6-4dae-8d9b-186de3e966ea	true	OneDirection	false	fact_transactions	client_id	Many	dim_client	client_id	One	Ready	Single
4453	AutoDetected_2f815d05-ddf4-42b9-bf11-303f56a168d6	'fact_transactions'[security_id] *[<-]1 'dim_security'[security_id]	80f09b11-daf6-4dae-8d9b-186de3e966ea	true	OneDirection	false	fact_transactions	security_id	Many	dim_security	security_id	One	Ready	Single
4712	6deec966-5197-f019-8717-87cd3326e62d	'fact_transactions'[txn_date] *[<-]1 'dim_date'[date]	80f09b11-daf6-4dae-8d9b-186de3e966ea	true	OneDirection	false	fact_transactions	txn_date	Many	dim_date	date	One	Ready	Single
2451	AutoDetected_515f758c-a4c4-4e3e-8414-fe1239270ac5	'fact_portfolio_snapshot'[advisor_id] *[<-]1 'dim_advisor'[advisor_id]	80f09b11-daf6-4dae-8d9b-186de3e966ea	true	OneDirection	false	fact_portfolio_snapshot	advisor_id	Many	dim_advisor	advisor_id	One	Ready	Single
2639	AutoDetected_27290db9-48a2-4230-a18e-ac5fca16ab64	'fact_portfolio_snapshot'[benchmark_id] *[<-]1 'dim_benchmark'[benchmark_id]	80f09b11-daf6-4dae-8d9b-186de3e966ea	true	OneDirection	false	fact_portfolio_snapshot	benchmark_id	Many	dim_benchmark	benchmark_id	One	Ready	Single
3425	AutoDetected_8da07bbb-379a-44b4-8620-2cb9df480b79	'fact_portfolio_snapshot'[client_id] *[<-]1 'dim_client'[client_id]	80f09b11-daf6-4dae-8d9b-186de3e966ea	true	OneDirection	false	fact_portfolio_snapshot	client_id	Many	dim_client	client_id	One	Ready	Single
4695	aa81e5e4-13d7-2473-c80b-1050d4fb268e	'fact_portfolio_snapshot'[snapshot_date] *[<-]1 'dim_date'[date]	80f09b11-daf6-4dae-8d9b-186de3e966ea	true	OneDirection	false	fact_portfolio_snapshot	snapshot_date	Many	dim_date	date	One	Ready	Single
2452	AutoDetected_13cb45f8-9f1d-42c6-9326-a4402ef86ceb	'fact_fees'[advisor_id] *[<-]1 'dim_advisor'[advisor_id]	80f09b11-daf6-4dae-8d9b-186de3e966ea	true	OneDirection	false	fact_fees	advisor_id	Many	dim_advisor	advisor_id	One	Ready	Single
3426	AutoDetected_6b7ee019-ebcc-4ab0-a5f6-23016186f549	'fact_fees'[client_id] *[<-]1 'dim_client'[client_id]	80f09b11-daf6-4dae-8d9b-186de3e966ea	true	OneDirection	false	fact_fees	client_id	Many	dim_client	client_id	One	Ready	Single
4678	fbd94a81-c893-0c31-c79a-9a0f84f664a0	'fact_fees'[fee_date] *[<-]1 'dim_date'[date]	80f09b11-daf6-4dae-8d9b-186de3e966ea	true	OneDirection	false	fact_fees	fee_date	Many	dim_date	date	One	Ready	Single
2662	371030ed-f05a-47f6-a233-06998810b983	'dim_client'[client_since] *[<-]1 'LocalDateTable_976ce71a-eea0-49bb-b089-dd421adaa4b8'[Date]	80f09b11-daf6-4dae-8d9b-186de3e966ea	true	OneDirection	false	dim_client	client_since	Many	LocalDateTable_976ce71a-eea0-49bb-b089-dd421adaa4b8	date	One	Ready	Single
4454	AutoDetected_031cb484-3962-4004-9c23-08d705a8563e	'dim_security'[benchmark_id] *[<-]1 'dim_benchmark'[benchmark_id]	80f09b11-daf6-4dae-8d9b-186de3e966ea	true	OneDirection	false	dim_security	benchmark_id	Many	dim_benchmark	benchmark_id	One	Ready	Single
```

=== Query 3: INFO.VIEW.MEASURES ===
```
[Table]	[Measure]	[DAX formula]	[FormatString]	[State]
_Measures	Total Fees	SUM ( fact_fees[amount] )		Valid
_Measures	Net Flows	CALCULATE ( SUM ( fact_transactions[amount] ), fact_transactions[txn_type] = "Deposit" ) - CALCULATE ( SUM ( fact_transactions[amount] ), fact_transactions[txn_type] = "Withdrawal" )		Valid
_Measures	AUM (naive SUM)	SUM ( fact_portfolio_snapshot[aum] )		Valid
_Measures	Ending AUM	CALCULATE ( SUM ( fact_portfolio_snapshot[aum] ), LASTNONBLANK ( dim_date[date], CALCULATE ( COUNTROWS ( fact_portfolio_snapshot ) ) ) )		Valid
_Measures	Ending Clients	CALCULATE ( DISTINCTCOUNT ( fact_portfolio_snapshot[client_id] ), LASTNONBLANK ( dim_date[date], CALCULATE ( COUNTROWS ( fact_portfolio_snapshot ) ) ) )		Valid
_Measures	Avg AUM per Client	DIVIDE ( [Ending AUM], [Ending Clients] )		Valid
_Measures	Ending AUM LY	CALCULATE ( [Ending AUM], SAMEPERIODLASTYEAR ( dim_date[date] ) )		Valid
_Measures	AUM YoY %	DIVIDE ( [Ending AUM] - [Ending AUM LY], [Ending AUM LY] )		Valid
_Measures	Ending AUM PM	CALCULATE ( [Ending AUM], DATEADD ( dim_date[date], -1, MONTH ) )		Valid
_Measures	AUM MoM %	DIVIDE ( [Ending AUM] - [Ending AUM PM], [Ending AUM PM] )		Valid
_Measures	Avg Monthly AUM	DIVIDE ( SUM ( fact_portfolio_snapshot[aum] ), DISTINCTCOUNT ( fact_portfolio_snapshot[snapshot_date] ) )		Valid
_Measures	Fee Yield (bps)	DIVIDE ( [Total Fees] * 12 * 10000, SUM ( fact_portfolio_snapshot[aum] ) )		Valid
_Measures	Organic Growth Rate	DIVIDE ( [Net Flows], [Ending AUM LY] )		Valid
_Measures	Top 10 Client Share	VAR Top10Clients = TOPN ( 10, VALUES ( dim_client[client_id] ), [Ending AUM] ) RETURN DIVIDE ( CALCULATE ( [Ending AUM], Top10Clients ), [Ending AUM] )		Valid
```
]

---

## Claude's response

1. The measure

Create this in _Measures:

```dax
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

The measure makes three design choices:

- The date is chosen before any rows are excluded. LastSnapshotDate uses the same LASTNONBLANK test as [Ending AUM], so both measures always land on the same month. The suspect rows are removed only after that.
- If every row on that date is suspect, the measure returns BLANK. It does not quietly fall back to an older month.
- Rows with a blank active_alpha_ytd are dropped from both sides of the ratio. Otherwise their AUM would count in the weight but add nothing to the numerator, which would pull the result toward zero.

The ratio is a true weighted mean, Σ(alpha × AUM) / Σ(AUM). Alpha itself is never summed or simply averaged.

Set the format string to 0.00% if alpha is stored as a decimal fraction.

2. Filter context

The measure works in two steps:

- LASTNONBLANK walks the dim_date[Date] values visible in the current context and keeps the last one where the fact table has rows. The fact rows it counts are filtered by every dimension in context, such as a client tier.
- CALCULATETABLE replaces the date filter with that single date. All other filters stay, for example the tier. FILTER then drops suspect rows and rows with blank alpha.

What that means in each place you asked about:

| Where it’s evaluated | Date it lands on | Rows it weights |
|---|---|---|
| Grand total (no filters) | The latest snapshot in the model | Every client on that date, minus suspect and blank-alpha rows |
| A dim_date[Year] row | That year’s last snapshot: 1 Dec for complete years, the latest loaded month for the current year | Clients on that date, after the same exclusions |
| Total row of the year table | Same as the grand total | Same as the grand total. It is not a blend of years |
| A dim_client[client_tier] row, 2024 | The last 2024 date on which that tier has rows, normally 1 Dec 2024 | That tier’s clients on that date, after exclusions |
| Total row of the tier table | The last 2024 date with any rows, normally 1 Dec 2024 | All clients on that date, after exclusions |

Totals are recomputed, not summed or averaged. The tier table’s total equals the average of the tier rows weighted by each tier’s clean AUM, but only if every tier lands on the same date.

If a tier had no clients in December 2024, its row falls back to its own last month, just as [Ending AUM] does. The total will then not reconcile with the rows.

Check your date convention. The value for a year comes from the 1 Dec snapshot’s YTD alpha.

- If your 1st-of-month snapshots actually carry the previous month-end’s values, then 1 Dec holds November YTD. The full-year figure would sit in the next January’s row, under the next year.
- A quick test: if the 1 Jan rows show return_ytd values that look like full-year returns rather than near zero, the dates are lagged.

Column names. Your column list shows dim_date[Date] and [Year], while the relationships and existing measures use [date]. DAX names are case-insensitive, so either works; I used the column-list spelling.

3. Test query

```dax
DEFINE
    MEASURE _Measures[Test Alpha Check] =
        VAR LastDate = MAX ( fact_portfolio_snapshot[snapshot_date] )
        VAR CleanRows =
            FILTER (
                fact_portfolio_snapshot,
                fact_portfolio_snapshot[snapshot_date] = LastDate
                    && fact_portfolio_snapshot[is_return_suspect] <> 1
                    && NOT ISBLANK ( fact_portfolio_snapshot[active_alpha_ytd] )
            )
        RETURN
            DIVIDE (
                SUMX ( CleanRows, fact_portfolio_snapshot[active_alpha_ytd] * fact_portfolio_snapshot[aum] ),
                SUMX ( CleanRows, fact_portfolio_snapshot[aum] )
            )
    MEASURE _Measures[Test Last Snapshot] =
        MAX ( fact_portfolio_snapshot[snapshot_date] )
    MEASURE _Measures[Test Clean AUM] =
        VAR LastDate = MAX ( fact_portfolio_snapshot[snapshot_date] )
        RETURN
            SUMX (
                FILTER (
                    fact_portfolio_snapshot,
                    fact_portfolio_snapshot[snapshot_date] = LastDate
                        && fact_portfolio_snapshot[is_return_suspect] <> 1
                        && NOT ISBLANK ( fact_portfolio_snapshot[active_alpha_ytd] )
                ),
                fact_portfolio_snapshot[aum]
            )

-- 1. Grand total
EVALUATE
ROW (
    "AUM-Weighted Alpha", [AUM-Weighted Alpha],
    "Check", [Test Alpha Check],
    "Last Snapshot", [Test Last Snapshot],
    "Clean AUM", [Test Clean AUM],
    "Ending AUM", [Ending AUM]
)

-- 2. By year
EVALUATE
SUMMARIZECOLUMNS (
    dim_date[Year],
    "AUM-Weighted Alpha", [AUM-Weighted Alpha],
    "Check", [Test Alpha Check],
    "Last Snapshot", [Test Last Snapshot],
    "Clean AUM", [Test Clean AUM],
    "Ending AUM", [Ending AUM]
)
ORDER BY dim_date[Year]

-- 3. By client tier, 2024 (Is Total = TRUE is the total row)
EVALUATE
SUMMARIZECOLUMNS (
    ROLLUPADDISSUBTOTAL ( dim_client[client_tier], "Is Total" ),
    TREATAS ( { 2024 }, dim_date[Year] ),
    "AUM-Weighted Alpha", [AUM-Weighted Alpha],
    "Check", [Test Alpha Check],
    "Last Snapshot", [Test Last Snapshot],
    "Clean AUM", [Test Clean AUM],
    "Ending AUM", [Ending AUM]
)
ORDER BY [Is Total], dim_client[client_tier]
```

How to read the results:

- Check: finds the date with MAX on the fact table instead of LASTNONBLANK on dim_date. It should equal AUM-Weighted Alpha on every row; a mismatch points to a date-logic or relationship problem.
- Last Snapshot: should read 1 Dec for each complete year.
- Ending AUM − Clean AUM: the AUM excluded as suspect or missing alpha.

The three EVALUATE statements appear as separate result tables in DAX query view.

Before running it: the query assumes the measure is already in the model. To test it first, add MEASURE _Measures[AUM-Weighted Alpha] = … with the body above to the DEFINE block. DAX query view will then offer to add it to the model for you.

Both pieces are also saved in aum_weighted_alpha.dax.

**Attached file: aum_weighted_alpha.dax**

```dax
-- =====================================================================
-- 1. MEASURE  (Home table: _Measures)
-- =====================================================================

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


-- =====================================================================
-- 2. TEST QUERY  (paste everything below into DAX query view)
-- =====================================================================

DEFINE
    -- Cross-check: finds the last date with MAX on the fact table instead of
    -- LASTNONBLANK on dim_date. Should equal [AUM-Weighted Alpha] on every row.
    MEASURE _Measures[Test Alpha Check] =
        VAR LastDate = MAX ( fact_portfolio_snapshot[snapshot_date] )
        VAR CleanRows =
            FILTER (
                fact_portfolio_snapshot,
                fact_portfolio_snapshot[snapshot_date] = LastDate
                    && fact_portfolio_snapshot[is_return_suspect] <> 1
                    && NOT ISBLANK ( fact_portfolio_snapshot[active_alpha_ytd] )
            )
        RETURN
            DIVIDE (
                SUMX ( CleanRows, fact_portfolio_snapshot[active_alpha_ytd] * fact_portfolio_snapshot[aum] ),
                SUMX ( CleanRows, fact_portfolio_snapshot[aum] )
            )

    -- The snapshot date the measure lands on
    MEASURE _Measures[Test Last Snapshot] =
        MAX ( fact_portfolio_snapshot[snapshot_date] )

    -- The weight (denominator): AUM on that date after exclusions
    MEASURE _Measures[Test Clean AUM] =
        VAR LastDate = MAX ( fact_portfolio_snapshot[snapshot_date] )
        RETURN
            SUMX (
                FILTER (
                    fact_portfolio_snapshot,
                    fact_portfolio_snapshot[snapshot_date] = LastDate
                        && fact_portfolio_snapshot[is_return_suspect] <> 1
                        && NOT ISBLANK ( fact_portfolio_snapshot[active_alpha_ytd] )
                ),
                fact_portfolio_snapshot[aum]
            )

-- 1. Grand total
EVALUATE
ROW (
    "AUM-Weighted Alpha", [AUM-Weighted Alpha],
    "Check", [Test Alpha Check],
    "Last Snapshot", [Test Last Snapshot],
    "Clean AUM", [Test Clean AUM],
    "Ending AUM", [Ending AUM]
)

-- 2. By year
EVALUATE
SUMMARIZECOLUMNS (
    dim_date[Year],
    "AUM-Weighted Alpha", [AUM-Weighted Alpha],
    "Check", [Test Alpha Check],
    "Last Snapshot", [Test Last Snapshot],
    "Clean AUM", [Test Clean AUM],
    "Ending AUM", [Ending AUM]
)
ORDER BY dim_date[Year]

-- 3. By client tier, 2024 (row with Is Total = TRUE is the total)
EVALUATE
SUMMARIZECOLUMNS (
    ROLLUPADDISSUBTOTAL ( dim_client[client_tier], "Is Total" ),
    TREATAS ( { 2024 }, dim_date[Year] ),
    "AUM-Weighted Alpha", [AUM-Weighted Alpha],
    "Check", [Test Alpha Check],
    "Last Snapshot", [Test Last Snapshot],
    "Clean AUM", [Test Clean AUM],
    "Ending AUM", [Ending AUM]
)
ORDER BY [Is Total], dim_client[client_tier]
```
