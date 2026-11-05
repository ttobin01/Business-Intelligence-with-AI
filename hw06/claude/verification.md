# Verifying Claude's measure (Part D, step 3)

**Measure:** 9, `AUM-Weighted Alpha`. Claude drafted it in `claude/dax_session.md`. Below I test it against Power BI and an independent pandas calculation, then judge it.

## Did it run as written? What did the test query return?

**Yes.** I added the measure to `_Measures` exactly as Claude wrote it. Power BI only reformatted the spacing; the saved model shows the same logic. Claude's test query ran without errors and returned three tables.

| Slice | AUM-Weighted Alpha (Power BI) | Pandas | Last snapshot | Clean AUM |
|---|---:|---:|---|---:|
| Grand total | 0.014479946800564277 | 0.014479946800564272 | 2024-12-01 | $12,714,028,572.76 |
| 2020 | −0.006801702781131989 | −0.006801702781131996 | 2020-12-01 | $8,120,077,423.96 |
| 2021 | −0.0015743692248397741 | −0.0015743692248397728 | 2021-12-01 | $10,003,159,502.72 |
| 2022 | 0.02849406991081533 | 0.028494069910815337 | 2022-12-01 | $9,302,568,019.09 |
| 2023 | 0.01768904713557521 | 0.01768904713557522 | 2023-12-01 | $10,627,010,218.78 |
| 2024 | 0.014479946800564277 | 0.014479946800564272 | 2024-12-01 | $12,714,028,572.76 |
| HNW (2024) | 0.013988042826855621 | 0.013988042826855627 | 2024-12-01 | $2,548,521,154.33 |
| Retail (2024) | 0.02404100892382476 | 0.024041008923824752 | 2024-12-01 | $517,908,991.79 |
| UHNW (2024) | 0.014096625252727852 | 0.014096625252727847 | 2024-12-01 | $9,647,598,426.64 |

- **Pandas match:** every value matches pandas to about 1e-17, which is just rounding in the last digit.
- **Clean AUM match:** the pandas Clean AUM matches to the cent.
- **"Check" column:** Claude's `Test Alpha Check` finds the date with `MAX` on the fact table instead of `LASTNONBLANK`. It equalled the measure on every row.

## Which rows of `measure_reconciliation.csv` prove it?

These rows of `reports/measure_reconciliation.csv` compare Power BI with the independent pandas calculation:

| Measure | Slices |
|---|---|
| `AUM-Weighted Alpha` | `Total`; `year=2020` through `year=2024`; `tier=HNW/Retail/UHNW (2024)`; `tier=HNW/Retail/UHNW (2022)` |
| `Alpha Signal` | the 9 slices built on it |

The reconciliation result is in `README.md`.

## Edge cases I checked

**1. Grand total vs the 2024 row.** With no filters, the measure lands on 2024-12-01, the same date as `[Ending AUM]`. It gives exactly the 2024 value. It is not a blend of five years.

**2. 2020, the first year, and 2022, the only "Outperforming" year.** Each year uses its own December 1 snapshot. Two values stand out:

- 2020 is negative (−0.68%): clients trailed their benchmarks.
- 2022 is +2.85%, the only year above the +2% threshold for "Outperforming".

**3. The 2024 tier table, where the suspect rows sit.** All 148 suspect rows on 2024-12-01 are Retail clients. That is why Clean AUM is lower than Ending AUM only for Retail:

- Retail: $517.9M clean vs $533.5M ending. The difference, $15.54M, is the suspect AUM.
- HNW and UHNW: clean equals ending.

This shows the suspect filter removes rows without changing the date.

**4. The tier table's total row.** It equals the grand total, 0.014480. Weighting the three tier values by their clean AUM gives exactly the same number. So the total is recomputed, not summed or averaged.

## What I changed, and why

**Nothing.** The measure follows the required pattern: it picks the last snapshot date in the filter first, then drops `is_return_suspect = 1`, then divides Σ(alpha × aum) by Σ(aum). It uses only names from my model, uses `DIVIDE`, and every slice reconciles.

Two parts of the measure do nothing in this data, but they are harmless:

- **`NOT ISBLANK ( active_alpha_ytd )`:** no alpha value is blank.
- **`is_return_suspect <> 1`:** this would also keep a blank flag. The flag is never blank, and the pandas script stops if it is anything but 0 or 1.

**One weakness in Claude's test query.** `Test Alpha Check` copies the same exclusion and weighting logic as the measure. It can therefore only catch a mistake in the date logic, not in the weighting. The independent proof comes from pandas.

## A claim I confirmed, and one I refuted

**Confirmed:** Claude said that the tier table's total equals the tier rows weighted by each tier's clean AUM, as long as every tier lands on the same date. All three tiers land on 2024-12-01, and the weighted average of the tier rows is 0.014479946800564277, which equals the total row.

**Refuted:** Claude warned that the 1st-of-month snapshots might hold the *previous* month-end's values. If so, December 1 would hold November YTD, and the full-year figure would sit in the next January. Its own test was to check whether the January 1 rows look like full-year returns. In pandas they don't:

- **January rows:** the median |`return_ytd`| on January 1 snapshots is 2.3%.
- **S&P 500 benchmark:** its YTD value is 2.37% on 2024-01-01 and 22.0% on 2024-12-01.

So each snapshot already holds that month's year-to-date result, and the December 1 snapshot is the full-year number. The year rows are reading the right month.
