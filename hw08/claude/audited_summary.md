Wildcat Capital ended 2024 with **$12.73B** in AUM, up **19.6%** from **$10.64B**. It earned **$48.7M** in fees at a **45.5 bps** effective rate across **2,325** clients.

Almost all of the growth came from market change, not new money: **$2.01B**, or **96.3%** of the **$2.08B** increase. Net flows added **$77.5M** (**3.7%**), an organic growth rate of **0.73%**. UHNW added **$1.58B**, **75.8%** of the change. Retail was different: **51.6%** of its growth came from net flows. The Northeast added the most AUM, **$735.3M**.

Advisor fee rates range from **42.1 to 53.8 bps**; only **Jeffrey Lawrence** (Southeast) is more than 5 bps above the firm rate. AUM-weighted alpha was **1.45%**, inside the ±2% "In line" band, and **62%** of clients beat their benchmark (suspect returns excluded).

**Limitation:** market change includes fees and other cash effects, so it is not a pure market return.

---

**Audit table**

Each number in the summary maps to the metric function that produces it and the test in `tests/test_metrics.py` that checks it. All numbers are for 2024 with all tiers and all regions.

| Number in the summary | Metric function(s) | Checked by | Status |
|---|---|---|---|
| $12.73B Ending AUM | `ending_aum` | `test_firm_2024_kpis` (A6: $12,729,572,078.86) | Correct |
| 19.6% up from $10.64B | `growth_split` → `aum_yoy`, `ending_aum_ly` | `test_growth_split_2024` (0.19583; $10,644,971,737.00) | Correct |
| $48.7M fees | `total_fees` | `test_firm_2024_kpis` ($48,714,005.93) | Correct |
| 45.5 bps effective rate | `effective_fee_rate_bps` | `test_firm_2024_kpis` (45.5323) | Correct |
| 2,325 clients | `ending_clients` | `test_fee_yield_2024` | Correct |
| $2.01B market change, 96.3% of $2.08B | `growth_split` → `market_change`, `aum_change` | `test_growth_split_2024`, `test_numbers_in_the_audited_summary` | Correct |
| $77.5M net flows (3.7%) | `growth_split` → `net_flows` | `test_firm_2024_kpis`, `test_numbers_in_the_audited_summary` | Correct |
| 0.73% organic growth | `growth_split` → `organic_growth` | `test_growth_split_2024` (0.0072817) | Correct |
| UHNW $1.58B, 75.8% | `growth_split` on the UHNW tier | `test_segment_uhnw_2024`, `test_numbers_in_the_audited_summary` | Correct |
| Retail 51.6% from net flows | `growth_split` on the Retail tier | `test_numbers_in_the_audited_summary`; same as `[Split Title]` "Net inflows drove 52%" | Correct |
| Northeast most AUM, $735.3M | `split_by(…, "region")` | `test_segment_region_northeast_2024`, `test_numbers_in_the_audited_summary` | Correct |
| Fee rates 42.1–53.8 bps; only Jeffrey Lawrence > 5 bps above the firm | `advisor_scorecard`, `effective_fee_rate_bps`, `gap_flag` | `test_numbers_in_the_audited_summary` | Correct |
| Alpha 1.45%, "In line" (±2%) | `weighted_alpha`, `alpha_signal` | `test_weighted_alpha_excludes_suspect_returns` (A6: 0.0144799) | Correct |
| 62% beat their benchmark | `share_beating_benchmark` (1,329 of 2,151 clients; clients with a suspect return in any 2024 month excluded) | `test_share_of_clients_beating_their_benchmark` | Correct (61.8%; it was 61.6% with the first, year-end-only exclusion; both round to 62%) |
| Wording "came from the market" | — | Claude's draft said "Almost all of the growth came from the market", which contradicts its own limitation sentence | **Corrected** to "market change, not new money" |
| Length | — | Claude said "about 143 words"; the draft was **153 words** (`wc -w`), over the 150 limit | **Corrected**: edited to 140 words |
