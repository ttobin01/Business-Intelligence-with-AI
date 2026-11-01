# HW5: Modeling the Wildcat Capital Data as a Star Schema in Power BI

**Tyler Tobin** | MIS3060 Business Intelligence with AI | Villanova University

This folder documents how the eight Wildcat Capital Clean tables fit together:

- keys, grain and measure additivity, in `star_design.md`;
- the star schema built in Power BI Desktop, in `powerbi/`.

No new tables, surrogate keys or columns were created. The tables are modeled exactly as released.

## Folder structure

```
hw05/
├── README.md                    this file
├── star_design.md               Parts A, B, C, E and F
├── scripts/
│   └── 01_star_checks.py        proves every key, relationship, grain and additivity claim (Parts A-C, F)
│                                and lists the numbers the Power BI model must show (Part D)
├── data/                        the 8 Wildcat Capital Clean CSVs (not committed; see "How to run")
├── reports/
│   ├── key_checks.csv           primary keys: complete, unique, whole numbers
│   ├── relationship_checks.csv  all 13 foreign keys via check_referential_integrity()
│   ├── grain_checks.csv         grain uniqueness for each fact
│   ├── measure_checks.csv       evidence for each measure's additivity class
│   ├── powerbi_expected.csv     row counts and values the Power BI model must reproduce
│   └── reflection_checks.csv    numbers behind the Part F questions
└── powerbi/
    ├── hw05.pbix                the Power BI model (Part D)
    └── model_view.png           Model view: every table and relationship
```

## How to run

Requirements: Python 3.10+ with `pandas` (2.x or 3.x) and `numpy`.

1. Copy the eight `Wildcat Capital Clean` CSVs into `hw05/data/`. They are course data, so the repo's `.gitignore` keeps them out of git.
2. From the repository root, run:

```bash
python hw05/scripts/01_star_checks.py      # ~10 s -> hw05/reports/*.csv
```

The script reads every file as text (`dtype=str`, `keep_default_na=False`) and checks each claim with `check()`, which raises an error if the claim fails. If it reaches "All checks passed", every number in `star_design.md` has been verified.

It reuses the HW4 function `check_referential_integrity()` by importing it from `hw04/scripts/03_validate.py`, so the `hw04/` folder must sit next to `hw05/`, and a change to that HW4 file affects this script.

The script was run on pandas 3.0.5 (Python 3.13) and pandas 2.3.3 (Python 3.10), and all six report files were byte-identical across both runs. It also passes under `python -O`.

## The Power BI model (Part D)

Built in Power BI Desktop by following `powerbi_guide.md`.

- **Tables:** all eight were loaded through Power Query with their column types set by hand:
  - keys as Whole Number;
  - dates as Date;
  - amounts, AUM, prices and returns as Decimal Number;
  - `zip_code`, `primary_account_type` and `account_type` as Text;
  - `is_active` and `is_etf` as True/False;
  - the `is_*` 0/1 flags as Whole Number.
- **Relationships:** 13 in total; 12 are active and 1 is inactive. All are many-to-one with single cross-filter direction. The full list and the reasons are in `star_design.md`, Part E.
- **Date table:** `dim_date` is marked as the date table on its `date` column. All three fact dates join to `dim_date[date]`, not `date_id`.
- **Row-count check:** Count cards on the report page match the handout for all eight tables:

| Table | Rows |
|---|---:|
| dim_advisor | 25 |
| dim_benchmark | 8 |
| dim_client | 2,500 |
| dim_date | 1,827 |
| dim_security | 500 |
| fact_fees | 122,197 |
| fact_portfolio_snapshot | 129,547 |
| fact_transactions | 298,572 |

- **Other checks:**
  - The `(Blank)` ticker row holds the 101,528 cash transactions.
  - An advisor slicer filters all three facts.
- **No DAX measures** were written, as the guide requires.

## Code review findings (Claude Code in VS Code) and what I did about them

`01_star_checks.py` was drafted with Claude, run in VS Code, and reviewed by the Claude Code extension in VS Code before it was committed.

**What Claude Code confirmed:**

- The script ran with exit code 0, and its six report CSVs were byte-identical to the earlier run.
- No check compares in the wrong direction.
- Every number in `star_design.md` matches the script's output.
- The `security_id` blank ⇔ cash-row check works in both directions.

**What it flagged:**

| # | Claude Code flagged | What I did |
|---|---|---|
| 1 | The transaction "grain" check on `txn_id` repeated the primary-key check, so it could not fail. The real evidence, a full-row duplicate test, compared raw text, so `100` vs `100.00` or a trailing space could hide a double-loaded event. | **Fixed.** The transaction grain is now tested as "no two rows describe the same event", with values normalised first (numbers parsed, text trimmed). Part B points to this test. |
| 2 | The "fact date looks like a `date_id`" check could never fail, because the format check before it already required `yyyy-mm-dd`. | **Replaced.** Every date in `dim_date` and in the three facts is now parsed strictly, so `2021-02-30`, `12/01/2024` or a time part raises an error. |
| 3 | "Each fee row carries one `fee_type`" is true by construction; what proves the grain is the uniqueness of `client_id + fee_date`. | **Fixed** in the script and in Part B: `fee_type` is never blank, and `client_id + fee_date` is unique, so there is one fee row per client-month. |
| 4 | The `client_since` "is not a key" check passes as long as one date is outside `dim_date`, so it is evidence, not proof. | **Reworded** in the output as evidence: only 968 of 2,500 values have a calendar row, so it cannot be a foreign key. |
| 5 | Two definitions of "blank": the HW4 function treats `NULL`, `NA`, spaces and `45.0` as null or matching, but the HW5 code used raw text. The key format `-?[0-9]+` also allowed `045`, negatives and `-0`. | **Fixed.** Keys must be canonical positive whole numbers (`[1-9][0-9]*`), and a blank foreign key must be truly empty, so `NULL`, `NA`, `" "`, `45.0`, `045` and `-0` all fail. |
| 6 | A new `txn_type` that is neither a cash nor a security type would slip through the `security_id` required mask. | **Fixed.** Any unknown `txn_type` now raises an error. |
| 7 | The variable `suspect` selected the rows that are *not* suspect, and the `return_ytd` and `active_alpha_ytd` averages used different filters without saying so. | **Fixed.** Renamed it `not_suspect`. Both measures now report the figures with and without the 148 suspect Dec-2024 rows, labelled in the output and in Part C. |
| 8 | "12,804 rows share a client-day" was wrong: that counts only the repeats. 25,119 rows sit on a shared client-day. | **Fixed** in the script and in Part B (25,119). |
| 9 | The Dividend "position held" claim is not proven, because `amount = shares × price` also holds on Buy and Sell rows. | **Labelled as an interpretation** in Part C. The script now checks the identity on all 197,044 Buy, Sell and Dividend rows, which also proves that Σ amount ÷ Σ shares is a valid weighted price. |
| 10 | Claims the script did not test: `year`/`month` repeat `snapshot_date`; `529` is an `account_type` value; the tier totals add up, with no fourth tier. | **Added checks** for all three. |
| 11 | The month-end check could become a no-op if `dim_date` stored `True`/`False`. Q3 asks "by advisor each year", but only yearly totals were computed. | **Fixed.** `dim_date`'s 0/1 flags are now checked (60 month ends, 5 year ends). Q3 now computes all 125 advisor-year net flows and checks that they add up to the yearly totals. |
| 12 | `np.allclose` let `aum_basis` differ from the snapshot AUM by about $50 on $5M. A missing Deposit year would give NaN in Q3. | **Fixed.** `aum_basis` must equal the snapshot AUM within half a cent, and a fee row with no snapshot fails. Q3 fails if a year has no deposits or withdrawals. |
| 13 | The Part E relationship table, the Date types and the marked date table cannot be checked by the script. | **Verified against the saved model.** Reading the metadata in `hw05.pbix` confirms: 13 relationships, all many-to-one with single direction; only `dim_client → dim_advisor` inactive; every column type as listed above; `dim_date` marked as the date table; no DAX measures. |
| 14 | HW5 imports `check_referential_integrity()` live from `hw04/`, so its result depends on HW4's code. | **Kept on purpose:** the assignment asks to reuse that function. This dependency is noted under "How to run". The script still passes under `python -O`. |

**Edge cases tested:** I ran 37 edge cases from the review against modified copies of the tables, and every one now makes the script stop. They cover:

- **Keys:** `045` next to `45`, spaces, negatives, `-0`, `1.0`, blank and `NULL` primary keys, and a duplicate `dim_date[date]`.
- **Foreign keys:** an orphan foreign key; the tokens `NULL`, `N/A`, `NA`, `" "` and `45.0`; a blank `security_id` on a Buy; a `security_id` on a Deposit; a new `txn_type`.
- **Dates:** a date outside 2020–2024, `2021-02-30`, a date with a time, `12/01/2024`, a gap in `dim_date`, `date_id` out of order, and `True`/`False` flags.
- **Grain:** two fee rows in one client-month, and a transaction duplicated with `100` vs `100.00`.
- **Measures and dimensions:** a snapshot `year` that doesn't match its date; a blank, zero or negative amount; `cash_pct` written as a percentage; `aum_basis` $40 off; a fourth client tier; an advisor with a blank region.

Two cases first passed silently: two fee rows in the same client-month (my test fixture was wrong) and an advisor with a blank region (the script did not check for it). After fixing the fixture and adding a region check, both are caught.

## Notes

- Both `.pbix` and `.png` files are committed. If `hw05.pbix` ever exceeded GitHub's 100 MB limit, it would be uploaded to Brightspace instead, and this README would say so.
- `dim_client.risk_profile` reads `Unknown` for 75 clients in this release; they were blank in the HW4 data. Two flags are new compared with HW4: `fact_portfolio_snapshot.is_return_suspect` (3,875 rows) and `fact_transactions.is_post_departure_txn` (2,410 rows). They are treated as 0/1 filter flags, not measures.
