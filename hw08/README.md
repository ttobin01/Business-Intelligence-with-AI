# HW8: Wildcat Capital Insights, a multi-page Streamlit app

**Live app:** https://wildcat-capital-insights-biwithai.streamlit.app/

**Tyler Tobin** | MIS3060 Business Intelligence with AI | Villanova University

My Assignment 7 Power BI report, *Where did 2024 growth come from?*, rebuilt as a public web app and extended with advisor and client drill-downs. Every number comes from `wildcat/metrics.py`, and the tests check those functions against my verified Assignment 6 and 7 values.

## Pages

| Page | What it answers | Assignment 7 page it replaces or extends |
|---|---|---|
| **Growth Overview** | Where did this year's AUM growth come from, markets or new money, and which tiers and regions drove it? | **Replaces** page 1, *Growth Drivers*: the same KPI cards, the firm split with the same computed title, and the tier and region splits on a shared axis. It adds an AUM trend. |
| **Advisor Explorer** | How does each advisor compare with the firm on AUM, clients and pricing? What does one advisor's book look like? | **Extends** page 2, *Segment Detail*: the drill goes from a tier down to one advisor, with a scorecard of all advisors (gap vs firm and a flag), then KPIs, a trend and the top 10 clients |
| **Client Explorer** | Which clients match a risk and size profile, and how did one client do against its benchmark? | **Extends** page 2's top-10 table to every client, with page filters, a CSV download and a return-vs-benchmark chart |
| **About** | How is each KPI defined, what are the limits of the data, and what is the verified summary? | New |

**Shared filters:** Year, Client tier and Region sit in the sidebar and apply to every page. They are stored with `key=`, so they persist when you switch pages, and every page shows a caption listing them. A selection with no data shows a warning instead of an error. The full Power BI → Streamlit map is in `spec.md`.

## Folder structure

```
hw08/
├── streamlit_app.py        entry point: page config, cached data, shared sidebar filters, st.navigation
├── app_pages/              growth_overview.py · advisor_explorer.py · client_explorer.py · about.py
├── wildcat/
│   ├── data.py             load_tables(), build_monthly() (4,500 rows), client_snapshots(): no Streamlit
│   ├── metrics.py          KPI functions, money(), split_title(): no Streamlit
│   └── ui.py               display helpers shared by the pages (colors, filter caption, empty state, split chart)
├── tests/test_metrics.py   14 pytest tests against the Assignment 6 / 7 verified values
├── conftest.py             empty: lets pytest import wildcat/
├── data/wildcat/           the six Wildcat Capital Clean CSVs the app reads
├── design/                 Assignment 7 page screenshots and side_by_side.png (Power BI vs Streamlit)
├── screenshots/            one screenshot per app page, 2024 default filters
├── claude/                 ai_use_log.md · audited_summary.md (shown on the About page)
├── .streamlit/config.toml  theme (also copied to the repo root for Community Cloud)
├── requirements.txt · .gitignore · spec.md · README.md
```

## How to run locally

From the `hw08/` folder, in VS Code's terminal:

```bash
# Windows (PowerShell)                       # Mac
py -m venv .venv                             python3 -m venv .venv
.venv\Scripts\activate                       source .venv/bin/activate
pip install -r requirements.txt
streamlit run streamlit_app.py               # opens http://localhost:8501
```

All file paths are built from the code file's location (`Path(__file__)`), so the app runs from any folder and on Community Cloud.

## Tests

```bash
pip install pytest          # once; pytest is only for local testing, so it is not in requirements.txt
pytest -q
```

```
..............                                                           [100%]
14 passed in 0.92s
```

| Test | What it checks |
|---|---|
| `test_monthly_table_shape` | 4,500 rows (60 months × 3 tiers × 25 advisors), no duplicate keys, no blanks (ICE 13 Checkpoint 2a) |
| `test_firm_2024_kpis` | Ending AUM $12,729,572,078.86 · fees $48,714,005.93 · net flows $77,513,055.26 · fee rate 45.5323 bps (Checkpoint 2b and Assignment 6) |
| `test_growth_split_2024` | Ending AUM LY, YoY 19.58%, **Market Change $2,007,087,286.60**, **Organic Growth 0.728%** (Assignment 7) |
| `test_segment_uhnw_2024` | One tier: the Assignment 7 page-2 values for UHNW (AUM, 244 clients, AUM per client, fee yield 36.14 bps, alpha 1.41%, "In line"), plus its split |
| `test_segment_region_northeast_2024` | One region: Northeast AUM, net flows and Market Change (Assignment 7), and its 46.2 bps fee rate (Checkpoint 5) |
| `test_trap_ending_aum_is_not_the_sum_of_monthly_aum` | **Trap:** adding 12 monthly balances gives $135.46B; Ending AUM must be $12.73B |
| `test_first_year_has_no_prior_year` | **First year:** 2020 Ending AUM LY, YoY, Market Change and Organic Growth are NaN, not 0, and `money()` shows `n/a` |
| `test_negative_market_change_2022_and_money_format` | 2022 Market Change −$777,716,973.41 shows as `-$777.7M` (the sign comes first) |
| `test_weighted_alpha_excludes_suspect_returns` | Firm 2024 alpha 1.448% (Assignment 6), with suspect rows left out of the weights; the signal thresholds |
| `test_fee_yield_2024` | Fee Yield 43.15 bps and 2,325 ending clients (Assignment 6) |
| `test_tier_and_region_splits_add_up_to_the_firm` | Net flows and Market Change by tier, and by region, add up to the firm |
| `test_split_title_matches_the_power_bi_measure` | `split_title()` returns exactly the titles my Power BI `[Split Title]` measure returned (2024, 2022, 2020, Retail 2023 and 2024) |
| `test_numbers_in_the_audited_summary` | Every number in the About-page summary not covered above: 96.3% / 3.7%, UHNW $1.58B (75.8%), Retail 51.6%, Northeast $735.3M, advisor fee rates 42.1–53.8 bps, the one advisor above the firm, alpha 1.45% |
| `test_share_of_clients_beating_their_benchmark` | 62% (1,342 of 2,177) of clients beat their benchmark in 2024, with suspect returns excluded |

**Do the tests fail when they should?** I broke `metrics.py` five ways, one at a time, and the tests caught every one:

| Broken change | Result |
|---|---|
| AUM summed across months | 9 tests failed |
| First year returns 0 instead of NaN | 2 failed |
| Suspect returns kept in the alpha | 2 failed |
| Fee rate not annualized | 3 failed |
| `money()` writes `$-1.2M` | 1 failed |

## App check: on-screen numbers vs Assignment 6 and Assignment 7

Same filters in all three: 2024, all tiers, all regions. The Streamlit screenshots are in `screenshots/`, and `design/side_by_side.png` puts Power BI page 1 next to the Growth Overview.

| KPI | Streamlit (Growth Overview) | Assignment 6 verified value | Assignment 7 Power BI card | Match |
|---|---|---|---|---|
| Ending AUM | $12.73B | $12,729,572,078.86 | $12.7bn | ✓ |
| AUM YoY % | +19.6% vs 2023 (delta) | 0.1958295798 | 19.6% | ✓ |
| Organic Growth Rate | 0.73% | 0.0072816591 | 0.7% | ✓ |

The same tests also check Net Flows ($77.5M) and Market Change ($2.01B; $2,007.1M in Power BI) against the Assignment 7 reconciliation.

## Code review findings (Claude Code)

I asked Claude Code in VS Code to review the whole `hw08/` folder without editing anything. The prompt asked about balances vs flows, filtered data, caching, empty states, no Streamlit in `metrics.py`, relative paths and deployment readiness.

**What passed:**
- **Balances and rates:** balances use the last month only, rates are recomputed from sums, and suspect rows are excluded from both parts of the alpha.
- **2020:** it shows n/a.
- **Tests:** 14 of 14 pass.
- **Filters:** every data page uses the filtered data.
- **Code and paths:** `metrics.py` has no Streamlit code, and paths are relative.
- **Deployment:** `requirements.txt` is complete, and the largest CSV is 16.9 MB.

**Findings:**

| # | Claude Code flagged | Decision | What I did |
|---|---|---|---|
| 1 | The latest work wasn't committed, so the deployed About page still said the summary was missing | **Fix** | Committed and pushed; the live About page was rechecked after the push. |
| 2 | The advisor (and client) choice is lost when you switch pages: Streamlit drops a widget's key when its page isn't shown | **Fix** (a real bug: the code comment and `spec.md` promised the opposite) | The choice is now saved in a separate non-widget key (`advisor_choice`, `client_choice`) and used as the default. I checked it with `AppTest`: pick Christopher Hall, go to About and back, and he is still selected. |
| 3 | The "net flows were X% of a tier's change" caption is wrong in down years (−2% for UHNW in 2022) and over 100% in 2023 (Retail, 119%) | **Fix** | The share is shown only for tiers that grew with 0 ≤ net flows ≤ change. When a tier's net flows exceed its whole change (Retail 2023), the caption says so, with the negative market change. In 2020 and 2022 there is no caption. |
| 4 | The About page has no filter caption, and its text is fixed to 2024 | **Fix** | Added the filter caption, plus a note that the summary and limitations describe 2024 with all tiers and regions, whatever the filters |
| 5 | The screenshots are out of date | **Fix** | Retook all four page screenshots and `design/side_by_side.png` |
| 6 | The review sections were placeholders | **Fix** | This section and Prompt 4 in `claude/ai_use_log.md` |
| 7 | Suspect alphas appear unflagged in the advisor's top-10 table (e.g. Retail 2023, +64%) | **Fix** | Added a "Suspect" column to that table |
| 8 | "Exclude suspect returns" checks only the year-end row: 26 clients in 2024 have suspect months earlier, and the chart plots those months unmarked | **Fix** | It now excludes clients with a suspect return in **any** month of the year, and marks suspect months in orange on the client chart. The "62% beat their benchmark" figure is now 1,329 of 2,151 clients (61.8%, still 62%); the test, summary audit table and AI log are updated. |
| 9 | 2023 net flows include 516 transactions dated after the client left (about $1.56M, 2% of 2023 net flows) | **Won't fix; documented** | My Power BI Net Flows measure (Assignment 6/7) includes them too, and the app must match it. Listed under Known limitations and on the About page. 2024 is unaffected. |
| 10 | The alpha signal always shows an up arrow ("↑ In line"), even for "Lagging" | **Fix** | The signal is now part of the card label ("AUM-weighted alpha: In line") instead of a delta |
| 11 | The CSVs are read twice on a cold start (`load_tables()` isn't cached) | **Fix** | Added a cached `get_tables()`. The monthly table and client snapshots both build from it. |
| 12 | With no risk profile selected, the caption reads "Risk:  ·" | **Fix** | It now reads "Risk: none selected" |
| 13 | `money()` rounds badly just below a unit boundary (999,999 → `$1000K`) | **Fix** | The unit is chosen after rounding, so 999,999 shows as `$1.0M`. A test was added. |
| 14 | A client with exactly 0 alpha is described as "trailed" (Jason White, 2023) | **Fix** | It now says "matched the benchmark" |

It also warned that Streamlit's Markdown can read paired `$` signs as a LaTeX formula. The audited summary has many dollar amounts, so the About page escapes `$` before rendering it, and so does the one caption with several dollar amounts. I checked both in the browser.

## Deployment (Streamlit Community Cloud)

- **Settings:** repository `ttobin01/Business-Intelligence-with-AI`, branch `main`, main file `hw08/streamlit_app.py`.
- **Public:** the repository is public, so the app is public.
- **Theme:** Community Cloud reads `.streamlit/config.toml` only from the repository root, so the theme file is copied there too.
- **Packages:** `requirements.txt` lists everything the app imports (streamlit, pandas, plotly).

## Known limitations

- **Synthetic data.** Wildcat Capital is a teaching dataset.
- **Market Change is not a pure market return.** It is the AUM change minus net new money, so it includes fees and other cash effects. In 2023 it also includes the balances of the 175 clients who left.
- **Timing.** Balances are the 1 December snapshots, but net flows cover the calendar year. Over the balance window, 2024 net flows would be $76.5M instead of $77.5M.
- **Post-departure transactions.** 516 deposits and withdrawals dated after the client left (`is_post_departure_txn = 1`, all in 2023) are kept, as in the Power BI Net Flows measure. They add about $1.56M, 2% of 2023 net flows. 2024 has none.
- **Suspect returns.** 3,875 client-months are flagged `is_return_suspect = 1`. They count in AUM but are left out of the AUM-weighted alpha. The Client Explorer hides clients with a suspect month by default and marks those months on the chart; the advisor top-10 table flags them.
- **Drill-through.** Streamlit has no right-click drill-through like Power BI. The explorers' select boxes replace it.
- **Startup.** On Community Cloud the app sleeps after inactivity, and the first load after waking reads the CSVs once, which takes a few seconds; after that it uses the cache.
