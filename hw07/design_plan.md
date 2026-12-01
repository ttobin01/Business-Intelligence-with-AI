# HW7 Design Plan — Where Did 2024 Growth Come From?

**Tyler Tobin** | MIS3060 Business Intelligence with AI | Villanova University

I wrote this plan before building in Power BI. The section on the formatting measure (item 6) was added after Page 1 was built.

## 1. Audience and question

- **Audience:** Wildcat Capital's managing director, a strategic reader who wants a few KPIs, comparison with last year, and the exceptions.
- **Question:** where did 2024 AUM growth come from, markets or new money, and which client segments and regions drove it?
- **The 10-second takeaway:**
  - AUM grew about $2.08B (+19.6%) in 2024, and markets, not new money, drove almost all of it: roughly 96% of the change.
  - UHNW clients and the Northeast region added the most AUM.
  - Retail is the only tier where new money is a large part of growth, about half.

These sketch numbers come from `data/growth_extract.csv`. The final numbers on the pages come from the Power BI measures and are reconciled in `reports/kpi_reconciliation.csv`.

## 2. Wireframes

Both wireframes are in `design/`. I drew them as labeled mock-ups with a short Python script, using the extract numbers as sketch values. Each box is numbered and lists the visual, its fields or measures, and the question it answers.

| Page | Wireframe |
|---|---|
| Page 1: Growth Drivers | ![Page 1 wireframe](design/wireframe_page1.png) |
| Page 2: Segment Detail (drill-through) | ![Page 2 wireframe](design/wireframe_page2.png) |

**Page 1 layout:** a Z-pattern. The title, subtitle and slicers sit across the top, then one row of KPI cards, then three charts that split the growth. The Market Change caveat is a text box across the bottom.

**Page 2:** answers the next question a manager asks, "what does this tier look like?"

## 3. Visual choices (Week 11 framework)

For each visual: the data types, the number of measures, the analysis type, and why this visual fits.

### Page 1: Growth Drivers

**[4] KPI cards: Card (new), 4 callouts.** Ending AUM, Net Flows, Market Change, Organic Growth Rate.

- **Data:** no dimension; 1 measure per callout.
- **Analysis:** comparison against last year.
- **Why:** a KPI needs a value, a comparison and context. Ending AUM shows AUM YoY % as its reference label. A card is preferred over a gauge, because Wildcat has no AUM target to measure against.

**[5] Firm split: stacked bar, 1 bar, 2 segments.**

- **Data:** no dimension; 2 measures in the same unit ($).
- **Analysis:** composition, part-to-whole. Net Flows + Market Change = the AUM change.
- **Why:** length and position are the most accurate channels. One bar makes the 4% vs. 96% split obvious.
- **Alternatives:** waterfall and 100% stacked bar. They are compared with Claude's prototypes in item 5.

**[6] By client tier: stacked bar, sorted.**

- **Data:** nominal dimension with few categories (3); 2 measures in the same unit.
- **Analysis:** comparison plus composition.
- **Why:** bars sorted from largest show which tier drove growth, and the two segments show how much of each tier's growth was new money. A pie is ruled out: it would need angle comparisons and cannot show two components per tier.

**[7] By region: stacked bar, sorted.**

- **Data:** nominal dimension (5 regions); 2 measures in the same unit.
- **Analysis:** comparison plus composition.
- **Why:** same reasoning as [6]. A map is ruled out, because Wildcat's ZIP codes don't match states (Week 11) and regions aren't geographic shapes in the model.

**[1] Subtitle text and [8] caveat text box.**

- **Data:** text.
- **Why:** context. A screenshot must say which year and filters it shows, and the Market Change caveat must be on the page.

### Page 2: Segment Detail

**[4] KPI cards: Card (new), 5 callouts.** Ending AUM, Ending Clients, Avg AUM per Client, Fee Yield (bps), AUM-Weighted Alpha with Alpha Signal as its label.

- **Data:** no dimension; 1 measure each.
- **Analysis:** status of the segment.
- **Why:** a few numbers the manager reads first. The Alpha Signal label adds meaning without relying on color.

**[5] AUM trend: line chart.**

- **Data:** interval/time dimension (12 months of the selected year); 1 measure, a balance.
- **Analysis:** comparison over time.
- **Why:** a line is the standard for a trend over many time points. `[Ending AUM]` gives the right balance at every level, so no month is summed.

**[6] Top 10 clients: table with data bars and a diverging alpha color.**

- **Data:** nominal dimension (clients); several measures.
- **Analysis:** ranking, with exact values.
- **Why:** a table shows exact values and allows conditional formatting. Data bars add length, and blue/orange around 0 encodes alpha without red/green.

**Design principles on both pages:**

- **Titles:** insight titles, not field lists.
- **Accent:** one accent color, blue for Net Flows (the part the MD asks about); Market Change in grey.
- **Axes and sorting:** bars start at zero, and bars are sorted by value.
- **Labels:** data labels on the bars, in $bn; the Page 1 cards use one decimal, with Net Flows and Market Change both in $M.
- **Declutter:** no gridlines, borders or one-series legends.
- **Alt text:** dynamic alt text (fx) on every chart and card, using the same units and rounding as the visual. Slicers, text boxes and the back button have short static alt text.

**Built vs. planned:** the KPIs are separate cards rather than one Card (new) with callouts.

- On Page 1, AUM YoY % is its own card beside Ending AUM, so it acts as the comparison.
- On Page 2, Alpha Signal is its own card, labelled "Alpha Signal (±2% band)", beside AUM-Weighted Alpha.

The measures, the order and the reading path are the same as in the wireframes.

## 4. Interaction plan

**Slicers** (dimension columns only; both are synced and visible on both pages):

- **`dim_date[year]`:** a dropdown with single select, saved with 2024 selected. It shows only 2021–2024, through a visual-level filter on the slicer itself. 2020 has no prior year, so Ending AUM LY is blank, and `Market Change = ([Ending AUM] − [Ending AUM LY]) − [Net Flows]` would show the whole 2020 balance as "market change". The restriction is listed in the filter audit.
- **`dim_advisor[region]`:** a dropdown with multi-select, default All.

**Edited interactions:**

| Source → target | Setting | Reason |
|---|---|---|
| Tier chart [6] → KPI cards [4] and firm split [5] | None | They stay at the firm level for the selected year and region. The subtitle says so. |
| Region chart [7] → KPI cards [4] and firm split [5] | None | Same reason. |
| Tier [6] ↔ region [7] | Highlight (default) | Clicking UHNW highlights UHNW's share of each region without hiding the rest. |

**Drill-through:** right-click a tier bar on Page 1 → Drill through → Segment Detail.

- The drill-through field is `dim_client[client_tier]`, with **Keep all filters** on, so the year and region carry over.
- Power BI's back button returns to Page 1.

**Tooltips:** the default tooltips on the tier and region bars add `[Organic Growth Rate]` and `[AUM YoY %]`. That gives details on demand without crowding the page.

## 5. Prototypes with Claude

I opened a new chat in Claude Desktop, attached `data/growth_extract.csv` and `data/README.md`, and used this prompt:

> I'm designing a Power BI Desktop report page for Wildcat Capital's managing director. The question: "Where did 2024 AUM growth come from — markets or new money — and which client segments and regions drove it?"
> Attached is a 75-row extract (one row per year × client tier × region) and its README, which labels each column as a balance or a flow.
> Using ONLY this data, draw at least three different visual options for showing how the 2024 AUM change splits into net flows vs. market change. Show it at the firm level, and by client tier or by region. Every option must be a visual available in Power BI Desktop; name the Power BI visual. For each option, tell me: the analysis type (comparison, composition, relationship or distribution), what it shows well, and what it hides. Respect the README: never add balances across years. Give me each option as a separate image.

Claude produced four options. They are saved in `design/prototypes/`.

| # | Prototype | Power BI visual | Analysis type |
|---|---|---|---|
| 1 | ![Waterfall](design/prototypes/option1_waterfall.png) | Waterfall | Composition (a bridge from 2023 to 2024 AUM) |
| 2 | ![Stacked bar by region](design/prototypes/option2_stacked_bar_region.png) | Stacked bar | Comparison plus composition |
| 3 | ![100% stacked by tier](design/prototypes/option3_100pct_stacked_tier.png) | 100% stacked bar | Composition (shares) |
| 4 | ![Scatter of rates](design/prototypes/option4_scatter_rates.png) | Scatter chart | Relationship |

### Checking Claude's numbers

I checked every number Claude quoted against `growth_extract.csv` with pandas. All of them match the extract:

- **Firm level:** AUM change $2,084.6M, of which net flows are 3.7% and market change is 96.3%.
- **By region:** Northeast $735.3M, Mid-Atlantic $621.0M, Southeast $496.0M, West $171.8M and Midwest $60.5M. Northeast plus Mid-Atlantic is 65% of the change. Midwest net flows are $1.8M.
- **By tier, net-flow share of the tier's growth:** Retail 51.6%, HNW 6.0%, UHNW 0.5%. UHNW market change is $1,572.5M.
- **Rates in 2024, as a share of last year's AUM:**
  - Net flows: Retail 4.7–11.3% across regions, HNW 0.7–1.6%, UHNW 0.03–0.16%.
  - Market change: Retail 7.0–13.4%, HNW and UHNW 17.5–20.7%.
  - Claude's rounded ranges (about 5–11%, about 1%, about 0.1%, 7–13% and 17–21%) are fair.
- **Negative values:** UHNW West net flows in 2023 were −$0.66M, as Claude said. This is one of only two negative net-flow cells in the extract; the other is UHNW Midwest in 2021, at −$0.24M.

### Comparison in Week 11 terms

**Option 1, waterfall.**

- **Shows well:** the bridge from 2023 AUM to 2024 AUM, step by step.
- **Hides:**
  - Every step has the same color. Power BI's waterfall only colors increase, decrease and total, so net flows and market change cannot be told apart by color.
  - The three net-flow steps are tiny. Retail is 2.1% of the change, HNW 1.2% and UHNW 0.4%, so they are barely visible next to UHNW's $1,572.5M market step.
- **Cost:** the visual needs a separate "Bridge Step" table with one row per step, plus a measure that switches on it. My model doesn't have that table.

**Option 2, stacked bar by region.**

- **Shows well:**
  - Bars from zero, sorted by value, compare the regions by length.
  - The segments show the split within each region.
  - It answers both halves of the question, how big and how much was new money.
- **Hides:** small net-flow segments, such as Midwest's $1.8M, are under a pixel wide.
- **Fit:** this is the layout I planned for the tier and region charts.

**Option 3, 100% stacked bar by tier, with a firm row.**

- **Shows well:** the shares. Retail's 51.6% of new money against the firm's 3.7% is the most striking contrast in the data.
- **Hides the dollars:**
  - Every bar has the same length, so UHNW (75.8% of the firm's growth) looks as important as Retail (4.1%).
  - The MD asks which segments drove growth, and that is a question about dollars.
- **Other limits:**
  - The firm row needs a separate "Segment" table.
  - A 100% bar breaks when a part is negative, as in UHNW West in 2023.

**Option 4, scatter of net-flow rate vs. market rate.**

- **Shows well:** the relationship between how fast a segment gathers new money and how fast markets grew it. Retail sits apart from HNW and UHNW.
- **Why it doesn't fit:**
  - Relationship is the wrong analysis type for a strategic reader who asked "how much, and from where".
  - The log x-axis cannot show a zero or negative net-flow rate.
  - Rates hide the dollar size of each segment, and bubble size is read by area, which is a weak channel.

### My choice

I am keeping **stacked bars**, as in the wireframe:

- **Firm split:** one stacked bar.
- **Tier and region:** stacked bars sorted by AUM change.

What I took from Claude's options:

- **From Option 2 (adopted):** the region layout, with a total label at the end of each bar and the bars sorted by value.
- **From Option 3 (adapted):** the Retail "about half new money" contrast. I use it in the tier chart's insight title, and `[Organic Growth Rate]` goes in the tooltip. I don't use the 100% chart itself, because it hides that UHNW drove 76% of the growth.
- **Options 1 and 4 (rejected):** for the reasons above.

### What Claude got wrong

Claude's numbers were all correct. Its mistakes were in judgment:

1. **It recommended Options 1 and 3 for the managing director's page.** Both recommendations contradict weaknesses Claude listed itself.
   - The waterfall cannot color steps by source, and it needs a table the model doesn't have.
   - The 100% bar hides the dollars, and the dollars are the main thing the MD asked for.
   - So both visuals on the main page would hide part of the answer. The stacked bar, which Claude drew as Option 2, answers both parts.
2. **Its colors in Option 2 don't follow the one-accent rule.** Net flows are orange and market change is a saturated blue, so the larger and less interesting part (market) draws as much attention as net flows. I use one accent instead: Net Flows in blue and Market Change in grey. I also keep orange for the negative side of the alpha color scale on Page 2, so it isn't used for two meanings.

## 6. Claude-assisted formatting measure (added after building Page 1)

**The measure:** `[Split Title]`, a dynamic insight title.

- **Where it's used:** it is the title of the firm-split stacked bar on Page 1 (Format → Title → fx → Field value).
- **Why:** a static title such as "Markets drove 96% of 2024 AUM growth" is only true for 2024. This measure rewrites the title for whatever year and regions the slicers select.

**How I made it:**

1. I opened a new chat in Claude Desktop and pasted the model metadata from the three INFO.VIEW queries, plus a prompt. The prompt gave the definitions of `[Market Change]` and `[AUM Change]` and an example title for 2024. It asked for a measure that handles four cases:
   - AUM falling;
   - net flows larger than the whole change;
   - a blank prior year;
   - more than one year selected.
2. It also asked Claude to explain each branch and to write a DAX test query.

Claude's full answer and my first Power BI test results are saved, unedited, in `claude/step4_output.txt`.

### Claude's draft and my final DAX

I first added Claude's draft to `_Measures` without changes, and it passed every test below. After the design critique (Part E), I changed one line. Claude's draft had:

```dax
VAR LeadName     =
    IF ( MarketLeads, "Markets", IF ( NetFlows > 0, "Net inflows", "Net outflows" ) )
```

This is the final DAX in `dashboard/hw07.pbix`, with `"Market change"` in place of `"Markets"`:

```dax
Split Title =
VAR SelYear      = SELECTEDVALUE ( dim_date[year] )
VAR CurAUM       = [Ending AUM]
VAR PriorAUM     = [Ending AUM LY]
VAR AUMChange    = [AUM Change]
VAR NetFlows     = COALESCE ( [Net Flows], 0 )
VAR MarketChange = [Market Change]
VAR IsGrowth     = AUMChange > 0
VAR ChangeText   =
    IF ( IsGrowth, SelYear & " AUM growth", "the " & SelYear & " AUM decline" )
VAR MarketLeads  = ABS ( MarketChange ) >= ABS ( NetFlows )
VAR LeadName     =
    IF ( MarketLeads, "Market change", IF ( NetFlows > 0, "Net inflows", "Net outflows" ) )
VAR LeadShare    =
    IF ( MarketLeads, DIVIDE ( MarketChange, AUMChange ), DIVIDE ( NetFlows, AUMChange ) )
VAR OffsetName   =
    IF (
        MarketLeads,
        IF ( NetFlows > 0, "net inflows", "net outflows" ),
        IF ( MarketChange > 0, "market gains", "market losses" )
    )
VAR Offsetting   = NetFlows * MarketChange < 0
RETURN
    SWITCH (
        TRUE (),
        ISBLANK ( SelYear ),
            "Select a single year to split AUM change into net flows and market change",
        ISBLANK ( CurAUM ),
            "No AUM snapshots for " & SelYear,
        ISBLANK ( PriorAUM ),
            "No " & ( SelYear - 1 ) & " AUM on record, so the " & SelYear & " change can't be split",
        AUMChange = 0,
            SelYear & " AUM finished level with " & ( SelYear - 1 ),
        Offsetting,
            LeadName & " drove all of " & ChangeText & " despite " & OffsetName,
        LeadName & " drove " & FORMAT ( LeadShare, "0%" ) & " of " & ChangeText
    )
```

### How the branches work

| Case | Branch | Why the wording is right |
|---|---|---|
| No single year (several years, or no filter) | `ISBLANK ( SelYear )` | `SELECTEDVALUE` returns BLANK, and an "x% of year" title would be meaningless |
| No prior year (2020) | `ISBLANK ( PriorAUM )` | Without a prior year, Market Change would equal the whole balance, so the measure says the change can't be split |
| The two parts have opposite signs | `Offsetting` | One part is then larger than the whole change, and a share over 100% would read badly. The title says "drove all of … despite …" instead. This also covers net flows larger than the whole change. |
| Both parts have the same sign | the last line | `LeadShare` is the share of the change from the larger part. Both parts have the change's sign, so the share is between 0% and 100%, even when AUM fell. |

### Testing

**Claude's test query.** I ran it in DAX query view on 29 November, on Claude's draft before the one-word change. The full result grid is in `claude/step4_output.txt`. I checked every expected title against `data/growth_extract.csv` with pandas: Ending AUM, Ending AUM LY, Net Flows and Market Change for 2021–2024 all match the extract to the cent. With the final DAX, the same titles start with "Market change" instead of "Markets". The 2024 title on Page 1 now reads "Market change drove 96% of 2024 AUM growth" (`dashboard/page1.png`).

| Filter | Power BI title | pandas check |
|---|---|---|
| 2021 | Markets drove 97% of 2021 AUM growth | Market change $1,829.7M of the $1,880.1M change = 97.3% |
| 2022 | Markets drove all of the 2022 AUM decline despite net inflows | AUM change −$702.1M = net flows +$75.6M and market change −$777.7M. The signs are opposite. |
| 2023 | Markets drove 94% of 2023 AUM growth | $1,259.3M of $1,336.8M = 94.2% |
| 2024 | Markets drove 96% of 2024 AUM growth | $2,007.1M of $2,084.6M = 96.3% |
| No year filter | Select a single year to split AUM change into net flows and market change | Without a year filter, Net Flows is the 2020–2024 total ($327.4M), but AUM Change is only 2024's ($2,084.6M), so a split would be meaningless. The guard is needed. |
| 2020 only (my extra case) | No 2019 AUM on record, so the 2020 change can't be split | 2020 is the first year in the data |
| 2023 and 2024 (my extra case) | Select a single year to split AUM change into net flows and market change | — |

**A gap in the test, and my two extra tests.**

- **The gap:** at the firm level, markets lead in every year, so Claude's test query never reached the "Net inflows …" wording. That includes the case my prompt asked for, net flows larger than the whole change.
- **Where that case exists:** the extract shows the Retail tier has it. So I added two tests with a tier filter. I ran them on 30 November, after the final DAX was in the model, in the same query as the new `[Split Axis Max]` and `[Trend Title]` measures:

| Filter | Expected (pandas) | Power BI |
|---|---|---|
| Retail, 2023 | Net inflows drove all of 2023 AUM growth despite market losses (net flows +$51.9M are larger than the whole change, +$43.6M, because market change was −$8.3M) | Net inflows drove all of 2023 AUM growth despite market losses ✓ |
| Retail, 2024 | Net inflows drove 52% of 2024 AUM growth ($44.2M of $85.7M = 51.6%) | Net inflows drove 52% of 2024 AUM growth ✓ |

The same query returned "Market change drove 96% of 2024 AUM growth" for the firm in 2024. That confirms the final wording.

### Claude's notes on the model, checked

| Claude's note | Right? | What I did |
|---|---|---|
| The blank prior year is "likely 2021 if that's your first year of data" | **Wrong guess.** The first year is 2020, so 2020 is the one without a prior year. | I tested 2020 myself (the table above). The year slicer leaves out 2020. |
| With the slicer cleared, the bars and `Alt Firm Split` show the same meaningless multi-year split | **Right in principle** | The year slicer is single select and saved at 2024, so a multi-year selection can't happen on the page. I didn't wrap the measures. |
| Snapshot timing: balances run 1 December to 1 December, but net flows cover the calendar year | **Right** | I measured it. Over the balance window, 2024 net flows are $76.48M instead of $77.51M, a difference of 0.05% of the AUM change. It's documented in `data/README.md`, and the 96% doesn't change. |

### What I changed and why

**The logic stayed as Claude wrote it.** It returned the right title in every case I tested, it uses `VAR` and `DIVIDE` as I asked, and it uses only names from my model.

**One wording change: "Markets" became "Market change".** In the design critique, Claude pointed out that "Markets drove 96%" contradicts my own caveat: Market Change includes fees and other cash effects, so it is not a pure market return. The title now uses the measure's name, so it matches the caveat text box under it.

**My other changes were in the testing:**

- I added the 2020 test, the two-year test and the Retail tests.
- I checked every percentage against pandas rather than trusting the titles.

