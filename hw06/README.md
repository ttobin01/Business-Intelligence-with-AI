# HW6: DAX Measure Library — AUM & Performance

**Tyler Tobin** | MIS3060 Business Intelligence with AI | Villanova University

This folder adds a library of DAX measures for Wildcat Capital's portfolio snapshot to the posted `Wildcat_Star_Model.pbix`, and proves every number with an independent pandas calculation.

## Folder structure

```
hw06/
├── README.md                          this file
├── powerbi/
│   ├── hw06.pbix                      the posted model + _Measures table + "Measures" report page
│   └── measures.md                    Part A (DAX, pattern, meaning), Part C answers, export queries
├── scripts/
│   └── 01_reconcile_measures.py       Part B: recomputes every measure in pandas and reconciles it
├── reports/
│   ├── powerbi_export.txt             the two result grids copied from DAX query view, as pasted
│   ├── powerbi_values.csv             the same values as a CSV (measure, slice, value)
│   ├── pandas_values.csv              the same measures computed in pandas
│   ├── measure_reconciliation.csv     measure, slice, powerbi_value, pandas_value, abs_diff, match
│   └── part_c_evidence.csv            every number quoted in the Part C answers, computed and checked
├── claude/
│   ├── model_metadata.md              INFO.VIEW export of the model (Part D)
│   ├── dax_session.md                 my prompt and Claude's full response (Part D)
│   └── verification.md                how I tested and judged Claude's measure (Part D)
└── data/                              the 8 Wildcat Capital Clean CSVs (course data, not committed)
```

## How to run

Requirements: Python 3.10+ with `pandas` and `numpy`.

1. Copy the eight `Wildcat Capital Clean` CSVs into `hw06/data/`.
2. From the repository root, run:

```bash
python hw06/scripts/01_reconcile_measures.py              # reconcile against reports/powerbi_values.csv
python hw06/scripts/01_reconcile_measures.py --self-test  # show that the reconciler fails when it should
```

**How the pandas side works.** The script reads the CSVs as text and rebuilds every measure for the same filter context the DAX measure sees:

- the last snapshot date in each slice;
- the dates moved back by `SAMEPERIODLASTYEAR` and `DATEADD`;
- the clients in the slice for `TOPN`;
- DAX's BLANK rules: a SUM over no rows is blank, not 0, and `DIVIDE` returns blank when the denominator is 0 or blank.

It never reads a number from Power BI to compute its own values. It also computes and checks every number used in the Part C answers and saves them to `reports/part_c_evidence.csv`.

**How a row counts as a match.** The `match` column uses the assignment's tolerance: $0.01 for currency and 0.0001 for ratios. Because both sides are double-precision sums of 2-decimal data, the script also requires two stricter conditions:

- every number agrees to 1e-9 relative, and counts agree exactly;
- a blank is accepted only where one is expected, meaning the 2020 prior-year values and January 2020's prior month.

The script stops with an error if any row is missing, extra, duplicated or mismatched.

`--self-test` damages a perfect export in seven ways and checks that the reconciler fails on each one:

- a small ratio off by 1e-6;
- a currency value off by $0.05;
- a blanked cell;
- a deleted row;
- a duplicated row;
- an expected blank filled in;
- a changed `Alpha Signal` label.

It also rejects formatted values such as `$12.73B`.

**Slices covered** (117 rows):

| Slice | Measures |
|---|---|
| Grand total | every measure, including `AUM (naive SUM)` |
| Each year 2020–2024 | measures 0, 1, 4, 6–10 |
| Each client tier, 2024 | measures 1, 3, 4, 7–11, plus Net Flows (used in Part C (d)) |
| December 2024 | measures 1 and 5 |

Extra slices that the required ones cannot test:

- **June 2023:** different from the grand total.
- **January 2020:** no prior month, so it should be blank.
- **March 2024:** the prior month is a leap-year February.
- **Each tier in 2022:** some clients left in 2022–23.

Two Part C numbers are also reconciled to Power BI: the SUMX-over-clients total and the 2024 Effective Fee Rate.

## Power BI values

`reports/powerbi_values.csv` was exported from Power BI with the two DAX queries in `powerbi/measures.md` (Appendix):

- **Query 1:** 108 numeric rows.
- **Query 2:** 9 `Alpha Signal` rows.

Each value is multiplied by 1, so the export carries the raw number, not a formatted string.

## Notes on the posted model

- **Date table not marked:** the posted `Wildcat_Star_Model.pbix` arrived with `dim_date` **not** marked as the date table, although the assignment says it is. I marked it on `dim_date[date]` before adding the time-intelligence measures.
- **Twelve relationships, not eleven:** the posted model has **12** relationships, not the 11 the handout mentions. The extra one is `dim_security[benchmark_id] → dim_benchmark`. I left the relationships unchanged, so the reconciliation uses the same model as everyone else.

## Reconciliation result

**117 of 117 rows match on the first run.**

| Check | Result |
|---|---|
| Largest difference | $0.00024, on the five-year `AUM (naive SUM)` of $566.7 billion, which is floating-point rounding |
| Largest relative difference | 2e-15 |
| Blanks | 5, exactly the expected ones (the 2020 prior-year values and January 2020's prior month), and blank on both sides |

Both tools also make the same mistake on purpose: `AUM (naive SUM)` is $566,681,084,542.48 in both Power BI and pandas, against a true Ending AUM of $12,729,572,078.86.

**No row failed at first, so there was no mismatch to fix.** The one correction happened earlier: I marked `dim_date` as the date table before building the time-intelligence measures, because the posted model did not have it marked.

**How the export became the CSV.** I copied the two result grids from DAX query view into `reports/powerbi_export.txt`, exactly as pasted. Converting that file to `reports/powerbi_values.csv` only removed the two header lines and turned tabs into commas; no value was changed.

**Saved model.** I also checked the saved `powerbi/hw06.pbix` itself:

- **Measures:** all 16 are in `_Measures`, and their DAX is identical to `powerbi/measures.md`.
- **Format strings:** every measure has one (currency, `#,0`, `0.00%` or `0.00`); `Alpha Signal` is text and needs none.
- **Model:** `dim_date` is marked as the date table, and the 12 relationships are unchanged.
- **Measures page:** the saved, open page is named **Measures**. It has the 4 cards, the year table, and the tier table with a visual-level filter of `dim_date[year] = 2024`.

## Code review findings (Claude Code in VS Code) and what I did about them

Claude Code found no bug in how the pandas side follows the DAX filter context: last date per slice, the date shifts, TOPN over the clients in the filter, and the 2020 blanks. Its findings were about what the reconciliation could prove, and about claims made around it.

| # | Claude Code flagged | What I did |
|---|---|---|
| 1 | Nothing had been reconciled yet, but `measures.md` said every number "was reconciled" and "matches Power BI". | **Fixed the wording.** The reconciliation runs once `powerbi_values.csv` is exported, and the result is reported above. |
| 2 | Most Part C numbers were not produced by the script (the 175 departed clients, the 1,684 unbilled client-months, the suspect-row alpha table, Net Flows by tier, and others). | **Fixed.** A new `part_c_evidence()` function computes every Part C number and `check()`s the key claims: the SUMX gap equals the departed clients' last balances, and Fee Yield on billed months equals the Effective Fee Rate. The numbers are saved to `reports/part_c_evidence.csv`. Net Flows by tier is now also reconciled to Power BI. |
| 3 | `RATIO_TOL = 0.0001` is absolute, so a 10% error in a small ratio (UHNW organic growth, 0.001) would pass. | **Fixed.** `match` keeps the assignment's tolerance, but the script also requires 1e-9 relative agreement, and exact agreement for counts. |
| 4 | "Both blank = match" accepted a blank in any cell. | **Fixed.** Only five cells may be blank: the three 2020 prior-year values and January 2020's prior month and MoM %. Any other blank fails. |
| 5 | Pandas returned 0 where DAX returns BLANK (SUM over no rows), and NaN where DAX returns −100% (no current AUM but a prior-year value). | **Fixed.** New `dsum`, `dsub` and `div` helpers copy DAX's BLANK rules. I tested a slice of departed clients: YoY = −100% and Fee Yield is blank, as in DAX. |
| 6 | Some slices cannot detect a broken date filter. December 2024 and 2024 give the same values as the grand total. | **Fixed.** Added June 2023, January 2020, March 2024 (leap-year February) and the tiers in 2022, to both the script and the DAX export query. |
| 7 | Unchecked assumptions: snapshots dated the 1st (needed for the date-by-date shift), case-sensitive `txn_type`, and that the alpha measure picks its date before dropping suspects. | **Fixed.** The script now checks that every snapshot and fee is dated the 1st, that every slice is made of whole months, and that `txn_type` has exactly the six expected values. Claude's final measure 9 picks the date first, the same as pandas. |
| 8 | The reconciliation only proves Power BI runs the formulas as written, not that they make sense. Example: grand-total Organic Growth Rate divides five years of flows by Dec-2023 AUM, and Net Flows includes 516 deposits/withdrawals after a client left. | **Documented** in `measures.md` (measure 8): read Organic Growth Rate by year, and note the 516 post-departure transactions. The measures follow the assignment's definitions, so they were not changed. |
| 9 | The reconciler's own failure modes were untested. | **Added `--self-test`**: the reconciler must fail on seven damaged exports and reject formatted values. All pass. |

**Kept on purpose:** a tie at rank 10 still stops the script instead of being modelled, because the data has a clear gap at rank 10 in every slice. An `is_return_suspect` value other than 0/1 also stops the script.
