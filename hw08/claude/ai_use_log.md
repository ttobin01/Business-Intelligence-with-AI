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

*(to be added: the prompt with my verified 2024 numbers, Claude's draft, my edits, and the audit table; the final text goes in `claude/audited_summary.md` and is shown on the About page)*

## Prompt 4: Claude Code review of the whole hw08/ folder (Claude Code in VS Code)

*(to be added: the review prompt, at least three findings, and for each one "fix" or "won't fix" with a reason; also summarized in `README.md`)*
