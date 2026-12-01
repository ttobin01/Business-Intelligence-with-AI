# Executive Summary: Where 2024 AUM Growth Came From

**Tyler Tobin** | MIS3060 Business Intelligence with AI | Villanova University

**To:** Managing Director, Wildcat Capital

Wildcat Capital's AUM grew 19.6% in 2024, from $10.64 billion at December 2023 to $12.73 billion at December 2024, an increase of $2.08 billion. Market Change, not new money, accounted for $2.01 billion (96.3%) of the increase. Net flows (deposits minus withdrawals) added $77.5 million (3.7%), an organic growth rate of 0.73%.

By client tier, UHNW accounted for $1.58 billion (75.8%) of the increase, HNW $418.4 million (20.1%) and Retail $85.7 million (4.1%). Retail is the only tier where net flows were about half of its growth (51.6%); they were 6.0% of HNW's change and 0.5% of UHNW's. Retail also had the largest net flows ($44.2 million), ahead of HNW ($25.2 million) and UHNW ($8.1 million).

By region, the Northeast ($735.3 million, 35.3%), Mid-Atlantic ($621.0 million, 29.8%) and Southeast ($496.0 million, 23.8%) accounted for 88.9% of the increase; the West added 8.2% and the Midwest 2.9%. Market Change exceeded net flows in every region.

Limitation: Market Change is the AUM change minus net flows, so it includes fees and other cash effects as well as investment performance. It is not a pure market return.

*(184 words)*

---

## Audit table

Every number comes from a row in `reports/kpi_reconciliation.csv`. In every one of those rows, the Power BI value matches pandas.

- **Where a number is a difference or a share,** the table shows how it was computed from those rows.
- **How a "change" is computed:** `Ending AUM` minus `Ending AUM LY` for the same slice. That is the measure `[AUM Change]`.
- **Status:**
  - *Correct* means the number in Claude's draft was right and I kept it.
  - *Corrected* means I changed it.

| # | Number or claim in the summary | Measure(s) | Reconciliation row(s): `measure`, `slice` | Check | Status |
|---|---|---|---|---|---|
| 1 | AUM grew 19.6% | AUM YoY % | AUM YoY %, `year=2024` | 0.19583 | Corrected: the draft said 19.58%; rounded to one decimal to match the cards |
| 2 | $10.64 billion at December 2023 | Ending AUM LY | Ending AUM LY, `year=2024` | $10,644,971,737.00 | Correct |
| 3 | $12.73 billion at December 2024 | Ending AUM | Ending AUM, `year=2024` | $12,729,572,078.86 | Correct |
| 4 | Increase of $2.08 billion | AUM Change | rows 3 − 2 | $2,084,600,341.86 | Correct |
| 5 | Market Change $2.01 billion (96.3%) | Market Change | Market Change, `year=2024` | $2,007,087,286.60 ÷ row 4 = 96.28% | Correct |
| 6 | Net flows $77.5 million (3.7%) | Net Flows | Net Flows, `year=2024` | $77,513,055.26 ÷ row 4 = 3.72% | Correct |
| 7 | Organic growth rate 0.73% | Organic Growth Rate | Organic Growth Rate, `year=2024` | 0.00728 | Correct |
| 8 | UHNW $1.58 billion (75.8%) | AUM Change | Ending AUM and Ending AUM LY, `tier=UHNW (2024)` | $9,647,598,426.64 − $8,067,021,937.91 = $1,580,576,488.73; ÷ row 4 = 75.82% | Correct |
| 9 | HNW $418.4 million (20.1%) | AUM Change | the same two rows, `tier=HNW (2024)` | $2,548,521,154.33 − $2,130,154,150.42 = $418,367,003.91; 20.07% | Correct |
| 10 | Retail $85.7 million (4.1%) | AUM Change | the same two rows, `tier=Retail (2024)` | $533,452,497.89 − $447,795,648.67 = $85,656,849.22; 4.11% | Correct |
| 11 | Net flows 51.6% of Retail's growth; "the only tier where net flows were about half" | Net Flows, AUM Change | Net Flows, `tier=Retail (2024)`, and row 10 | $44,184,047.61 ÷ $85,656,849.22 = 51.58%. The other tiers are rows 12 and 13. | Correct; I added "the only tier" wording |
| 12 | 6.0% of HNW's change | Net Flows, AUM Change | Net Flows, `tier=HNW (2024)`, and row 9 | $25,227,406.26 ÷ $418,367,003.91 = 6.03% | Correct |
| 13 | 0.5% of UHNW's change | Net Flows, AUM Change | Net Flows, `tier=UHNW (2024)`, and row 8 | $8,101,601.39 ÷ $1,580,576,488.73 = 0.51% | Correct |
| 14 | Retail had the largest net flows: $44.2M, then HNW $25.2M and UHNW $8.1M | Net Flows | Net Flows for the 3 tier rows | $44,184,047.61 > $25,227,406.26 > $8,101,601.39 | Correct |
| 15 | Northeast $735.3 million (35.3%) | AUM Change | Ending AUM and Ending AUM LY, `region=Northeast (2024)` | $4,530,738,631.38 − $3,795,456,741.84 = $735,281,889.54; 35.27% | Correct |
| 16 | Mid-Atlantic $621.0 million (29.8%) | AUM Change | the same two rows, `region=Mid-Atlantic (2024)` | $3,763,923,872.00 − $3,142,940,677.46 = $620,983,194.54; 29.79% | Correct |
| 17 | Southeast $496.0 million (23.8%) | AUM Change | the same two rows, `region=Southeast (2024)` | $3,064,446,334.69 − $2,568,402,938.22 = $496,043,396.47; 23.80% | Correct |
| 18 | These three regions are 88.9% of the increase | AUM Change | rows 15 + 16 + 17, ÷ row 4 | $1,852,308,480.55 ÷ $2,084,600,341.86 = 88.86% | Added by me; not in Claude's draft |
| 19 | West 8.2% | AUM Change | Ending AUM and Ending AUM LY, `region=West (2024)` | $1,014,663,659.95 − $842,832,649.95 = $171,831,010.00; 8.24% | Correct |
| 20 | Midwest 2.9% | AUM Change | the same two rows, `region=Midwest (2024)` | $355,799,580.84 − $295,338,729.53 = $60,460,851.31; 2.90% | Correct |
| 21 | Market Change exceeded net flows in every region | Market Change, Net Flows | Market Change and Net Flows for the 5 region rows | In every region, Market Change is 22 to 37 times net flows. The smallest ratio is Northeast: $703.1M vs $32.2M. | Correct |
| 22 | Limitation: Market Change includes fees and other cash effects; it is not a pure market return | Market Change (definition) | — | The definition `([Ending AUM] − [Ending AUM LY]) − [Net Flows]` and `data/README.md` | Correct |

## How I wrote it

1. I opened a new chat in Claude Desktop. I pasted only the verified, reconciled values listed above and asked for a 150–200-word summary that answers the business question, includes one limitation, and uses no adjectives the data doesn't support.
2. Claude's draft was 188 words. I checked every number in it against the reconciliation, and all of them were correct.

**What I changed:**

- **Rounding:** 19.58% became 19.6%, to match the one-decimal cards.
- **Tiers:** I made the tier point explicit: Retail is the only tier where new money was about half of growth.
- **Regions:** I added the 88.9% share for the top three regions, and replaced Claude's Northeast detail with the shorter "in every region" sentence.
- **Limitation:** I shortened it.
