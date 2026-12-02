# HW8: Wildcat Capital Insights, a multi-page Streamlit app

**Live app:** *(the Streamlit Community Cloud URL goes here after deployment)*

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
├── tests/test_metrics.py   12 pytest tests against the Assignment 6 / 7 verified values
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
............                                                             [100%]
12 passed in 0.73s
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

**Do the tests fail when they should?** I broke `metrics.py` five ways, one at a time, and the tests caught every one:

| Broken change | Result |
|---|---|
| AUM summed across months | 8 tests failed |
| First year returns 0 instead of NaN | 2 failed |
| Suspect returns kept in the alpha | 1 failed |
| Fee rate not annualized | 2 failed |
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

*(to be completed after the Claude Code review of the whole `hw08/` folder)*

## Deployment (Streamlit Community Cloud)

- **Settings:** repository `ttobin01/Business-Intelligence-with-AI`, branch `main`, main file `hw08/streamlit_app.py`.
- **Public:** the repository is public, so the app is public.
- **Theme:** Community Cloud reads `.streamlit/config.toml` only from the repository root, so the theme file is copied there too.
- **Packages:** `requirements.txt` lists everything the app imports (streamlit, pandas, plotly).

## Known limitations

- **Synthetic data.** Wildcat Capital is a teaching dataset.
- **Market Change is not a pure market return.** It is the AUM change minus net new money, so it includes fees and other cash effects. In 2023 it also includes the balances of the 175 clients who left.
- **Timing.** Balances are the 1 December snapshots, but net flows cover the calendar year. Over the balance window, 2024 net flows would be $76.5M instead of $77.5M.
- **Suspect returns.** 3,875 client-months are flagged `is_return_suspect = 1`. They count in AUM but are left out of the AUM-weighted alpha. The Client Explorer hides them by default.
- **Drill-through.** Streamlit has no right-click drill-through like Power BI. The explorers' select boxes replace it.
- **Startup.** On Community Cloud the app sleeps after inactivity, and the first load after waking reads the CSVs once, which takes a few seconds; after that it uses the cache.
