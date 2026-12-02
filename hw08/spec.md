# App spec: Wildcat Capital Insights

**Tyler Tobin** | MIS3060 Business Intelligence with AI | Villanova University

This spec maps my Assignment 7 Power BI report to the app. The design spec is the two report pages, saved in `design/`. It was drafted together with the first version of the app (see `claude/ai_use_log.md`), not before it.

**The managing director's request:** "Give us one app where we can see how the firm, each advisor and each client is doing — and trust the numbers."

## 1. Users and questions

| Page | Who opens it | The one question it answers |
|---|---|---|
| **Growth Overview** | Managing director | Where did this year's AUM growth come from, markets or new money, and which client tiers and regions drove it? |
| **Advisor Explorer** | Managing director, regional heads | How is each advisor doing on AUM, clients and pricing compared with the firm, and what does one advisor's book look like? |
| **Client Explorer** | Advisors, client-service staff | Which clients match a profile (risk, size), and how did one client's return compare with its benchmark this year? |
| **About** | Anyone, before trusting a number | How is each KPI defined, what are the data's limits, and what is the short verified summary? |

## 2. Design from Power BI

The Assignment 7 report has two pages. Their screenshots, with 2024, all tiers and all regions, are in `design/`:

- `design/a7_page1_growth_drivers.png`
- `design/a7_page2_segment_detail.png` (after drilling through on UHNW)

In the tables below, **Add** means new beyond Power BI and **Change** means different from Power BI, with the reason.

### Power BI page 1 "Growth Drivers" → Streamlit page "Growth Overview"

| Power BI visual | Streamlit element | Same / add / change |
|---|---|---|
| Report page "Growth Drivers" | App page via `st.Page` / `st.navigation` | Same |
| Title text box "Where did 2024 growth come from?" | `st.title` built from the selected year | Same |
| Dynamic subtitle (`[Page 1 Subtitle]`) | `st.caption` listing the active filters | Same idea |
| Year slicer (single select, 2024) | Sidebar `st.selectbox`, `key="year"` | **Change:** it includes 2020, which shows n/a and an explanation. In Power BI I had to hide 2020 because DAX turned a blank prior year into a wrong Market Change. In Python, `growth_split()` returns NaN, so 2020 is safe to show. |
| Region slicer (multi-select) | Sidebar `st.multiselect`, `key="regions"` | Same |
| — | Sidebar `st.multiselect` for client tier, `key="tiers"` | **Add:** a third shared filter, required by the assignment. In Power BI the tier filter came from the drill-through. |
| 5 cards: Ending AUM, AUM YoY %, Net Flows, Market Change, Organic Growth Rate | 4 × `st.metric` in `st.columns(4)` | **Change:** AUM YoY % is the **delta** on the Ending AUM card rather than its own card, which is what Week 13 shows for `st.metric`. Same numbers. |
| Firm split: stacked bar, title from `[Split Title]` | Plotly horizontal stacked bar; title from `metrics.split_title()`, the Python version of the same DAX logic | Same; it is tested to return the same titles as Power BI |
| Split by tier: stacked bar, shared axis (`[Split Axis Max]`) | Plotly stacked bar with the same shared x-axis range as the region chart | Same |
| Split by region: stacked bar, shared axis | Plotly stacked bar | Same |
| Drill-through hint on the tier chart | Sidebar tier filter; the explorers go further | **Change:** Streamlit has no right-click drill-through. The Advisor and Client Explorers replace it. |
| — | AUM trend line (all years, the selected year shaded) | **Add:** the assignment asks for an AUM trend on this page. In Power BI the trend was on page 2. |
| Caveat text box (Market Change) | `st.info` box | Same |
| Tooltips (AUM change, Organic Growth Rate, YoY) | Plotly hover (net flows and market change in $) | Same idea |

### Power BI page 2 "Segment Detail" (drill-through) → Streamlit "Advisor Explorer" and "Client Explorer"

| Power BI visual | Streamlit element | Same / add / change |
|---|---|---|
| Drill-through on client tier | The shared tier filter, plus `st.selectbox` drills into one advisor or one client | **Change:** the drill goes one level deeper, to an advisor and to a client |
| Back button | The `st.navigation` sidebar menu | Same purpose |
| Subtitle (tier · year · region) | `st.caption` with the active filters on every page | Same |
| Cards: Ending AUM, Ending Clients, Avg AUM per Client, Fee Yield, AUM-Weighted Alpha, Alpha Signal | Advisor drill-down: 5 × `st.metric` (Ending AUM with YoY, Clients, Net Flows, Fee rate with gap vs firm, AUM-weighted alpha with signal) | **Change:** per advisor instead of per tier. Avg AUM per client is in the subtitle ("$903.5M across 95 clients"). |
| AUM trend line (`[Trend Title]`) | Plotly line per advisor, title computed from the data | Same |
| Top 10 clients by Ending AUM, data bars, alpha colors | `st.dataframe` with `ProgressColumn` data bars, top 10 for the selected advisor | Same; formatted with `st.column_config` |
| — | **Add:** advisor scorecard for all advisors: Ending AUM, clients, fees, fee rate, **gap vs firm** and a flag | New |
| — | **Add:** Client Explorer: page filters (risk profile, AUM range, exclude suspect returns), the client list, a **CSV download**, and one client's return against its benchmark | New |
| — | **Add:** About page: definitions, limitations, and the audited AI summary | New |
| — | **Add:** `tests/test_metrics.py`, which checks every KPI function against the Assignment 6 / 7 verified values | New |

## 3. Data plan

| Page | Table(s) | Grain |
|---|---|---|
| Growth Overview | `build_monthly()` | month × client tier × advisor (4,500 rows) |
| Advisor Explorer | `build_monthly()` for the KPIs, scorecard and trend; `client_snapshots()` for the top 10 clients | monthly table; client × month (129,547 rows) |
| Client Explorer | `client_snapshots()` | client × month |
| About | none (text); `metrics` constants for the thresholds | — |

**Sources:**
- `build_monthly()` combines `fact_portfolio_snapshot`, `fact_fees`, `fact_transactions`, `dim_client` (tier) and `dim_advisor` (name, region).
- `client_snapshots()` adds `dim_benchmark` (benchmark name) and the client's risk profile.
- `streamlit_app.py` caches both with `@st.cache_data`, so a page never reads a raw CSV.

| Balances: the last month in the selection, never summed across months | Flows: summed over the selection |
|---|---|
| Ending AUM, Ending AUM LY, Ending Clients, a client's AUM | Net Flows (deposits − withdrawals), Total Fees, fee basis, Market Change |

**Rates are recomputed from sums, never averaged:**
- AUM YoY %, Organic Growth Rate, Effective Fee Rate, Fee Yield, and the AUM-weighted alpha (Σ AUM × alpha ÷ Σ AUM at the last month, suspect returns excluded).
- A client's YTD return, benchmark return and alpha are the values on that client's last snapshot of the year. They are not summed or averaged.

## 4. Shared state

| Filter | Where | Stored as | Default |
|---|---|---|---|
| Year (single) | Sidebar, every page | `st.session_state["year"]` (`key="year"`) | latest year (2024) |
| Client tier (multi) | Sidebar, every page | `key="tiers"` | all three |
| Region (multi) | Sidebar, every page | `key="regions"` | all five |
| Advisor to drill into | Advisor Explorer only | `st.session_state["advisor_choice"]`, a non-widget key, because Streamlit drops a page widget's key when the page isn't shown. It is kept when switching pages and reset if filtered out (fixed after the Claude Code review). | largest advisor by AUM |
| Risk profile, AUM range, exclude suspect returns | Client Explorer only | page widgets (not shared) | all; full range; exclude = on |
| Client to show in detail | Client Explorer only | `st.session_state["client_choice"]` (same pattern) | largest client in the list |

**Where the filters are applied:**
- `streamlit_app.py` filters the data **in one place** and gives every page the same filtered tables, through `st.session_state["_ctx"]`.
- Every page shows a caption with the active filters, and stops with `st.warning(...)` when a combination has no data.
