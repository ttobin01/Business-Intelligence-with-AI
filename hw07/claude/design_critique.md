# Design critique with Claude (Part E)

**Tyler Tobin** | MIS3060 Business Intelligence with AI | Villanova University

## What I asked

I opened a new chat in Claude Desktop, attached `dashboard/page1.png` and `dashboard/page2.png`, and used this prompt:

> These two Power BI pages are for Wildcat Capital's managing director, who must see whether 2024 AUM growth came from markets or new money, and which client segments and regions drove it. Page 2 is a drill-through on client tier (shown after drilling into UHNW). The year slicer is 2024 and region is All. Critique both pages against this checklist: chart choice, preattentive focus (one accent), clutter, honest axes (bars from zero), color and accessibility, layout (Z-pattern, 5±2 visuals), insight titles, and whether the filter state is visible. Give me at least five specific suggestions and the top three changes in priority order. Only recommend visuals that exist in Power BI Desktop.

**What Claude said, in short:**

- **Strengths:** insight titles, bars from zero and sorted, and a colorblind-safe blue/grey pair used consistently.
- **Top three changes:**
  1. Rebuild Page 2 around the markets-vs-new-money question.
  2. State Page 1's answer once, in the title.
  3. Fix the scales and colors that overstate differences.

**How I checked Claude's claims:**

- Numbers: against `reports/kpi_reconciliation.csv` and the extract.
- Settings: against the report definition inside `hw07.pbix`. A screenshot doesn't show settings such as data-bar minimums, slicer sync or alt text.

## Suggestions and decisions

| # | Claude's suggestion | Decision | Reason |
|---|---|---|---|
| 1 | **Alpha colors on Page 2.** "Orange marks good alpha and blue marks bad, which inverts the usual convention." Use a font-color rule so only the negative client stands out. | **Accept (adapted)** | The claim is correct: in the file, minimum is blue (#70bbff) and maximum is orange (#f0a787). That contradicts my design plan, where orange is for the bad side. I swapped the colors: minimum orange, maximum blue, centre 0 white. I kept a diverging background instead of a font-color rule, because the size of the alpha matters, not only its sign. This is the before/after change below. |
| 2 | **Filter state.** The subtitles are clipped, and "if it's typed text, it goes stale". Drive them from a measure (Claude's draft: `Filter State`). | **Adapt** | The subtitles are already measures, `[Page 1 Subtitle]` and `[Page 2 Subtitle]`, so they can't go stale. Claude's `Filter State` uses tables my model doesn't have (`Client`, `Region`, `'Date'`). The real problem was the box height, so I made both subtitle cards taller. |
| 3 | **Show that drill-through exists:** "Right-click a tier to see its clients." | **Accept** | Nothing on Page 1 told the MD that Page 2 exists. I added this as the tier chart's subtitle. |
| 4 | **Page 1:** make the page title the answer, and replace the Net Flows card, the Market Change card and the firm bar with a **waterfall**, using Claude's `Bridge Step` table. | **Reject the waterfall; adapt the wording** | I rejected the waterfall in the prototype stage (`design_plan.md`, item 5). It needs a disconnected table, it can't color net flows and market change differently, and the assignment requires the Net Flows and Market Change cards. A static answer in the page title would be wrong for any other year. The firm bar's title already states the answer dynamically (`[Split Title]`). I did adopt Claude's wording point: "Markets drove 96%" overstated what the footnote says Market Change is. So `[Split Title]` now says "Market change drove …" (see `design_plan.md`, item 6). |
| 5 | **One unit and one decimal:** "$77.51M" next to "$2.01bn" makes the small number look bigger. | **Accept** | Mixed units hide the 4%/96% contrast. The Net Flows and Market Change cards now both show millions with one decimal ($77.5M and $2,007.1M). The other cards use one decimal ($12.7bn, 19.6%, 0.7%). The exact Organic Growth Rate, 0.73%, is in the executive summary and the reconciliation. |
| 6 | **Tier and region charts:** put them on one scale, and turn on total labels so the $735M in the title appears on the chart. | **Accept** | The tier axis runs to about $1.6bn and the region axis to about $0.8bn. Northeast's $735M bar looked almost as long as UHNW's $1,581M, which is 46%. Both charts split the same $2.08bn, so one scale is honest. I set the X-axis maximum on both with fx and the same measure, `[Split Axis Max]`, and turned on total labels. |
| 7 | **Page 2:** replace the AUM line with a stacked column of **monthly** net flows and market change. | **Reject** | The assignment requires an AUM trend for the segment. Also, `[Market Change]` compares with the **same month last year** (`SAMEPERIODLASTYEAR`), not the previous month. A monthly column chart would show year-over-year changes labelled as monthly ones, so the numbers would be wrong. I adopted Claude's fallback instead: the line's title now states the change, through the `[Trend Title]` measure: "UHNW AUM rose from $8.07bn (Dec 2023) to $9.65bn (Dec 2024), +19.6%". A line chart doesn't need to start at zero (Week 11), but now the title gives the size of the rise. |
| 8 | **Page 2 table:** rank by AUM change or net flows instead of size, and drop `client_id`. | **Reject the ranking; accept the clean-up** | The assignment asks for the top 10 clients **by Ending AUM**. I renamed the raw headers (Client ID, First name, Last name) and kept the ID, because first and last names aren't unique. |
| 9 | **Cut Page 2 to four cards and drop "Alpha Signal: In line".** | **Reject** | The assignment requires all five cards and the Alpha Signal. Claude's point is fair that "In line" next to 1.41% needs its threshold. I adapted the label to "Alpha Signal (±2% band)". |
| 10 | **Contrast:** white labels on mid-grey bars, small pale axis and legend text. Use a darker grey and at least 9–10 pt text. | **Accept** | Market Change changed from a light tint of the theme grey to #808080, its data labels use the dark theme text color, and the axis and legend text is 10 pt. |

## One claim Claude made about my page that was wrong

> "Power BI's data bars default to lowest-to-highest value, so check the minimum … set Minimum to **Number = 0**. Otherwise balances between $74M and $82M look much further apart than they are."

The data bars on Ending AUM **already start at 0**. In the report definition in `hw07.pbix`, the table's `dataBars` setting has `minValue` = `0D`. The screenshot agrees: the bars for $74.4M and $82.4M differ by only about a tenth of their length. Claude assumed the default without being able to see the setting.

Claude also assumed two things are missing that are already set:

- It said to "turn on Sync slicers"; both slicers are already synced on both pages.
- It said to "add alt text"; every chart and card already has dynamic alt text with fx. The only visual without alt text was the back button, which I fixed.

## Before and after (suggestion 1: the alpha colors)

| Before | After |
|---|---|
| ![Before: positive alpha in orange, the one negative client in blue](before.png) | ![After: negative alpha in orange, positive in blue, centred on 0](after.png) |

**Before:** the one client with negative alpha (−0.71%) is the most saturated blue cell, the color Page 1 uses for Net Flows, and the outperformers are orange.

**After:** orange marks the underperformer, and blue shades the positive alphas. White is centred on 0.

`before.png` is a zoomed screenshot of the table. `after.png` is the same table cropped from `dashboard/page2.png`, so it has a lower resolution.
