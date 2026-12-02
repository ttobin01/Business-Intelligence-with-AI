# AI use log (Part F)

**Tyler Tobin** | MIS3060 Business Intelligence with AI | Villanova University

**Tools used:**
- **Claude in the Claude desktop app** (Cowork mode). It could read my course folder, write files and run the app.
- **Claude Desktop** chats, for the summary.
- **Claude Code** in VS Code, for the review.

I checked every number Claude produced against my verified Assignment 6 and 7 values, either with the tests in `tests/test_metrics.py` or with the reconciliation in `README.md`.

## Prompt 1: build the app from the handout and my ICE 13 code (Claude, Cowork)

**Prompt:** "read the full HW8 handout and the Week 13 deck and get started". Before this I had added my ICE 13 project (`wildcat_data.py`, `check_data.py`) and the ICE 13 handouts to `hw08/`.

**What Claude did:**
- **Checked the starting code first:** it ran my ICE 13 `check_data.py`. It printed 4,500 rows, $12.73B, $48.7M, $77.5M and 45.5 bps, so Checkpoints 2a and 2b pass. Claude also confirmed that the ICE 13 CSVs are byte-identical to the Assignment 6 source files.
- **Wrote these files:**
  - `wildcat/data.py`: my `load_tables()` and `build_monthly()`, plus `dim_benchmark`, the alpha parts and `client_snapshots()`.
  - `wildcat/metrics.py`: my ICE 13 KPIs plus the new ones.
  - `tests/test_metrics.py`.
  - `streamlit_app.py` and the four pages.
- **Ran the app** and took the screenshots.

**What I used:**
- **The data layer.** It keeps my ICE 13 logic unchanged; Claude only added the new columns and functions.
- **The KPI functions.** Every one is checked against an Assignment 6 or 7 value.
- **The page code.**

**Design decisions in this round:**
- **Firm split.** The handout suggests a `go.Waterfall` for the flows-vs-market split. The app keeps the stacked bar from my Power BI report instead. In Assignment 7 I rejected the waterfall because it can't colour net flows and market change differently, and this page should rebuild my report. The title comes from `split_title()`, the Python version of my `[Split Title]` DAX measure, and a test checks that it returns the same text as Power BI.
- **spec.md.** The spec says honestly that it was drafted together with the first version of the app, not before it.

## Prompt 2: fix what the checks found (Claude, Cowork)

**Prompt:** part of the same request. After the first run, Claude tested the edge cases on its own: no tier selected, no region selected, 2020, 2022, and West + HNW only. It used Streamlit's `AppTest` on every page and screenshots of every page, then fixed what it found.

**Errors Claude made that the checks caught:**

1. **Empty state.** With no client tier selected, the warning appeared correctly, but the filter caption read "Client tier: · Region: all regions", with an empty value. The `AppTest` edge-case run caught it. **Fix:** the caption now says "none selected".
2. **Number formats.** Claude used Streamlit's `format="percent"` preset for the return columns. The screenshot showed inconsistent decimals: "22%" next to "19.15%". **Fix:** explicit `%.2f%%` formats.
3. **A wrong fact in the About page.** Claude's first draft of the timing limitation said December flows after the snapshot add "about $1.0M" to 2024 net flows. That mixes up two numbers from my Assignment 7 work: the flows after 1 December 2024 are $4.55M, and $1.03M is the *difference* when net flows are measured over the same window as the balances. **Fix:** the text now says that over the balance window, 2024 net flows would be $76.5M instead of $77.5M.
4. **Chart label.** On the region chart, the label inside West's small bar was rotated sideways. **Fix:** horizontal labels, and labels too small to read are hidden. The value is still in the hover and the total label.

**Did the tests prove anything?** I also checked that the tests fail when the code is wrong. I broke `metrics.py` five ways, one at a time: summing AUM across months, returning 0 for the first year, keeping suspect returns, not annualizing the fee rate, and `$-1.2M`. The tests caught every one (`README.md`).

## Prompt 3: audited summary for the managing director (Claude Desktop)

**Prompt** (new Claude Desktop chat):

> Write a 120–150-word summary for Wildcat Capital's managing director using ONLY these verified 2024 numbers. Answer: how is the firm doing, where did growth come from, and what stands out among advisors and clients? Include one limitation. No adjectives the data does not support.

It was followed by the verified values: Ending AUM, YoY, net flows, market change, organic growth, fees, fee rate, clients, alpha, the UHNW / Retail / Northeast splits, the advisor fee-rate range and flag, and the share of clients beating their benchmark.

**What I used:** Claude's structure (firm → growth source → segments → advisors and clients → limitation) and all of its numbers. Every number matched the verified values.

**Errors Claude made that my checks caught:**
1. **Word count.** Claude said its draft was "about 143 words". `wc -w` counted **153**, over the 150-word limit.
2. **Wording that contradicts the limitation.** The draft said "Almost all of the growth came from the market", then its own limitation said market change includes fees and other cash effects.

**What I changed:**
- **The wording:** it now reads "came from market change, not new money".
- **Length:** I tightened three sentences, bringing it to **140 words**.
- **Two new tests for the numbers the app didn't yet test:** `test_numbers_in_the_audited_summary` (the shares, the advisor range and flag, the alpha) and `test_share_of_clients_beating_their_benchmark`. For the second, the "62% beat their benchmark" figure, previously computed inside the Client Explorer page, moved into `metrics.share_beating_benchmark()` so it can be tested (1,342 of 2,177 clients; after review finding #8 it became 1,329 of 2,151, still 62%).

The final text and the audit table are in `claude/audited_summary.md`, and the About page shows both. They are labelled AI-assisted and audited, and the text is static.

## Prompt 4: Claude Code review of the whole hw08/ folder (Claude Code in VS Code)

**Prompt** (Claude Code in VS Code, on the repo):

> Review the whole hw08/ folder. Check: balances vs flows (AUM never summed across months, rates recomputed from sums, suspect returns excluded from alpha, 2020 = no prior year), that every page uses the filtered data, caching, empty states, that metrics.py has no Streamlit code, relative paths, and deployment readiness (requirements.txt, config at the repo root, file sizes). List findings with file and line. Do not edit the files.

**What Claude Code found:**
- **The KPI logic is correct.** It confirmed balances, rates, the suspect-alpha exclusion and the 2020 n/a, and that all 14 tests pass.
- **14 findings.** The full table, with **fix / won't fix** and a reason for each, is in `README.md` under *Code review findings*.

**The most important ones:**
- **#2, a real bug the first version had.** The advisor choice was lost when switching pages: Streamlit drops a page widget's key when the page isn't shown. My spec, and the code comment Claude wrote, said the opposite. The `AppTest` runs had not caught it, because they never switched away and back. **Fix:** a separate non-widget key, now checked with an `AppTest` page round-trip.
- **#3, a wrong caption in down years.** It showed "−2% of UHNW's change, the highest share" in 2022 and 119% in 2023. **Fix:** the share is shown only where it makes sense, with a separate message when net flows exceed the change.
- **#8, a weak suspect filter.** "Exclude suspect returns" checked only the year-end row (26 clients slipped through in 2024). **Fix:** clients are excluded if any month is suspect. This moved the benchmark figure from 1,342 / 2,177 to 1,329 / 2,151 clients; it still rounds to 62%, and the test and audit table are updated.
- **#9, post-departure transactions.** **Won't fix:** 2023 net flows include them, but so does my Power BI Net Flows measure, and the app must match it. Documented as a limitation.

**What I changed in response:** 13 of the 14 findings were fixed (#1–8 and #10–14; #6 is this write-up). #9 was documented. Afterwards all tests pass, there are no exceptions on any page in 2020–2024, and the page round-trip keeps the selected advisor and client.
