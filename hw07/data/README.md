# `growth_extract.csv`

A small aggregated extract for prototyping the "markets vs. new money" visuals with Claude. `scripts/00_make_extract.py` builds it in pandas from the eight Wildcat Capital Clean CSVs, the same source files the Assignment 6 script reads. It is not exported from Power BI.

- **Grain:** one row per **year × client tier × region**, for 2020–2024 × Retail/HNW/UHNW × 5 regions, so 75 rows.
- **Region:** `dim_advisor[region]` of the advisor on each fact row. That is the same fact → `dim_advisor` relationship the Power BI model uses.

| Column | Type | Meaning | How it may be added up |
|---|---|---|---|
| `year` | key | calendar year | — |
| `client_tier` | key | `dim_client[client_tier]` | — |
| `region` | key | `dim_advisor[region]` | — |
| `ending_aum` | **balance** | AUM on the December snapshot of that year (dated 1 December, the year's last snapshot); same as `[Ending AUM]` | Add across tiers and regions **within one year**. **Never add across years.** |
| `ending_aum_ly` | **balance** | the same balance one year earlier; same as `[Ending AUM LY]`; **blank for 2020** (no 2019 data) | Add across tiers and regions within one year; never across years |
| `net_flows` | **flow** | deposits − withdrawals dated in that calendar year; same as `[Net Flows]` | Add across tiers, regions **and** years |
| `market_change` | **flow** | `ending_aum − ending_aum_ly − net_flows`; same as `[Market Change]` for 2021–2024; **blank for 2020** (see the note below) | Add across tiers and regions. Adding across years is arithmetically possible but mixes years. |

**Checks:** the script stops if any of these fails.

- The extract has exactly 75 rows and the grain is unique.
- Each cell's last snapshot in a year is the December one.
- Each year's balances add up to the firm's December AUM.
- The flows add up to the firm's total net flows.
- Each cell's `ending_aum_ly` equals that cell's `ending_aum` one year earlier.
- Every snapshot and transaction date is in `dim_date`, so Power BI sees the same rows.
- Every cell has at least one deposit or withdrawal. A cell without any would be 0 here but BLANK in DAX.
- `market_change` satisfies its identity on every non-blank row. This one holds by construction; it guards against later edits.

`hw07/scripts/01_reconcile_kpis.py` also checks all 75 cells, for every year, against the Assignment 6 measure logic (`reports/extract_cell_check.csv`).

**2024 at the firm level:** the 15 cells for 2024 add up to these firm totals.

| Item | Value |
|---|---:|
| Ending AUM | $12,729,572,078.86 |
| Change from 2023 | $2,084,600,341.86 |
| Net flows | $77,513,055.26 |
| Market change | $2,007,087,286.60 |

**2020 in Power BI:** the extract leaves `market_change` blank for 2020, but Power BI's `[Market Change]` does **not** return BLANK there. DAX treats the blank `[Ending AUM LY]` as 0 in a subtraction, so it returns `[Ending AUM] − [Net Flows]`, the whole balance. That is why the report's year slicer leaves out 2020. `reports/extract_cell_check.csv` shows both values for 2020.

**Timing:** balances are the 1 December snapshots, but net flows are whole calendar years. So 2024's net flows include deposits and withdrawals from 2–31 December 2024, which come after the 2024 balance, and leave out those from 2–31 December 2023, which come after the 2023 balance. At the firm level, flows over the same window as the balances (2 December 2023 to 1 December 2024) are $76,481,251.79 instead of $77,513,055.26, a difference of $1.03M, or 0.05% of the AUM change. The measures in Power BI use calendar years in the same way, so the extract matches them.

**Caveat:** `market_change` is everything in the AUM change that is not net new money. That means investment performance plus fees and any other cash effects. In 2023 it also includes the balances of 175 clients who left during the year.
