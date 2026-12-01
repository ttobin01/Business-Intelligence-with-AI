# HW7: Where Did 2024 Growth Come From? A Two-Page Wildcat Dashboard

**Tyler Tobin** | MIS3060 Business Intelligence with AI | Villanova University

A two-page Power BI report for Wildcat Capital's managing director. It answers: **"Where did 2024 growth come from — markets or new money — and which client segments and regions drove it?"** Every number on the report is reconciled to pandas.

## Folder structure

```
hw07/
├── README.md                     this file
├── design_plan.md                Part A: audience, wireframes, visual choices, interactions, prototypes,
│                                 Claude-assisted formatting measure
├── design/
│   ├── wireframe_page1.png       labeled wireframe, Page 1 (Growth Drivers)
│   ├── wireframe_page2.png       labeled wireframe, Page 2 (Segment Detail)
│   └── prototypes/               Claude Desktop's prototype visuals from the extract
├── scripts/
│   ├── 00_make_extract.py        builds data/growth_extract.csv with pandas
│   └── 01_reconcile_kpis.py      Part D: reconciles the 2024 KPIs (extends the Assignment 6 script)
├── data/
│   ├── growth_extract.csv        75 rows: year × client tier × region
│   └── README.md                 each column labeled balance or flow
├── dashboard/
│   ├── hw07.pbix                 the report (ICE12 model + Assignment 6 measures + Market Change)
│   ├── page1.png                 Page 1, slicers visible (2024)
│   └── page2.png                 Page 2 after drilling through on UHNW
├── reports/
│   ├── powerbi_values.csv        values read from Power BI (DAX query view): measure, slice, value
│   ├── kpi_reconciliation.csv    measure, slice, powerbi_value, pandas_value, abs_diff, match
│   ├── extract_check.csv         2024 extract rows summed to tier and region vs the Power BI values
│   └── extract_cell_check.csv    all 75 extract cells × 4 columns vs the Assignment 6 measure logic
├── claude/
│   ├── design_critique.md        Part E: Claude's suggestions and my decisions
│   ├── before.png · after.png    one accepted change, before and after
│   └── step4_output.txt          Claude Desktop's Split Title draft and the first Power BI test results
└── executive_summary.md          Part F: the audited summary
```

## How to run

Requirements: Python 3.10+ with `pandas` and `numpy`.

The scripts read the eight Wildcat Capital Clean CSVs from `hw06/data/`, the same source files the Assignment 6 script uses. Those files are course data and are not committed. `01_reconcile_kpis.py` imports the Assignment 6 script from `hw06/scripts/`, so `hw06/` must sit next to `hw07/`.

```bash
python hw07/scripts/00_make_extract.py     # -> hw07/data/growth_extract.csv (75 rows)
python hw07/scripts/01_reconcile_kpis.py   # needs hw07/reports/powerbi_values.csv
python hw07/scripts/01_reconcile_kpis.py --self-test   # proves the checks fail on damaged inputs
```

Both scripts check every claim with `check()`, which raises even under `python -O`, so a failed check stops the script.

## Reconciliation (Part D)

**Result: 44 of 44 rows match.**

**How the Power BI values were read:** two DAX queries in DAX query view against `hw07.pbix`. One returns the 43 numeric values; the other returns the Alpha Signal text, because a text value can't share a column with numbers. The result grids are saved as `reports/powerbi_values.csv` (`measure, slice, value`), the same format as Assignment 6.

**What is reconciled, all for 2024:**

| Group | Slice | Measures | Rows |
|---|---|---|---:|
| Page 1 cards, firm level | `year=2024` | Ending AUM, AUM YoY %, Ending AUM LY, Net Flows, Market Change, Organic Growth Rate | 6 |
| Split by tier | `tier=HNW / Retail / UHNW (2024)` | Net Flows, Market Change, Ending AUM, Ending AUM LY | 12 |
| Split by region | `region=… (2024)`, 5 regions | the same 4 | 20 |
| Page 2 cards, one tier | `page2 tier=UHNW (2024)` | Ending AUM, Ending Clients, Avg AUM per Client, Fee Yield (bps), AUM-Weighted Alpha, Alpha Signal | 6 |

**Tolerances:** the same as Assignment 6.

- Currency: $0.01.
- Ratios: 0.0001.
- Counts and text: exact.

**Largest difference:** under $0.00001. It comes from floating-point sums over billions of dollars, not from a different calculation.

**A check on the pandas side itself:** the tiers, and separately the regions, add up to the firm total for each of Net Flows, Market Change, Ending AUM and Ending AUM LY.

| 2024, firm | Power BI | pandas |
|---|---:|---:|
| Ending AUM | $12,729,572,078.86 | $12,729,572,078.86 |
| AUM YoY % | 19.58% | 19.58% |
| Net Flows | $77,513,055.26 | $77,513,055.26 |
| Market Change | $2,007,087,286.60 | $2,007,087,286.60 |
| Organic Growth Rate | 0.73% | 0.73% |

The full table is in `reports/kpi_reconciliation.csv`. The script gives byte-identical output files on pandas 2.3.3 and pandas 3.0.5.

## Extract check (Part D, item 3)

**Result: 32 of 32 match.**

`01_reconcile_kpis.py` takes the 15 rows for 2024 in `data/growth_extract.csv` and does the following:

- It sums them to each tier (3) and each region (5).
- It does this for Ending AUM, Ending AUM LY, Net Flows and Market Change.
- It compares each sum with the matching Power BI row in `kpi_reconciliation.csv`.

The largest difference is $0.000001. The results are in `reports/extract_check.csv`.

So the extract I gave Claude for the prototypes uses the same numbers as the dashboard.

**Cell check: 300 of 300 match.** Matching the 2024 totals doesn't prove every cell is right, because errors could cancel out within a total. So the script also compares **every** cell, all 75 of them for every year, on all 4 columns, with the Assignment 6 measure logic for the same year, tier and region. The results are in `reports/extract_cell_check.csv`.

- **2020:** the extract leaves the prior-year columns blank on purpose. The file also shows what the DAX logic returns there: `[Market Change]` is not blank in 2020, which is why the year slicer leaves out 2020.

**Self-test:** `--self-test` proves the checks fail when they should. Each of these damaged inputs stops the run:

- a Power BI Market Change value off by $0.05;
- one 2024 extract cell off by $0.05;
- a region's rows deleted from the extract;
- a 2024 extract cell blanked;
- one `market_change` cell off by $0.05 (caught by the cell check).

## Filter audit (Part D, item 4)

I read this from the report definition inside `hw07.pbix`: the page and visual JSON files.

**Report level:** no report-level filters.

### Page 1: Growth Drivers

| Visual | Filter or interaction | Effect | Silent? |
|---|---|---|---|
| Year slicer (`dim_date[year]`) | Visual-level filter: year is not 2020 and not blank. Single select, saved at **2024**. Synced with Page 2. | The filter only removes 2020 from the slicer's list. 2020 has no prior year, so Market Change would show the whole balance. The selected year filters every visual on both pages. | No. The selected year is shown in the slicer, the subtitle, the firm-split title and all dynamic alt text. |
| Region slicer (`dim_advisor[region]`) | No filter; default All; multi-select; synced with Page 2 | Filters every fact through `advisor_id` | No. The subtitle names the selected regions (`[Selected Regions]`). |
| Tier chart | Fields are listed in the Filters pane (`client_tier`, Net Flows, Market Change), but **no condition is set** | None | — |
| Region chart, firm split, cards, text boxes | No visual-level filters | — | — |
| **Edited interaction:** tier chart → the 5 KPI cards, the firm split and the subtitle | **None** (does not filter) | Clicking a tier does not change the firm-level numbers | No. The subtitle says "Cards and the firm bar show the firm total for these slicers". |
| **Edited interaction:** region chart → the same 7 visuals | **None** | Same as above | No, same subtitle |
| Tier chart ↔ region chart | Highlight (default) | Clicking UHNW highlights UHNW's part of each region bar and keeps the rest visible | No. The highlight is visible. |

### Page 2: Segment Detail

| Visual | Filter or interaction | Effect | Silent? |
|---|---|---|---|
| Page (drill-through) | Drill-through field `dim_client[client_tier]`. Keep all filters is on. The page binding has no `acceptsFilterContext` override, and the report schema's default, `Default`, means the filter context flows to the drill-through page. | Shows only the tier you drilled from. The year and region selections carry over from Page 1. | No. The subtitle (`[Page 2 Subtitle]`) names the tier, the year and the regions. |
| Year and region slicers | The same synced slicers as Page 1, including the 2020 exclusion | Same as Page 1 | No, visible on the page |
| Top 10 table | Visual-level **Top N** filter: `client_id`, top 10 by `[Ending AUM]`. The other fields have no condition. | Shows the 10 largest clients in the tier, year and regions | No. The title says "Top 10 clients by ending AUM", and the Total row is only the total of these 10. |
| Cards, AUM trend, subtitle, back button | No visual-level filters; no edited interactions | — | — |

**Conclusion:**

- Only the slicers, the drill-through and the Top N filter change any number.
- Each of them is named on the page.
- The two edited interactions are explained in the Page 1 subtitle.
- No filter changes a number silently.

## Code review findings (Claude Code in VS Code)

I asked Claude Code to review both scripts against the assignment: the grain, the December balance, the 2020 blanks, the Net Flows definition, the reuse of Assignment 6, Market Change, the region filter, the extract check, checks that pass by construction, blank handling, and edge cases.

**Its verdict:** both scripts meet the requirements, and no bug changes a number. It ran them and got 75 rows, 44 of 44 and 32 of 32.

I checked each finding against the code and the data before acting on it. After the changes, `growth_extract.csv`, `kpi_reconciliation.csv` and `extract_check.csv` are byte-identical to before (md5).

| # | What Claude Code flagged | Real? | What I did |
|---|---|---|---|
| 1 | In Power BI, 2020's `[Market Change]` is not blank: BLANK LY counts as 0, so it equals End − Net Flows. The docstring's "([Market Change])" label is wrong for 2020. | **Yes.** The new cell check shows it, for example UHNW Northeast 2020: $2,235,434,636.81. | I corrected the docstring and `data/README.md`, and the cell check now reports the DAX value next to the extract's blank. |
| 2 | The market-change identity check can't fail, because the value is computed with that formula. | **Yes** | I kept it, labelled as a guard against later edits, and added real checks (rows 3–5). |
| 3 | There's no check that `ending_aum_ly` for year y equals the same cell's `ending_aum` for y − 1. | **Yes** | I added it. I tested it by damaging one 2023 cell, and the check caught it. |
| 4 | The extract doesn't check that dates are in `dim_date`. | **Yes**, it was missing. All dates were already inside (`dim_date` runs from 2020-01-01 to 2024-12-31). | I added the `dim_date` load (1,827 rows) and the date check. |
| 5 | A cell with no deposits or withdrawals would be 0 in pandas but BLANK in DAX. | **Yes**, in theory. All 75 cells have at least 17 cash flows. | I added a check that stops the script if a cell has none. |
| 6 | The region filter claim "exactly as in the model" is unverified. The data can't tell fact → `dim_advisor` apart from `dim_client` → `dim_advisor`, because no client ever changes advisor. | **Yes.** I confirmed 0 advisor changes in all three fact tables. I then read the relationships in `hw07.pbix`: each fact table has an active `advisor_id` → `dim_advisor` relationship, and there is no `dim_client` → `dim_advisor` relationship. | I rewrote the docstring to cite the verified relationships and to say that the data alone can't distinguish the two paths. |
| 7 | The extract check misses: only 2024, only totals, missing members skipped silently, and no assertion of 32 rows. | **Yes** | I added assertions: 15 rows for 2024, no blanks, all 3 tiers and 5 regions present, 32 rows. I also added the 300-row **cell check** for all years. |
| 8 | The extract check uses only the $0.01 tolerance, not the 1e-9 relative check. | **No change.** The source data and the extract are both in cents, so a $0.01 tolerance can't hide a real difference. | I documented the reason in the function. |
| 9 | The parts-add-to-firm check has little power. | **Partly.** It would only catch a missing member. | I kept it; the new member-count assertions and the cell check now do the stronger test. |
| 10 | There is no `--self-test`, unlike Assignment 6. | **Yes** | I added `--self-test` with 5 damaged inputs. Each one fails the run. |
| 11 | `dim_advisor`'s row count (25) isn't checked in the reconcile script. | **Yes** | I added it. |
| 12 | Edge case: transactions after the last snapshot. Flows from 2–31 December count in that year's net flows, but the balance is from 1 December. | **Yes, and it's a real limitation.** Measured over the same window as the balances, 2024 net flows are $76,481,251.79 instead of $77,513,055.26. The difference is $1.03M, 0.05% of the AUM change. | I documented it in `data/README.md`. The Power BI measures use calendar years the same way, so the reconciliation is unaffected. The conclusion (96% from market change) doesn't change. |
| 13 | Other edge cases: a client switching advisors mid-year, a client leaving before December, a tier/region with no prior year, negative net flows, several regions selected, and text-case quirks. | **Not in this data, or already handled:** no advisor changes (row 6); 175 clients left in 2023 (noted in the data README); every cell has a prior year after 2020; two cells have negative net flows (UHNW Midwest 2021, UHNW West 2023) and the cell check matches them; `txn_type` is checked against the exact six codes. | No change needed. I documented the coverage here. |
